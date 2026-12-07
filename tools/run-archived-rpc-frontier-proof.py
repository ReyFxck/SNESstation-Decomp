#!/usr/bin/env python3
"""Rebuild unmodified PGEN RPC clients with isolated EE ABI header shims."""
from __future__ import annotations
import argparse
import csv
import importlib.util
import io
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"third_party/historical_refs"
BUILD=ROOT/"build/archived-rpc-frontier-proof"
CC=ROOT/"build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
OUT=ROOT/"analysis/functions/archived_rpc_frontier_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","raw_sha256","target_sha256","proof","witness")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    verify_archives()
    spec=importlib.util.spec_from_file_location("gcc_proof",ROOT/"tools/run-archived-gcc-runtime-proof.py")
    gcc=importlib.util.module_from_spec(spec);spec.loader.exec_module(gcc)
    gcc.BASE,gcc.END=0x107580,0x19C364
    words=gcc.target_map()
    BUILD.mkdir(parents=True,exist_ok=True)
    # The implementation and original RPC protocol headers stay unchanged.
    # Resolve only SDK includes via separate reconstructed ABI declarations.
    shim=BUILD/"compat"
    shim.mkdir(exist_ok=True)
    for header in ("tamtypes.h","kernel.h","sifrpc.h","sifcmd.h","iopheap.h"):
        (shim/header).write_text('#include "audio_rpc_legacy_compat.h"\nint SifInitIopHeap(void);\n')
    flags=("-G0","-EL","-pipe","-w","-fomit-frame-pointer","-fstrict-aliasing","-fno-common",
           "-fshort-double","-mlong64","-mhard-float","-mno-abicalls","-march=r5900","-mtune=r5900",
           "-Os","-DPS2_EE","-D_EE","-DLSB_FIRST","-DALIGN_DWORD","-DCODE_PLATFORM=3",
           "-I"+str(shim),"-I"+str(ROOT/"include"),"-I"+str(ROOT/"include/ee_stage1_compat"))
    targets={r["name"]:int(r["address"],16) for r in csv.DictReader((ROOT/"analysis/progress_targets.csv").open())}
    audio={r["symbol"]:r for r in csv.DictReader((ROOT/"analysis/functions/audio_rpc_exact_2892.tsv").open(),delimiter="\t")}
    cdvd={r["object_symbol"]:r for r in csv.DictReader((ROOT/"analysis/matching/cdvd_rpc_listing.csv").open())}
    result=[]
    for source in (REF/"pgen-403f1710-build-runtime/lib/sjpcm_rpc.c",
                   REF/"pgen-403f1710-build-runtime/lib/amigamod_rpc.c",
                   REF/"pgen-f7226813/cdvd_rpc.c"):
        obj=BUILD/(source.stem+".o")
        try: subprocess.check_output([str(CC),*flags,"-c",str(source),"-o",str(obj)],stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError as exc:
            raise SystemExit(exc.output.decode(errors="replace"))
        elf=ELFFile(obj)
        for sym in elf.symbols:
            if sym.info&15!=2 or not sym.size:continue
            if sym.name in audio:
                r=audio[sym.name];addr=int(r["address"],16);size=int(r["size"])
            elif sym.name in cdvd:
                r=cdvd[sym.name];addr=int(r["address"],0);size=int(r["end"],0)-addr
            else:continue
            if addr not in targets.values() or sym.size!=size:continue
            raw=elf.symbol_bytes(sym,size)
            masks=elf.relocation_masks(sym,size)
            if any(not m.known for m in masks):continue
            target=b"";proof=""
            block=[words.get(a) for a in range(addr,addr+size,4)]
            if all(w is not None for w in block):
                target=b"".join(block)
                ignored=bytearray(size)
                for m in masks:
                    for i,v in enumerate(m.mask_bytes):
                        if m.start+i<size:ignored[m.start+i]|=v
                if all(not ((a^b)&(255^m)) for a,b,m in zip(raw,target,ignored)):
                    proof="raw-target" if not masks and raw==target else "normalized-target"
            if not proof and sym.name in audio and gcc.sha(raw)==r["raw_sha256"] and len(masks)==int(r["relocations"]):
                proof="frozen-object";target=b""
            if proof:
                result.append(dict(address=f"0x{addr:08x}",symbol=sym.name,size=str(size),
                    source=source.relative_to(ROOT).as_posix(),source_sha256=gcc.sha(source.read_bytes()),
                    raw_sha256=gcc.sha(raw),target_sha256=gcc.sha(target) if target else "",
                    proof=proof,witness="analysis/functions/audio_rpc_exact_2892.tsv" if proof=="frozen-object" else "public-listings+hash-pinned-residuals"))
    result.sort(key=lambda r:r["address"])
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(result)
    if args.check:
        if OUT.read_text()!=stream.getvalue():raise SystemExit("RPC proof drift")
    else:OUT.write_text(stream.getvalue())
    print(f"Archived RPC clients: {len(result)} verified entries")
if __name__=="__main__":main()
