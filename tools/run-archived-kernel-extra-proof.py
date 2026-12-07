#!/usr/bin/env python3
"""Prove three PS2 kernel entries from the unchanged historical source files."""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import runtime_members as rm
from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT = rm.ROOT
REF = ROOT / "third_party/historical_refs"
BUILD = ROOT / "build/archived-kernel-extra"
CC = ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
OUT = ROOT / "analysis/functions/archived_kernel_extra_audit.tsv"
FIELDS = ("address","symbol","size","source","source_sha256","raw_sha256","target_sha256","proof","witness")

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True, exist_ok=True)
    rows = []
    def add(addr, symbol, src, raw, target, proof, witness):
        rows.append(dict(address=f"0x{addr:08x}", symbol=symbol, size=str(len(raw)),
                         source=src.relative_to(ROOT).as_posix(), source_sha256=sha(src.read_bytes()),
                         raw_sha256=sha(raw), target_sha256=sha(target) if target else "",
                         proof=proof, witness=witness))
    def target_bytes(path, addr, size):
        words = {}
        for line in path.read_text().splitlines():
            m = re.match(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})", line)
            if m:
                words[int(m[1],16)] = bytes.fromhex(m[2])
        return b"".join(words[i] for i in range(addr,addr+size,4))
    def compile_obj(src, obj, flags):
        subprocess.run([CC,*flags,"-c",src,"-o",obj],check=True)

    # Compile original glue.c with separate ABI declarations, then link the
    # three calls at their previously verified addresses.
    shim = BUILD / "compat"
    shim.mkdir(exist_ok=True)
    (shim/"kernel.h").write_text('#include "glue_legacy_compat.h"\nvoid _SyncDCache(void *, void *);\n')
    src = REF/"ps2lib-kernel-lineage/glue.c"
    obj = BUILD/"sync.o"
    compile_obj(src,obj,["-D_EE","-DPS2_EE","-G0","-EL","-pipe","-w","-Os",
                         "-I"+str(shim),"-I"+str(ROOT/"include"),"-DF_SyncDCache"])
    script = BUILD/"sync.ld"
    script.write_text("PROVIDE(DIntr = 0x19f018); PROVIDE(EIntr = 0x19f060); "
                      "PROVIDE(_SyncDCache = 0x1ab440); "
                      "SECTIONS { .text 0x1ab3c0 : { *(.text) } "
                      "/DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }")
    linked = BUILD/"sync.elf"
    binary = BUILD/"sync.bin"
    subprocess.run([CC.with_name("ee-ld"),"-EL","-T",script,obj,"-o",linked],check=True)
    subprocess.run([CC.with_name("ee-objcopy"),"-j",".text","-O","binary",linked,binary],check=True)
    listing = ROOT/"analysis/functions/core_getset_apumem_001ab3c0.asm"
    target = target_bytes(listing,0x1ab3c0,128)
    assert binary.read_bytes() == target
    add(0x1ab3c0,"SyncDCache",src,target,target,"linked-target",listing.relative_to(ROOT).as_posix())

    # The complete original SIF predicate has no relocations. Materialize
    # the pinned SDK headers from archive files, not the network.
    opts = SimpleNamespace(inputs=rm.DEFAULT_INPUTS,source_cache=None,build_dir=BUILD/"runtime-inputs")
    rm.materialize_inputs(opts,CC)
    inc = ["-I"+str(opts.build_dir/"inputs"/rev/rel) for rev,rel in rm.INCLUDE_DIRS]
    inc.append("-I"+subprocess.check_output([CC,"-print-file-name=include"],text=True).strip())
    src = REF/"ps2sdk-a80df908-runtime/ee/kernel/src/sifrpc.c"
    obj = BUILD/"sif.o"
    compile_obj(src,obj,[*rm.FLAGS,*inc,"-DF_SifCheckStatRpc"])
    elf = ELFFile(obj)
    s = elf.find_symbol("SifCheckStatRpc")
    raw = elf.symbol_bytes(s,s.size)
    listing = ROOT/"analysis/functions/libmc_frontier_001a0740.asm"
    assert s.size == 44 and not elf.relocation_masks(s,s.size)
    target = target_bytes(listing,0x1a1af4,44)
    assert raw == target
    add(0x1a1af4,s.name,src,raw,target,"raw-target",listing.relative_to(ROOT).as_posix())

    # Entire assembler function reproduces the frozen object and prior
    # unrelocated private-target MATCH. One public listing word is missing:
    # explicitly classify as frozen-object, not a fresh full target comparison.
    sdk = REF/"ps2dev-bac0006c-abi/ps2sdk/ee/kernel"
    src = sdk/"src/kernel.S"
    obj = BUILD/"isync.o"
    compile_obj(src,obj,["-G0","-EL","-pipe","-w","-fomit-frame-pointer","-fstrict-aliasing",
                         "-fno-common","-fshort-double","-mlong64","-mhard-float","-mno-abicalls",
                         "-march=r5900","-mtune=r5900","-O2","-DF__SyncDCache","-I"+str(sdk/"include")])
    elf=ELFFile(obj)
    s=elf.find_symbol("_SyncDCache")
    raw=elf.symbol_bytes(s,s.size)
    witness="analysis/link_identity/code_windows.json"
    row=next(r for r in json.loads((ROOT/witness).read_text())["result"]["selected_sources"]
             if r["address"]==0x1ab440 and r["symbol"]==s.name)
    assert s.size==164 and not elf.relocation_masks(s,s.size)
    assert row["size"]==s.size and row["relocations"]==0 and row["raw_sha256"]==sha(raw)
    add(0x1ab440,s.name,src,raw,b"","frozen-object",witness)
    rows.sort(key=lambda r:r["address"])
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    w.writeheader();w.writerows(rows)
    if args.check:
        assert OUT.read_text()==f.getvalue()
    else:
        OUT.write_text(f.getvalue())
    print(f"Archived additional kernel functions: {len(rows)} verified entries")

if __name__=="__main__":
    main()
