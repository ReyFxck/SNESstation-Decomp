#!/usr/bin/env python3
"""Rebuild the zlib 1.1.3 literal/distance decoder and prove its linked bytes."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from libgcc_contracts import resolve_tool

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "third_party/historical_refs/zlib-1.1.3"
BUILD = ROOT / "build/matching/zlib-decoder-source-recovery"
LISTING = ROOT / "analysis/functions/zlib_infcodes_0019533c.asm"
EVIDENCE = ROOT / "analysis/matching/hunt1041-v48-validated-25.tsv"
RODATA = ROOT / "analysis/link_identity/window11_rodata.json"
BASE, FAST, END = 0x0019533C, 0x00195B3C, 0x00195F80
ROBASE = 0x001B93B0
FLAGS = (
    "-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
    "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
    "-march=r5900", "-mtune=r5900", "-DPS2_EE", "-D_EE", "-DLSB_FIRST",
    "-DALIGN_DWORD", "-DCODE_PLATFORM=3", "-Os",
)
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def run(*command: str | Path) -> str:
    result = subprocess.run([str(x) for x in command], cwd=ROOT, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(result.returncode == 0, result.stdout[-8000:])
    return result.stdout


def verify_sources() -> None:
    for line in (SRC / "SOURCE.sha256").read_text().splitlines():
        expected, name = line.split()
        require(digest((SRC / name).read_bytes()) == expected, f"pinned source drift: {name}")
    hashes = json.loads(RODATA.read_text())["zlib_source_hashes"]
    for name in ("infcodes.c", "inffast.c"):
        require(digest((SRC / name).read_bytes()) == hashes[name], f"window11 source drift: {name}")


def verify_text(raw: bytes) -> None:
    require(len(raw) == END - BASE, "decoder text length drift")
    words = {}
    for line in LISTING.read_text().splitlines():
        match = INSN.match(line)
        if match:
            address = int(match[1], 16)
            word = bytes.fromhex(match[2])
            require(words.setdefault(address, word) == word, f"conflicting listing at {address:#x}")
    require(set(words) <= set(range(BASE, END, 4)), "listing address outside decoder")
    require(all(a in words for a in range(BASE, FAST, 4)), "infcodes listing incomplete")
    for address, expected in words.items():
        require(raw[address - BASE:address - BASE + 4] == expected, f"linked listing mismatch at {address:#x}")
    # Four words are absent from the inffast listing. Use the independent
    # frozen target SHA-256 values, not bytes reconstructed from the candidate.
    with EVIDENCE.open(newline="") as stream:
        rows = {int(r["address"], 16): r for r in csv.DictReader(stream, delimiter="\t")}
    for address, size in ((FAST, 4), (FAST + 4, END - FAST - 4)):
        row = rows[address]
        require(row["object_symbol"] == "inflate_fast" and row["result"] == "MATCH"
                and int(row["object_size"]) == size, "historical fast decoder evidence drift")
        require(digest(raw[address - BASE:address - BASE + size]) == row["target_span_sha256"],
                f"linked inflate_fast target hash mismatch at {address:#x}")
    print(f"RAW MATCH decoder text: {len(raw)}/{END - BASE} bytes; {len(words)} listing words + frozen hashes")


def verify_rodata(raw: bytes) -> None:
    rows = {row["name"]: row for row in json.loads(RODATA.read_text())["source_sections"]}
    require(len(raw) == 0x98, "decoder rodata length drift")
    for name in ("infcodes", "inffast"):
        row = rows[name]
        offset = row["address"] - ROBASE
        require(digest(raw[offset:offset + row["size"]]) == row["linked_sha256"],
                f"linked {name} rodata hash mismatch")
    print(f"RAW MATCH decoder rodata: {len(raw)}/{0x98} bytes")


def main() -> None:
    verify_sources()
    BUILD.mkdir(parents=True, exist_ok=True)
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    require(run(cc, "-dumpmachine").strip() == "ee" and run(cc, "-dumpversion").strip() == "3.2.2",
            "decoder proof requires EE GCC 3.2.2")
    objects = []
    for name, funcs in (("infcodes", (("inflate_codes_new", 0, 0x70), ("inflate_codes", 0x70, 0x764),
                                    ("inflate_codes_free", 0x7D4, 0x2C))),
                        ("inffast", (("inflate_fast", 0, 0x444),))):
        obj = BUILD / f"{name}.o"
        run(cc, *FLAGS, "-I", SRC, "-I", ROOT / "include/ee_stage1_compat", "-c", SRC / f"{name}.c", "-o", obj)
        elf = ELFFile(obj)
        for symbol, offset, size in funcs:
            sym = elf.find_symbol(symbol)
            require(sym.value == offset and sym.size == size, f"function boundary drift: {symbol}")
        objects.append(obj)
    script = BUILD / "decoder.ld"
    script.write_text("""ENTRY(inflate_codes_new)
PROVIDE(inflate_flush = 0x001967e8);
PROVIDE(inflate_mask = 0x00425970);
SECTIONS {
  .text 0x0019533c : { *infcodes.o(.text) *inffast.o(.text) }
  .rodata 0x001b93b0 : { *infcodes.o(.rodata) *inffast.o(.rodata) }
  /DISCARD/ : { *(.data*) *(.bss*) *(COMMON) *(.reginfo) *(.pdr)
               *(.mdebug*) *(.comment) *(.note*) }
}
""")
    linked = BUILD / "decoder.elf"
    run(cc.with_name("ee-ld"), "-EL", "-T", script, *objects, "-o", linked)
    for section, verify in (("text", verify_text), ("rodata", verify_rodata)):
        output = BUILD / f"decoder.{section}.bin"
        run(cc.with_name("ee-objcopy"), "-j", f".{section}", "-O", "binary", linked, output)
        verify(output.read_bytes())
    print("ZLIB 1.1.3 decoder source gate: 4/4 MATCH")


if __name__ == "__main__":
    main()
