#!/usr/bin/env python3
"""Rebuild gsLib and check previously incomplete spans against all public evidence."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"third_party/historical_refs"
SRC=REF/"gslib-0.51-20050702/source"
BUILD=ROOT/"build/archived-gslib-frontier-proof"
CC=ROOT/"build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
CXX=ROOT/"build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"
OUT=ROOT/"analysis/functions/archived_gslib_frontier_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","proof","raw_sha256","target_sha256","witness")
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");args=p.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True,exist_ok=True)
    flags=("-O2","-D_EE","-G0","-EL","-mno-abicalls","-march=r5900","-mtune=r5900","-w")
    sdk=REF/"ps2sdk-01d62501-runtime"
    abi=REF/"ps2dev-bac0006c-abi"
    includes=[sdk/"ee/kernel/include",abi/"ps2sdk/common/include",sdk/"ee/libc/include",abi/"ps2sdk/ee/libc/include"]
    objs=[]
    for stem in ("gsDriver","gsPipe","gsFont","hw"):
        obj=BUILD/(stem+"-recompiled.o");objs.append(obj.name)
        if stem=="hw":
            cmd=[CC,*flags,"-c",SRC/"hw.c","-o",obj]
        else:
            cmd=[CXX,*flags,"-fno-exceptions","-fno-rtti",*("-I"+str(x) for x in includes),"-c",SRC/(stem+".cpp"),"-o",obj]
        subprocess.run([str(x) for x in cmd],check=True)
    script=ROOT/"matching/ee_abi_compat/gslib/gslib.ld"
    linked=BUILD/"gslib.elf"
    subprocess.run([str(CC.with_name("ee-ld")),"-EL","-T",str(script),*objs,"-o",str(linked)],cwd=BUILD,check=True)
    elf=ELFFile(linked)
    spec=importlib.util.spec_from_file_location("gcc_proof",ROOT/"tools/run-archived-gcc-runtime-proof.py")
    gcc=importlib.util.module_from_spec(spec);spec.loader.exec_module(gcc)
    gcc.BASE,gcc.END=0x198C58,0x19BE70
    words=gcc.target_map()
    rows=[]
    for old in csv.DictReader((ROOT/"analysis/functions/gslib_legacy_zip_audit.tsv").open(),delimiter="\t"):
        if old["kind"]!="historical-source" or old["linked_listing_equal"]!="INCOMPLETE" or "gslib-0.51" not in old["source"]:continue
        a=int(old["address"],16);size=int(old["target_size"])
        symbol=elf.find_symbol(old["symbol"])
        if symbol.value!=a or symbol.size>size:continue
        section=elf.sections[symbol.section_index]
        offset=section.offset+a-section.address
        raw=elf.data[offset:offset+size]
        blocks=[words.get(k) for k in range(a,a+size,4)]
        if not all(b is not None for b in blocks) or raw!=b"".join(blocks):continue
        source=ROOT/old["source"]
        rows.append(dict(address=old["address"],symbol=old["symbol"],size=str(symbol.size),source=old["source"],
            source_sha256=sha(source.read_bytes()),proof="linked-target",raw_sha256=sha(raw[:symbol.size]),target_sha256=sha(raw[:symbol.size]),
            witness="public-listings+hash-pinned-residuals"))
    # Three partially listed methods have complete historical object windows.
    # These are not a fresh linked-target comparison; preserve that distinction.
    font=ELFFile(BUILD/"gsFont-recompiled.o")
    windows=json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    for address in (0x19b7f0,0x19bad0,0x19bb68):
        candidates=[w for w in windows if w["address"]==address and w["symbol"]
                    and w["source_offset"]==0 and w["size"]==w["new_bytes"]
                    and Path(w["object"]).name=="gsFont.o"]
        if len(candidates)!=1:raise SystemExit("missing complete gsFont window")
        w=candidates[0];sym=font.find_symbol(w["symbol"])
        masks=font.relocation_masks(sym,sym.size)
        raw=sha(font.symbol_bytes(sym,sym.size))
        if sym.size!=w["size"] or raw!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
            raise SystemExit("gsFont window drift")
        source=SRC/"gsFont.cpp"
        rows.append(dict(address=f"0x{address:08x}",symbol=sym.name,size=str(sym.size),
            source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source.read_bytes()),
            proof="frozen-object",raw_sha256=raw,target_sha256="",witness="analysis/link_identity/code_windows.json"))
    # A separate weak inline body has an unrelocated full private-target hash.
    witness=ROOT/"analysis/matching/hunt1041-v49-validated-20.tsv"
    old=next(r for r in csv.DictReader(witness.open(),delimiter="\t") if r["address"]=="0x001b0790")
    sym=font.find_symbol(old["object_symbol"])
    raw=sha(font.symbol_bytes(sym,sym.size))
    placed=elf.find_symbol(sym.name)
    if (old["result"]!="MATCH" or old["raw_equal"]!="True" or old["differing_bytes"]!="0"
            or old["unknown_relocations"] or sym.size!=int(old["object_size"])
            or font.relocation_masks(sym,sym.size) or raw!=old["target_span_sha256"]
            or placed.value!=int(old["address"],16) or placed.size!=sym.size
            or sha(elf.symbol_bytes(placed,placed.size))!=raw):
        raise SystemExit("gsDriver inline target hash drift")
    source=SRC/"gsDriver.h"
    rows.append(dict(address=old["address"],symbol=sym.name,size=str(sym.size),
        source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source.read_bytes()),
        proof="raw-target",raw_sha256=raw,target_sha256=raw,witness=witness.relative_to(ROOT).as_posix()))
    rows.sort(key=lambda r:r["address"])
    stream=io.StringIO(newline="");writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    if args.check:
        if OUT.read_text()!=stream.getvalue():raise SystemExit("gsLib proof drift")
    else:OUT.write_text(stream.getvalue())
    print(f"gsLib: {len(rows)} frontier source proofs (linked, raw or frozen-object)")
if __name__=="__main__":main()
