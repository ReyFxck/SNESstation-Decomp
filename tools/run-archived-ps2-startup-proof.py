#!/usr/bin/env python3
"""Rebuild archived PS2SDK startup, sbrk and DMAC code from exact source blobs."""
import argparse
import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives
import startup_integration as startup

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
SDK = REF / "ps2sdk-694100b7-runtime"
BUILD = ROOT / "build/archived-ps2-startup"
CC = ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
OUT = ROOT / "analysis/functions/archived_ps2_startup_audit.tsv"
FIELDS = ("address", "symbol", "size", "source", "source_sha256", "raw_sha256",
          "target_sha256", "proof", "witness")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(*args):
    return subprocess.check_output([str(a) for a in args], stderr=subprocess.STDOUT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True, exist_ok=True)
    assert run(CC, "-dumpmachine").strip() == b"ee"
    assert run(CC, "-dumpversion").strip() == b"3.2.2"
    rows = []

    def row(address, symbol, source, raw, target, proof, witness):
        rows.append(dict(address=f"0x{address:08x}", symbol=symbol, size=str(len(raw)),
                         source=source.relative_to(ROOT).as_posix(),
                         source_sha256=sha(source.read_bytes()), raw_sha256=sha(raw),
                         target_sha256=sha(target) if target else "", proof=proof,
                         witness=witness))

    # Reproduce the entire 276-byte startup corridor against its frozen
    # private-target digest, using only the documented link addresses.
    manifest = json.loads((ROOT / "analysis/link_identity/startup_integration.json").read_text())
    src = SDK / "ee/startup/src/crt0.s"
    assert sha(src.read_bytes()) == manifest["source_contract"]["source_sha256"]
    obj = BUILD / "crt0.o"
    run(CC, *manifest["source_contract"]["compile_flags"], "-c", src, "-o", obj)
    script = BUILD / "startup.ld"
    script.write_text("ENTRY(_start)\n" + "".join(
        f"{name} = {addr:#x};\n" for name, addr in manifest["link_symbols"].items())
        + "SECTIONS { .startup 0x100000 : { *(.text) } "
        + ".bss 0x426e80 (NOLOAD) : { *(.bss) } "
        + "/DISCARD/ : { *(.data) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) } }\n")
    linked = BUILD / "startup.elf"
    rawfile = BUILD / "startup.bin"
    run(CC.with_name("ee-ld"), "-EL", "-T", script, obj, "-o", linked)
    run(CC.with_name("ee-objcopy"), "-j", ".startup", "-O", "binary", linked, rawfile)
    payload = rawfile.read_bytes()
    assert len(payload) == manifest["result"]["startup_exact_bytes"]
    assert sha(payload) == manifest["result"]["startup_text_sha256"]
    for address, symbol, offset, size in ((0x100008, "_start", 8, 216), (0x1000e0, "_exit+_root", 224, 52)):
        data = payload[offset:offset+size]
        row(address, symbol, src, data, data, "linked-target", "analysis/link_identity/startup_integration.json")

    # The upstream sbrk body is unchanged. The source uses a separate
    # reconstructed header profile, and the frozen witness is object-level.
    shim = BUILD / "compat"
    shim.mkdir(exist_ok=True)
    (shim / "tamtypes.h").write_text("typedef unsigned int size_t;\n")
    (shim / "kernel.h").write_text('#include "glue_legacy_compat.h"\nvoid *EndOfHeap(void);\n')
    flags = ("-D_EE", "-DPS2_EE", "-G0", "-EL", "-pipe", "-w", "-Os",
             "-I"+str(shim), "-I"+str(ROOT/"include"))
    src = SDK / "ee/libc/src/sbrk.c"
    obj = BUILD / "sbrk.o"
    run(CC, *flags, "-c", src, "-o", obj)
    elf = ELFFile(obj)
    sym = elf.find_symbol("ps2_sbrk")
    raw = elf.symbol_bytes(sym, sym.size)
    witness = list(csv.DictReader((ROOT/"analysis/functions/sbrk_historical_object.tsv").open(), delimiter="\t"))[0]
    assert sym.size == 192 and len(elf.relocation_masks(sym, sym.size)) == 13
    assert sha(raw) == witness["raw_text_sha256"]
    row(0x19f078,"ps2_sbrk",src,raw,b"","frozen-object","analysis/functions/sbrk_historical_object.tsv")

    # Exact 2004 assembler macro selectors; target bytes are frozen in a
    # dedicated public leaf ledger, not inferred from the source.
    src = REF / "ps2sdk-01d62501-runtime/ee/kernel/src/kernel.S"
    leaf = {r["symbol"]:r for r in csv.DictReader((ROOT/"analysis/functions/libkernel_leaf_exact_508.tsv").open(),delimiter="\t")}
    for symbol in ("AddDmacHandler","RemoveDmacHandler"):
        obj = BUILD / (symbol+".o")
        run(CC,"-G0","-EL","-DF_"+symbol,"-c",src,"-o",obj)
        elf=ELFFile(obj)
        sym=elf.find_symbol(symbol)
        data=elf.symbol_bytes(sym,sym.size)
        target=bytes.fromhex(leaf[symbol]["raw_hex"])
        assert data==target and sha(target)==leaf[symbol]["sha256"]
        row(int(leaf[symbol]["address"],16),symbol,src,data,target,"raw-target","analysis/functions/libkernel_leaf_exact_508.tsv")

    # Glue compiled from the archived original TU, not the canonical model.
    src = REF / "ps2lib-kernel-lineage/glue.c"
    import importlib.util
    spec=importlib.util.spec_from_file_location("glue_gate", ROOT/"tools/run-glue-source-recovery.py")
    glue=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(glue)
    for name, define, addr, size in glue.SPECS:
        symbol=name.removesuffix(".o")
        obj=BUILD/name
        run(CC,*flags,"-D"+define,"-c",src,"-o",obj)
        script=BUILD/(symbol+".ld")
        script.write_text("PROVIDE(DIntr = 0x19f018); PROVIDE(EIntr = 0x19f060); "
                          "PROVIDE(_EnableDmac = 0x19fcd0); PROVIDE(_DisableDmac = 0x19fce0); "
                          f"SECTIONS {{ .text {addr:#x} : {{ *(.text) }} "
                          "/DISCARD/ : { *(.comment) *(.mdebug*) *(.pdr) *(.reginfo) } }")
        linked=BUILD/(symbol+".elf")
        datafile=BUILD/(symbol+".bin")
        run(CC.with_name("ee-ld"),"-EL","-T",script,obj,"-o",linked)
        run(CC.with_name("ee-objcopy"),"-j",".text","-O","binary",linked,datafile)
        data=datafile.read_bytes()
        target=glue.target_bytes(addr,addr+size)
        assert data==target, symbol
        row(addr,symbol,src,data,target,"linked-target","analysis/functions/sifcmd_irq_0019fb00.asm")
    rows.sort(key=lambda r:r["address"])
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        assert OUT.read_text()==stream.getvalue(), "archived PS2 startup proof drift"
    else:
        OUT.write_text(stream.getvalue())
    print(f"Archived PS2 startup and kernel: {len(rows)} independently reproduced entries")


if __name__=="__main__":
    main()
