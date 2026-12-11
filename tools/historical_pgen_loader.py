"""Check the archived 2004 PGEN loader against the complete PS2 target.

The archive is a fellow PS2DEV application's source, not Hiryu's author file.
Only the result handling and C declarations differ from the archived body.
"""
import hashlib
from pathlib import Path
import re
import shlex
import subprocess

from build_source_tree import DEFAULT_CFLAGS, effective_source_cflags, set_instruction_section_alignment
from compare_elf_functions import ELFFile
from historical_sdd1_lineage import once

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "third_party/historical_refs/pgen-2004-source/ps2/pgen.cpp"
SOURCE = ROOT / "src/ps2/load_module_buffer.c"
ADDRESS = 0x104e7c
TARGET = "cbfca6e879a5e863add281af2ec2650e814fea29f51e7885155e2ed147be6267"
CANONICAL_OBJECT = "11fe8d3630bf0c111e013fac28870c726869dd9b797a249104a4e094dd88036a"
ORIGINAL_LINKED = "e8453e0c161354c32848a3712f9a2b7611d4dfad9831d7f9c960aefd91e00d74"
WITNESS = "matching/candidates/stage3p_code_residual_exact.S"
BRIDGE = "stage3p_frontend_module_bridge_00104e48"
PROVIDERS = {"SifAllocIopHeap": 0x19d63c, "SifSetDma": 0x19cee0,
             "SifDmaStat": 0x19ced0, "SifLoadModuleBuffer": 0x19d620,
             "SifFreeIopHeap": 0x19d6b8}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def archived_body():
    text = UPSTREAM.read_bytes()
    if sha(text) != "eabdc4fef0b8cadd5bad87de907b7acf37071136e369f3a9fa7799c69ebbfdc8":
        raise ValueError("PGEN 2004 archive member drift")
    hits = re.findall(r"int loadModuleBuffer\(u8 \*buffer, int size, int argc, char \*argv\)\n\{.*?\n\}",
                      text.decode("latin-1").replace("\r\n", "\n"), re.S)
    if len(hits) != 1:
        raise ValueError("PGEN module-loader source context drift")
    return hits[0]


def adapted_body():
    body = archived_body()
    for before, after in (("u8 *buffer", "const void *buffer"),
                          ("char *argv", "const char *argv"),
                          ("\tint rv;\n", ""),
                          ("rv = SifLoadModuleBuffer", "SifLoadModuleBuffer"),
                          ("SifFreeIopHeap(iopMem);\n\n\treturn rv;",
                           "return SifFreeIopHeap(iopMem);")):
        body = once(body, before, after)
    return body


def verify_source():
    local = SOURCE.read_text()
    prefix, body = local.split("int loadModuleBuffer(", 1)
    if "int loadModuleBuffer(" + body != adapted_body() + "\n":
        raise ValueError("canonical PGEN-derived source body drift")
    return prefix


def verify(cc, build, windows, add):
    prefix = verify_source()
    build = build / "pgen-module-loader"
    build.mkdir(parents=True, exist_ok=True)
    w = next(w for w in windows if w["name"] == BRIDGE)
    listing = (ROOT / WITNESS).read_text().split(BRIDGE + ":", 1)[1].split(".size " + BRIDGE + ",", 1)[0]
    full = b"".join(int(word, 16).to_bytes(4, "little")
                    for word in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", listing))
    if len(full) != w["size"] or sha(full) != w["raw_sha256"]:
        raise ValueError("module bridge witness drift")
    expected = full[ADDRESS - w["address"]:]
    if len(expected) != 156 or sha(expected) != TARGET:
        raise ValueError("PGEN target span drift")
    ld = build / "loader.ld"
    ld.write_text("".join(f"{name} = {addr:#x};\n" for name, addr in PROVIDERS.items()) +
                  "SECTIONS { .text 0x104e7c : { *(.text) } /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }\n")
    original = build / "pgen-original.c"
    original.write_text(prefix + "typedef unsigned char u8;\n" + archived_body() + "\n")
    flags = effective_source_cflags(shlex.split(DEFAULT_CFLAGS), SOURCE.relative_to(ROOT).as_posix())
    for name, source, size, target in (("archive", original, 164, ORIGINAL_LINKED),
                                       ("canonical", SOURCE, 156, TARGET)):
        obj = build / (name + ".o")
        subprocess.run([str(cc), *flags, "-c", str(source.relative_to(ROOT)), "-o", str(obj)], check=True, cwd=ROOT)
        if name == "canonical" and sha(obj.read_bytes()) != CANONICAL_OBJECT:
            raise ValueError("complete canonical module-loader object changed")
        elf = ELFFile(obj)
        sym = elf.find_symbol("loadModuleBuffer")
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != size or len(masks) != len(PROVIDERS) or not all(m.known for m in masks):
            raise ValueError("PGEN module-loader relocation/extent drift")
        set_instruction_section_alignment(obj, ".text", 4)
        exe = obj.with_suffix(".elf")
        subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T", str(ld), str(obj), "-o", str(exe)], check=True)
        final = ELFFile(exe)
        symbol = final.find_symbol("loadModuleBuffer")
        raw = final.symbol_bytes(symbol, symbol.size)
        if symbol.value != ADDRESS or len(raw) != size or sha(raw) != target:
            raise ValueError("PGEN linked source drift")
        if name == "canonical":
            if raw != expected:
                raise ValueError("adapted PGEN module-loader differs from target")
            add(ADDRESS, "loadModuleBuffer", UPSTREAM, SOURCE, raw, "linked-target",
                "analysis/link_identity/code_windows.json#" + BRIDGE + ";" + WITNESS, TARGET)
    print("PGEN module loader: archived 164-byte body differs; adapted 156/156 linked bytes, 5 relocations; canonical object unchanged")
