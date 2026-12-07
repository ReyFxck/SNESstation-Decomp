#!/usr/bin/env python3
"""Reprove archived qsort and two original multitap RPC wrapper functions."""
import argparse
import csv
import hashlib
import io
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"third_party/historical_refs"
CC=ROOT/"build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
SDK=REF/"ps2dev-bac0006c-abi/ps2sdk"
BUILD=ROOT/"build/archived-mtap"
OUT=ROOT/"analysis/functions/archived_libc_mtap_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","raw_sha256","target_sha256","proof","witness")

def sha(data): return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True,exist_ok=True)
    rows=[]
    def add(addr,name,src,raw,target,proof,witness):
        rows.append(dict(address=f"0x{addr:08x}",symbol=name,size=str(len(raw)),source=src.relative_to(ROOT).as_posix(),source_sha256=sha(src.read_bytes()),raw_sha256=sha(raw),target_sha256=sha(target) if target else "",proof=proof,witness=witness))
    subprocess.run(["python3",ROOT/"tools/run-qsort-source-recovery.py"],check=True,cwd=ROOT)
    src=REF/"newlib-1.10.0-bac0006c-stdlib/qsort.c"
    elf=ELFFile(ROOT/"build/matching/qsort-source-recovery/historical.o")
    sym=elf.find_symbol("qsort")
    add(0x1080cc,"qsort",src,elf.symbol_bytes(sym,sym.size),b"","frozen-object","analysis/matching/hunt1000plus-v47-validated-79.tsv")
    src=SDK/"ee/rpc/multitap/src/libmtap.c"
    obj=BUILD/"libmtap.o"
    includes=(SDK/"common/include",SDK/"ee/rpc/multitap/include",REF/"newlib-1.10.0-bac0006c-headers",REF/"ps2sdk-01d62501-runtime/ee/kernel/include")
    subprocess.run([CC,"-G0","-EL","-pipe","-w","-fomit-frame-pointer","-fstrict-aliasing",
                    "-fno-common","-fshort-double","-mlong64","-mhard-float","-mno-abicalls",
                    "-march=r5900","-mtune=r5900","-Os","-D_EE","-DPS2_EE",
                    *("-I"+str(i) for i in includes),"-c",src,"-o",obj],check=True)
    elf=ELFFile(obj)
    listing=ROOT/"analysis/functions/progress11_short_targets.asm"
    pattern=re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})")
    words={int(m[1],16):bytes.fromhex(m[2]) for l in listing.read_text().splitlines() if (m:=pattern.match(l))}
    for addr,name in ((0x108bfc,"mtapPortOpen"),(0x108ce4,"mtapGetConnection")):
        sym=elf.find_symbol(name)
        raw=elf.symbol_bytes(sym,sym.size)
        masks=elf.relocation_masks(sym,sym.size)
        assert sym.size==116 and len(masks)==8 and all(m.known for m in masks)
        target=b"".join(words[i] for i in range(addr,addr+sym.size,4))
        mask=bytearray(sym.size)
        for m in masks:
            for i,v in enumerate(m.mask_bytes):mask[m.start+i]|=v
        assert all(not ((x^y)&(255^m)) for x,y,m in zip(raw,target,mask))
        add(addr,name,src,raw,target,"normalized-target",listing.relative_to(ROOT).as_posix())
    rows.sort(key=lambda r:r["address"])
    f=io.StringIO(newline="")
    w=csv.DictWriter(f,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    w.writeheader();w.writerows(rows)
    if a.check:
        assert OUT.read_text()==f.getvalue()
    else:
        OUT.write_text(f.getvalue())
    print(f"Archived libc and multitap: {len(rows)} verified entries")

if __name__=="__main__":main()
