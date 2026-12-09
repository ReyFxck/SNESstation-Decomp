#!/usr/bin/env python3
"""Rebuild actual historical link producers twice, checking whole ELF objects.

The public pinned source/header fixtures replace only archive acquisition.
No private target or evidence refresh is used. Each recipe's original
archive-copy path and its new src staging path use the same compiler,
build paths, profile patches and flags.
"""
import hashlib
import importlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

from preserved_snes9x import CORE, ROOT, stage_layout, stage_pristine
from compare_elf_functions import ELFFile
from types import SimpleNamespace
from source_provenance import verify_archives

RECIPES = (
    "hunt1000plus_v46_closure",
    "hunt1000plus_v47_closure",
    "hunt1041_v48_closure",
    "hunt1041_v51_closure",
    "hunt1041_v49_closure",
    "hunt1041_v52_closure",
    "hunt1041_v72_promote_v53",
    "hunt1041_v73_historical_io",
    "hunt1041_v74_spc7110_rtc",
    "hunt1041_v75_c4",
    "hunt1041_v76_c4spr",
    "hunt1041_v77_c4draw",
)


def main():
    verify_archives()
    cxx = ROOT / "build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"
    for arg, expected in (("-dumpmachine", "ee"), ("-dumpversion", "3.2.2")):
        if subprocess.check_output([cxx, arg], text=True).strip() != expected:
            raise SystemExit("historical EE GCC 3.2.2 required")
    sys.path.insert(0, str(ROOT / "tools/history/research"))
    import hunt1000plus_v47_closure as v47
    ref = CORE.parent
    build = ROOT / "build"
    total = 0
    frozen = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    verified_slices = 0
    verified_bytes = 0
    with tempfile.TemporaryDirectory(prefix="ps9x-", dir=build) as tmp:
        tmp = Path(tmp)
        archive = tmp / "archive"
        shutil.copytree(CORE, archive / "snes9x")
        shutil.copytree(ref / "snes9x-1.41-1-unzip", archive / "snes9x/unzip")
        shutil.copytree(ref / "snes9x-1.41-1-zlib", archive / "zlib")
        ps2dev = tmp / "ps2dev"
        headers = ps2dev / "ps2toolchain/soft/newlib-1.10.0/newlib/libc/include"
        shutil.copytree(ref / "newlib-1.10.0-bac0006c-headers", headers)
        with patch.object(v47, "download_archive", return_value=tmp / "unused"), \
             patch.object(v47, "safe_extract_archive", return_value=archive), \
             patch.object(v47, "ensure_git_commit"), patch.object(v47, "PS2DEV", ps2dev):
            for name in RECIPES:
                recipe = importlib.import_module(name)
                if hasattr(recipe, "stage_layout") and recipe.stage_layout is not stage_layout:
                    raise AssertionError(f"{name}: copied staging is not wired")
                if hasattr(recipe, "stage_pristine") and recipe.stage_pristine is not stage_pristine:
                    raise AssertionError(f"{name}: pristine staging is not wired")
                original_build = recipe.BUILD
                # LOADZIP uses assert(), which embeds its source filename.
                # Same relative filename length preserves string-pool offsets
                # without writing into the actual final-link build directory.
                width = len(original_build.relative_to(ROOT).as_posix()) - len(tmp.relative_to(ROOT).as_posix()) - 1
                tag = name.split("_")[1]
                if width < len(tag):
                    raise AssertionError("fixture path cannot preserve source-name length")
                with patch.object(recipe, "BUILD", tmp / tag.ljust(width, "_")):
                    def build_objects():
                        if hasattr(recipe, "build_snes_objects"):
                            objects = recipe.build_snes_objects(cxx, archive, headers)
                            # V46 retains the original tuple-based producer API.
                            return {k: SimpleNamespace(path=v[0], metadata=v[1])
                                    if isinstance(v, tuple) else v for k, v in objects.items()}
                        if hasattr(recipe, "build_objects"):
                            objects = recipe.build_objects(cxx)
                        else:
                            objects = {"single": recipe.build_object(cxx)}
                        return objects
                    with ExitStack() as stack:
                        if hasattr(recipe, "stage_layout"):
                            stack.enter_context(patch.object(recipe, "stage_layout", shutil.copytree))
                        if hasattr(recipe, "stage_pristine"):
                            stack.enter_context(patch.object(recipe, "stage_pristine", lambda original: None))
                        old = {k: (v.path.read_bytes(), v.metadata)
                               for k, v in build_objects().items()}
                    new = build_objects()
                    if old != {k: (v.path.read_bytes(), v.metadata)
                               for k, v in new.items()}:
                        raise AssertionError(f"{name}: object or metadata changed")
                    for obj in new.values():
                        producer = (original_build / obj.path.relative_to(recipe.BUILD)).relative_to(ROOT).as_posix()
                        rows = [r for r in frozen if r["object"] == producer]
                        if not rows:
                            continue
                        elf = ELFFile(obj.path)
                        for row in rows:
                            if row["symbol"]:
                                symbol = elf.find_symbol(row["symbol"])
                                section = elf.sections[symbol.section_index]
                                start = symbol.value + row["source_offset"]
                            else:
                                section = next(s for s in elf.sections if s.name == row["section"])
                                start = row["source_offset"]
                            offset = section.offset + start
                            raw = elf.data[offset:offset + row["size"]]
                            if hashlib.sha256(raw).hexdigest() != row["raw_sha256"]:
                                raise AssertionError(f"frozen raw slice differs: {producer} {row['name']}")
                            verified_slices += 1
                            verified_bytes += row["new_bytes"]
                    total += len(new)
                    print(f"{name}: {len(new)} whole ELF objects and metadata identical", flush=True)
    if (verified_slices, verified_bytes, total) != (233, 447944, 51):
        raise AssertionError("frozen producer coverage drift")
    print(f"PASS: {verified_slices} frozen slices, {verified_bytes} selected code bytes")
    print(f"PASS: {total} byte-identical ELF objects across {len(RECIPES)} build recipes")


if __name__ == "__main__":
    main()
