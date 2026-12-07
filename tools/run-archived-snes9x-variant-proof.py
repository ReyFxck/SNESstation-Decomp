#!/usr/bin/env python3
"""Rebuild historical port adaptations using the archived V48/V72/V73/V74/V76/V77 recipes."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
CORE = REF / "snes9x-1.41-1-core"
BUILD = ROOT / "build/archived-snes9x-variant-proof"
CXX = ROOT / "build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"
OUT = ROOT / "analysis/functions/archived_snes9x_variant_audit.tsv"
sys.path.insert(0, str(ROOT / "tools/history/research"))
import hunt1000plus_v47_closure as v47
import hunt1041_v72_promote_v53 as v72
import hunt1041_v73_historical_io as v73
import hunt1041_v74_spc7110_rtc as v74
import hunt1041_v76_c4spr as v76
import hunt1041_v77_c4draw as v77

def sha(data):
    return hashlib.sha256(data).hexdigest()

def replace(path, old, new):
    text = path.read_text(encoding="latin-1")
    if text.count(old) != 1:
        raise SystemExit(f"patch context drift: {path.name}")
    v47.atomic_write_text(path, text.replace(old, new))

def patch_srtc(layout):
    replace(layout / "srtc.h", "    time_t system_timestamp;\t// Of latest RTC load time",
            "    int32 system_timestamp;\t// Of latest RTC load time")
    source = layout / "srtc.cpp"
    replace(source, "\ttime_t\tcur_systime;", "\tint32\tcur_systime;")
    lines = source.read_text(encoding="latin-1").splitlines(keepends=True)
    count = 0
    for i, line in enumerate(lines):
        if "time (NULL)" in line and not line.lstrip().startswith("*"):
            lines[i] = line.replace("time (NULL)", "0")
            count += 1
    if count != 3:
        raise SystemExit("V48 SRTC clock context drift")
    v47.atomic_write_text(source, "".join(lines))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    verify_archives()
    windows = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    tasks = (
        ("v48-srtc", "srtc.cpp", patch_srtc, False, (0x183678,0x1837cc,0x183aa4,0x183c58,0x183d40)),
        ("v72-spc7110", "spc7110.cpp", lambda d: (v72.patch_base_layout(d),v72.patch_v53_sources(d)), False, (0x181bac,0x182638)),
        ("v73-snapshot", "SNAPSHOT.CPP", lambda d: v73.patch_snapshot(d/"SNAPSHOT.CPP"), False, (0x1726ec,)),
        ("v74-rtc", "spc7110.cpp", lambda d: v74.patch_spc7110(d/"spc7110.cpp",d/"spc7110.h"), False, (0x1833a4,0x1834f0)),
        ("v76-c4spr", "c4emu.cpp", lambda d: (v76.patch_memmap(d/"MEMMAP.H"),v76.patch_c4emu(d/"c4emu.cpp")), True, (0x10d4f0,0x10d734)),
        ("v77-c4draw", "c4emu.cpp", lambda d: (v77.patch_memmap(d/"MEMMAP.H"),v77.patch_c4emu(d/"c4emu.cpp")), True, (0x10cdcc,)),
    )
    rows=[]
    BUILD.mkdir(parents=True,exist_ok=True)
    for name,unit,patch,normal,addresses in tasks:
        compat=BUILD/(name+"-compat")
        compat.mkdir(exist_ok=True)
        layout=BUILD/name
        if layout.exists():shutil.rmtree(layout)
        shutil.copytree(CORE,layout)
        patch(layout)
        (compat/"memory.h").write_text(v76.COMPAT_MEMORY if name.startswith("v76") else v77.COMPAT_MEMORY if name.startswith("v77") else "#include <string.h>\n")
        flags=[f for f in v47.COMMON_FLAGS if not normal or f!="-fshort-double"]+["-Os",*v47.SNES_DEFINES]
        if normal:flags.append("-fno-builtin")
        if name.startswith("v72"):
            v72.write_compat_headers(compat)
            flags.append("-DZLIB")
        includes=(compat,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")
        obj=BUILD/(name+".o")
        subprocess.run([str(CXX),*flags,*("-I"+str(p) for p in includes),"-x","c++","-c",str(layout/unit),"-o",str(obj)],check=True)
        elf=ELFFile(obj)
        for a in addresses:
            candidates=[w for w in windows if w["address"]==a and w["symbol"] and w["source_offset"]==0 and w["new_bytes"]==w["size"]]
            if len(candidates)!=1:raise SystemExit(f"unexpected window: {a:#x}")
            w=candidates[0];sym=elf.find_symbol(w["symbol"])
            raw=sha(elf.symbol_bytes(sym,sym.size));masks=elf.relocation_masks(sym,sym.size)
            if sym.size!=w["size"] or raw!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
                raise SystemExit(f"variant window mismatch {name} {a:#x}: {raw}")
            source=CORE/unit
            rows.append(dict(address=f"0x{a:08x}",symbol=sym.name,size=str(sym.size),
                source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source.read_bytes()),
                implementation_sha256=sha((layout/unit).read_bytes()),proof="frozen-object",
                raw_sha256=raw,target_sha256="",witness="analysis/link_identity/code_windows.json#"+w["name"],recipe=name))
    fields=("address","symbol","size","source","source_sha256","implementation_sha256","proof","raw_sha256","target_sha256","witness","recipe")
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=fields,delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(sorted(rows,key=lambda r:r["address"]))
    if args.check:
        if OUT.read_text()!=stream.getvalue():raise SystemExit("Snes9x variant audit drift")
    else:OUT.write_text(stream.getvalue())
    print(f"Snes9x variant: {len(rows)} complete object matches")

if __name__=="__main__":
    main()
