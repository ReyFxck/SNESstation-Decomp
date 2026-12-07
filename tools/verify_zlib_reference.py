#!/usr/bin/env python3
"""Rebuild historical zlib objects and compare their linked bytes with the private reference."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from verify_reference import ROOT, UNPACKED_BASE, UNPACKED_SHA256, sha256
from libgcc_contracts import resolve_tool

BUILD = ROOT / "build/matching"
PROOFS = ("buffer-api", "decoder", "huffman", "zutil-adler", "gzio")

# Fixed target extents, not inferred from the generated files.
# Section alignment bytes are included in these linked extents.
RANGES = (
    ("buffer-api", "zlib-buffer-api.text.bin", 0x190700, 444, "text"),
    ("huffman", "archive-deflate.text.bin", 0x1908BC, 7792, "text"),
    ("huffman", "archive-inflate.text.bin", 0x19272C, 2408, "text"),
    ("huffman", "archive-crc32.text.bin", 0x193094, 508, "text"),
    ("gzio", "gzio.text.bin", 0x193290, 5016, "text"),
    ("huffman", "blocks.text.bin", 0x194628, 3348, "text"),
    ("decoder", "decoder.text.bin", 0x19533C, 3140, "text"),
    ("huffman", "trees.text.bin", 0x195F80, 2560, "text"),
    ("huffman", "archive-trees.text.bin", 0x196980, 8408, "text"),
    ("zutil-adler", "zutil-adler.bin", 0x198A58, 512, "text"),
    ("huffman", "archive-deflate.rodata.bin", 0x1B8910, 184, "rodata"),
    ("huffman", "archive-inflate.rodata.bin", 0x1B89C8, 184, "rodata"),
    ("huffman", "archive-crc32.rodata.bin", 0x1B8A80, 2048, "rodata"),
    ("gzio", "gzio.rodata.bin", 0x1B9280, 56, "rodata"),
    ("huffman", "blocks.rodata.bin", 0x1B92B8, 248, "rodata"),
    ("decoder", "decoder.rodata.bin", 0x1B93B0, 152, "rodata"),
    ("huffman", "trees.rodata.bin", 0x1B9448, 800, "rodata"),
    ("huffman", "archive-trees.rodata.bin", 0x1B9768, 2624, "rodata"),
    ("zutil-adler", "zutil-adler.rodata.bin", 0x1BA1A8, 160, "rodata"),
    ("gzio", "gzio.magic.bin", 0x424860, 8, "data"),
    ("huffman", "trees.data.bin", 0x424868, 4432, "data"),
    ("zutil-adler", "zutil-adler.data.bin", 0x425A00, 40, "data"),
)


def compare_extent(reference: bytes, raw: bytes, address: int, size: int) -> None:
    if len(raw) != size:
        raise ValueError(f"{address:#010x}: expected {size} bytes, received {len(raw)}")
    start = address - UNPACKED_BASE
    if start < 0 or start + size > len(reference):
        raise ValueError(f"{address:#010x}: extent outside reference")
    expected = reference[start:start + size]
    if raw != expected:
        mismatches = [i for i, (left, right) in enumerate(zip(raw, expected)) if left != right]
        raise ValueError(f"{address:#010x}: {len(mismatches)} mismatched bytes; first at {address + mismatches[0]:#010x}")


def run(*args: str | Path) -> None:
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def main() -> None:
    report = BUILD / "zlib-reference-check.json"
    report.unlink(missing_ok=True)
    run(sys.executable, ROOT / "tools/verify_reference.py")
    reference = (ROOT / "build/SNES_EMU.unpacked.bin").read_bytes()
    if sha256(reference) != UNPACKED_SHA256:
        raise SystemExit("reference SHA-256 changed")
    for proof in PROOFS:
        run(sys.executable, ROOT / f"tools/run-zlib-{proof}-source-recovery.py")
    objcopy = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-objcopy"))
    util_dir = BUILD / "zlib-zutil-adler-source-recovery"
    for section in ("rodata", "data"):
        run(objcopy, "-j", f".{section}", "-O", "binary", util_dir / "zutil-adler.elf",
            util_dir / f"zutil-adler.{section}.bin")

    totals = {"text": 0, "rodata": 0, "data": 0}
    rows = []
    for proof, name, address, size, kind in RANGES:
        raw = (BUILD / f"zlib-{proof}-source-recovery" / name).read_bytes()
        try:
            compare_extent(reference, raw, address, size)
        except ValueError as exc:
            raise SystemExit(f"{name}: {exc}") from exc
        totals[kind] += size
        rows.append({"file": name, "address": f"0x{address:08x}", "size": size, "section": kind,
                     "sha256": sha256(raw)})
        print(f"REFERENCE MATCH {address:#010x}: {size:5} bytes  {name}")
    report.write_text(json.dumps({"reference_sha256": UNPACKED_SHA256, "matched_bytes": totals,
                                  "ranges": rows}, indent=2) + "\n")
    print(f"PASS: {sum(totals.values()):,} identical linked bytes; {totals}; no differences")
    print("Scope: selected zlib sections only; not the whole reconstructed executable.")


if __name__ == "__main__":
    main()
