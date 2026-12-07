#!/usr/bin/env python3
"""Compile unchanged archived mathfp candidates; report differences, never promote."""
from pathlib import Path
import subprocess
from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "third_party/historical_refs/newlib-1.10.0-bac0006c-mathfp"
HEADERS = ROOT / "third_party/historical_refs/newlib-1.10.0-bac0006c-headers"
CC = ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
BUILD = ROOT / "build/archived-newlib-mathfp"
CANDIDATES = (("cos",584), ("sin",560), ("tan",520), ("atan",568),
              ("sqrt",8), ("fabs",8), ("numtest",128))

def main():
    verify_archives()
    BUILD.mkdir(parents=True, exist_ok=True)
    for name, expected in CANDIDATES:
        obj=BUILD/("sf_"+name+".o")
        subprocess.run([CC,"-G0","-EL","-O2","-fomit-frame-pointer","-fno-align-jumps",
                        "-mno-abicalls","-march=r5900","-mtune=r5900","-mlong64","-mhard-float",
                        "-I"+str(HEADERS),"-I"+str(SRC),"-c",SRC/("sf_"+name+".c"),
                        "-o",obj],check=True)
        sym=ELFFile(obj).find_symbol(name+"f")
        label="extent differs" if sym.size != expected else "extent only; bytes unverified"
        print(f"{name}f: {sym.size}/{expected} bytes; {label}; reference only")

if __name__=="__main__":
    main()
