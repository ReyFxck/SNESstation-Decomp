#!/usr/bin/env python3
"""Verify exact linked formatter functions from the unedited 2004 source."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import io
import subprocess
from pathlib import Path
from types import SimpleNamespace
import runtime_members as rm
from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"third_party/historical_refs/ps2sdk-694100b7-runtime/ee/libc/src/xprintf.c"
BUILD=ROOT/"build/archived-xprintf-proof"
OUT=ROOT/"analysis/functions/archived_xprintf_source_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","proof","raw_sha256","target_sha256","witness")

def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    verify_archives()
    spec=importlib.util.spec_from_file_location("xprintf_proof",ROOT/"tools/run-xprintf-source-recovery.py")
    x=importlib.util.module_from_spec(spec);spec.loader.exec_module(x)
    x.SOURCE=SOURCE;x.BUILD=BUILD
    BUILD.mkdir(parents=True,exist_ok=True)
    cc=rm.libgcc.resolve_tool(str(ROOT/"build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    opts=SimpleNamespace(inputs=rm.DEFAULT_INPUTS,source_cache=None,build_dir=BUILD/"runtime-inputs")
    rm.materialize_inputs(opts,cc)
    includes=["-I",str(ROOT/"include")]
    for revision,relative in rm.INCLUDE_DIRS:
        includes+=["-I",str(opts.build_dir/"inputs"/revision/relative)]
    includes+=["-I",subprocess.check_output([str(cc),"-print-file-name=include"],text=True).strip()]
    specs=[("vsnprintf","F_vsnprintf",x.CORE_ADDR,x.CORE_SIZE,{"strlen":0x19C5E8,"__udivdi3":0x1A25B0,"__umoddi3":0x1A2C78},
            x.listing_bytes(x.CORE_LISTING,x.CORE_ADDR,x.CORE_SIZE),{"rodata_address":x.RODATA_ADDR})]
    span=x.exact_wrapper_span()
    for name,define,base,size,providers in x.WRAPPERS:
        specs.append((name,define,base,size,providers,span[base-0x19E364:base-0x19E364+size],{}))
    specs.append(("vprintf","F_vprintf",0x19FAA8,0x58,{"vsnprintf":0x19E2E0,"fioWrite":0x19D244},
                  x.listing_bytes(x.VPRINTF_LISTING,0x19FAA8,0x58),{"bss_address":0x4454C0}))
    targets={int(r["address"],16) for r in csv.DictReader((ROOT/"analysis/progress_targets.csv").open())}
    rows=[]
    for name,define,base,size,providers,expected,kw in specs:
        obj=x.compile_obj(cc,includes,define,name+".o")
        raw=x.raw_link(cc,obj,".text",base,providers,expected,**kw)
        if raw!=expected:raise SystemExit("linked proof mismatch")
        elf=ELFFile(obj)
        for sym in elf.symbols:
            if sym.info&15!=2 or not sym.size or base+sym.value not in targets or sym.value+sym.size>size:continue
            digest=sha(raw[sym.value:sym.value+sym.size])
            rows.append(dict(address=f"0x{base+sym.value:08x}",symbol=sym.name,size=str(sym.size),
                source=SOURCE.relative_to(ROOT).as_posix(),source_sha256=sha(SOURCE.read_bytes()),
                proof="linked-target",raw_sha256=digest,target_sha256=digest,witness="tools/run-xprintf-source-recovery.py"))
    rows.sort(key=lambda r:r["address"])
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    if args.check:
        if OUT.read_text()!=buf.getvalue():raise SystemExit("xprintf archive proof drift")
    else:OUT.write_text(buf.getvalue())
    print(f"Archived xprintf: {len(rows)} linked target entries, puts override excluded")
if __name__=="__main__":main()
