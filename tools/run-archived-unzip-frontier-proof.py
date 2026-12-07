#!/usr/bin/env python3
"""Recompile nine ZIP functions directly from preserved upstream translation units."""
import argparse
import csv
import importlib.util
import io
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"third_party/historical_refs"
BUILD=ROOT/"build/archived-unzip-frontier"
CC=ROOT/"build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
OUT=ROOT/"analysis/functions/archived_unzip_frontier_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","raw_sha256","target_sha256","proof","witness")

# Multiple archival versions yield identical results for several functions.
# Use PGEN for its matching ReadByte implementation, and the Snes9x version
# for huft_build. These are not claims about the exact original port revision.
TARGETS=(
    ("pgen-403f1710-unzip","explode","get_tree",0x18c124,212),
    ("pgen-403f1710-unzip","explode","explode",0x18d918,840),
    ("pgen-403f1710-unzip","explode","ReadByte",0x18dc60,268),
    ("snes9x-1.41-1-unzip","explode","huft_build",0x18dd6c,1396),
    ("pgen-403f1710-unzip","explode","huft_free",0x18e2e0,56),
    ("pgen-403f1710-unzip","explode","flush",0x18e318,148),
    ("pgen-403f1710-unzip","explode","flush_stack",0x18e3ac,148),
    ("pgen-403f1710-unzip","explode","FillBitBuffer",0x18e440,128),
    ("pgen-403f1710-unzip","unreduce","LoadFollowers",0x18e92c,300),
)

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"tools"/(name+".py"))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True,exist_ok=True)
    unzip=load("run-pgen-unzip-source-recovery")
    gcc=load("run-archived-gcc-runtime-proof")
    gcc.BASE,gcc.END=0x18c124,0x18ea58
    words=gcc.target_map()
    objects={}
    rows=[]
    for archive,stem,name,addr,size in TARGETS:
        src=REF/archive/(stem+".c")
        key=(archive,stem)
        if key not in objects:
            obj=BUILD/(archive+"-"+stem+".o")
            subprocess.run([CC,*unzip.FLAGS,"-I",unzip.ABI,"-I",src.parent,
                            "-I",unzip.GZIO,"-c",src,"-o",obj],check=True)
            objects[key]=ELFFile(obj)
        elf=objects[key]
        sym=elf.find_symbol(name)
        assert sym.size==size
        raw=elf.symbol_bytes(sym,size)
        masks=elf.relocation_masks(sym,size)
        assert all(m.known for m in masks)
        target=b"".join(words[a] for a in range(addr,addr+size,4))
        ignored=bytearray(size)
        for m in masks:
            for i,v in enumerate(m.mask_bytes):
                ignored[m.start+i]|=v
        assert all(not ((x^y)&(255^m)) for x,y,m in zip(raw,target,ignored)),name
        rows.append(dict(address=f"0x{addr:08x}",symbol=name,size=str(size),
                         source=src.relative_to(ROOT).as_posix(),source_sha256=gcc.sha(src.read_bytes()),
                         raw_sha256=gcc.sha(raw),target_sha256=gcc.sha(target),
                         proof="raw-target" if not masks and raw==target else "normalized-target",
                         witness="public-listings+hash-pinned-residuals"))
    rows.sort(key=lambda r:r["address"])
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    w.writeheader();w.writerows(rows)
    if args.check:
        assert OUT.read_text()==f.getvalue()
    else:
        OUT.write_text(f.getvalue())
    print(f"Archived ZIP frontier: {len(rows)} source functions reproduced")

if __name__=="__main__":
    main()
