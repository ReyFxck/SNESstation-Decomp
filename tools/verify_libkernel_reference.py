#!/usr/bin/env python3
"""Verify freshly compiled libkernel syscall, interrupt and heap objects."""
from __future__ import annotations

import subprocess
import sys

from libgcc_contracts import resolve_tool
from verify_reference import ROOT, sha256, UNPACKED_SHA256
from verify_zlib_reference import compare_extent

OBJECTS = (
    ("libkernel_syscalls_recovered", 80, ((0, 0x0019FCD0, 80),)),
    ("libkernel_syscalls2_recovered", 176, ((0, 0x0019CE60, 176),)),
    ("libkernel_sif_syscalls_recovered", 48, ((0, 0x0019F5D0, 48),)),
    ("libkernel_heap_runtime_recovered", 176, (
        (0, 0x0019F018, 96), (96, 0x0019F5C0, 16), (112, 0x0019E474, 64))),
)


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "tools/verify_reference.py")], cwd=ROOT, check=True)
    reference = (ROOT / "build/SNES_EMU.unpacked.bin").read_bytes()
    if sha256(reference) != UNPACKED_SHA256:
        raise SystemExit("reference SHA-256 changed")
    objcopy = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-objcopy"))
    objects = ROOT / "build/source-tree/objects/ps2"
    output = ROOT / "build/matching/libkernel-reference-check"
    output.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, object_size, extents in OBJECTS:
        out = output / f"{name}.bin"
        subprocess.run([str(objcopy), "-j", ".text", "-O", "binary",
                        str(objects / f"{name}.o"), str(out)], check=True)
        raw = out.read_bytes()
        if len(raw) != object_size:
            raise SystemExit(f"{name}: text size {len(raw)} != {object_size}")
        for offset, address, size in extents:
            try:
                compare_extent(reference, raw[offset:offset + size], address, size)
            except ValueError as exc:
                raise SystemExit(f"{name}: {exc}") from exc
            total += size
            print(f"REFERENCE MATCH {address:#010x}: {size} bytes  {name}+{offset:#x}")
    print(f"PASS: {total} identical text bytes; no differences")


if __name__ == "__main__":
    main()
