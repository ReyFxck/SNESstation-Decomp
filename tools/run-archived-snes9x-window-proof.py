#!/usr/bin/env python3
"""Reproduce explicitly identified historical Snes9x symbol windows offline."""
from __future__ import annotations

import argparse
import csv
import importlib.util
import io
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/functions/archived_snes9x_window_audit.tsv"
spec = importlib.util.spec_from_file_location("archive_frontier", ROOT / "tools/run-archived-snes9x-frontier-proof.py")
frontier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frontier)
snes = frontier.snes

# The last two FixCycles witnesses refer to an inline helper whose body is
# defined in cpuexec.h, not the translation unit that instantiates it.
TASKS = (
    (0x1140e0, "cheats2.cpp", "pristine", "short-zlib", "cheats2.cpp"),
    (0x1513bc, "MEMMAP.CPP", "ps2-headers", "short-zlib", "MEMMAP.CPP"),
    (0x1522d8, "MEMMAP.CPP", "ps2-variant", "short-zlib", "MEMMAP.CPP"),
    (0x156a04, "MEMMAP.CPP", "ps2-headers", "short-zlib", "MEMMAP.CPP"),
    (0x156c60, "MEMMAP.CPP", "ps2-variant", "short-zlib", "MEMMAP.CPP"),
    (0x171160, "snaporig.cpp", "pristine", "short-zlib", "cpuexec.h"),
    (0x173c24, "SNAPSHOT.CPP", "pristine", "short-zlib", "cpuexec.h"),
    (0x174fe4, "SOUNDUX.CPP", "pristine", "normal-zlib", "SOUNDUX.CPP"),
)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    snes.prepare()
    import hunt1041_v52_closure as recipe
    layout = snes.BUILD / "ps2-variant"
    if layout.exists():
        shutil.rmtree(layout)
    shutil.copytree(snes.BUILD / "ps2-headers", layout)
    recipe.patch_sources(layout)
    windows = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    rows = []
    objects = {}
    for address, unit, headers, profile, source_name in TASKS:
        task = (unit, headers, profile)
        if task not in objects:
            _, path = snes.compile_one(task)
            if path is None:
                raise SystemExit(f"compile failed: {task}")
            objects[task] = snes.ELFFile(path)
        elf = objects[task]
        candidates = [w for w in windows if w["address"] == address and w["symbol"]
                      and w["source_offset"] == 0 and w["new_bytes"] == w["size"]]
        if len(candidates) != 1:
            raise SystemExit(f"missing complete window: {address:#x}")
        w = candidates[0]
        sym = elf.find_symbol(w["symbol"])
        raw = snes.sha(elf.symbol_bytes(sym, sym.size))
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != w["size"] or raw != w["raw_sha256"] or len(masks) != w["relocations"] or not all(m.known for m in masks):
            raise SystemExit(f"symbol/relocation drift: {address:#x}")
        source = snes.CORE / source_name
        candidate = snes.BUILD / headers / source_name
        rows.append(dict(address=f"0x{address:08x}", symbol=sym.name, size=str(sym.size),
                         source=source.relative_to(ROOT).as_posix(),
                         source_sha256=snes.sha(source.read_bytes()),
                         implementation_sha256=snes.sha(candidate.read_bytes()),
                         header_profile=headers, compiler_profile=profile,
                         proof="frozen-object", raw_sha256=raw, target_sha256="",
                         witness="analysis/link_identity/code_windows.json#" + w["name"]))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=frontier.FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        if OUT.read_text() != stream.getvalue():
            raise SystemExit("archived Snes9x window audit drift")
    else:
        OUT.write_text(stream.getvalue())
    print(f"Snes9x explicit windows: {len(rows)} complete object matches")

if __name__ == "__main__":
    main()
