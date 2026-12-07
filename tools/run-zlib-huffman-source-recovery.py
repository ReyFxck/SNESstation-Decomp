#!/usr/bin/env python3
"""Prove complete historical DEFLATE block, Huffman and flush code/data."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile, Symbol
from libgcc_contracts import resolve_tool

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "third_party/historical_refs/snes9x-1.41-1-zlib"
BUILD = ROOT / "build/matching/zlib-huffman-source-recovery"
ANALYSIS = ROOT / "analysis/link_identity"
FLAGS = (
    "-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
    "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
    "-march=r5900", "-mtune=r5900", "-DPS2_EE", "-D_EE", "-DLSB_FIRST", "-Os",
)
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)
FUNCTIONS = {
    "infblock": (0x00194628, (("inflate_blocks_reset", 0, 0xC0),
        ("inflate_blocks_new", 0xC0, 0xE8), ("inflate_blocks", 0x1A8, 0xAB0),
        ("inflate_blocks_free", 0xC58, 0x68), ("inflate_set_dictionary", 0xCC0, 0x44),
        ("inflate_blocks_sync_point", 0xD04, 0x10))),
    "inftrees": (0x00195F80, (("huft_build", 0, 0x554), ("inflate_trees_bits", 0x554, 0x100),
        ("inflate_trees_dynamic", 0x654, 0x1DC), ("inflate_trees_fixed", 0x830, 0x38))),
    "infutil": (0x001967E8, (("inflate_flush", 0, 0x198),)),
}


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


def verify_sources() -> dict:
    names = set()
    for line in (SRC / "SOURCE.sha256").read_text().splitlines():
        expected, name = line.split()
        require(name not in names and digest((SRC / name).read_bytes()) == expected, f"source drift: {name}")
        names.add(name)
    require(names == {p.name for p in SRC.iterdir() if p.suffix in (".c", ".h")} and len(names) == 25,
            "historical archive inventory drift")
    manifest = json.loads((ANALYSIS / "window11_rodata.json").read_text())
    for name, expected in manifest["zlib_source_hashes"].items():
        require(digest((SRC / name).read_bytes()) == expected, f"frozen historical source drift: {name}")
    return manifest


def verify_text(raw: bytes, base: int, end: int, listing: str, gap: tuple[int, int] | None = None) -> None:
    require(len(raw) == end - base, "linked code length drift")
    words = {}
    for line in (ROOT / "analysis/functions" / listing).read_text().splitlines():
        m = INSN.match(line)
        if m and base <= int(m[1], 16) < end:
            address, word = int(m[1], 16), bytes.fromhex(m[2])
            require(words.setdefault(address, word) == word, f"conflicting listing at {address:#x}")
    if gap:
        address, size = gap
        rows = json.loads((ANALYSIS / "code_windows.json").read_text())["result"]["selected_sources"]
        row = next(r for r in rows if r["name"] == f"stage3p_tail_gap_{address:08x}")
        require(row["address"] == address and row["size"] == size and digest(bytes(size)) == row["raw_sha256"],
                "frozen zero-instruction gap drift")
        for a in range(address, address + size, 4):
            require(words.setdefault(a, bytes(4)) == bytes(4), f"conflicting frozen gap at {a:#x}")
    require(set(words) == set(range(base, end, 4)), f"incomplete listing: {listing}")
    for address, expected in words.items():
        require(raw[address - base:address - base + 4] == expected, f"linked instruction mismatch at {address:#x}")
    print(f"RAW MATCH {listing}: {len(raw)} bytes")


def link(cc: Path, name: str, objects: list[Path], layout: str) -> Path:
    script = BUILD / f"{name}.ld"
    script.write_text(layout + "\n")
    out = BUILD / f"{name}.elf"
    run(cc.with_name("ee-ld"), "-EL", "-T", script, *objects, "-o", out)
    return out


def section(cc: Path, obj: Path, name: str) -> bytes:
    output = obj.with_suffix(f".{name}.bin")
    run(cc.with_name("ee-objcopy"), "-j", f".{name}", "-O", "binary", obj, output)
    return output.read_bytes()


def verify_data(raw: bytes) -> None:
    # Linker rounding adds four trailing zero bytes after the 68-byte mask.
    require(len(raw) == 0x1150, "Huffman data section size drift")
    with (ANALYSIS / "named_contracts.tsv").open(newline="") as stream:
        rows = {row["symbol"]: row for row in csv.DictReader(stream, delimiter="\t")}
    with (ANALYSIS / "data_backing_sections.tsv").open(newline="") as stream:
        mask = next(row for row in csv.DictReader(stream, delimiter="\t") if row["target_address"] == "0x00425970")
    for name in ("fixed_tl_00424870", "fixed_td_00425870"):
        row = rows[name]
        start = int(row["target_address"], 16) - 0x00424868
        size = int(row["extent_hex"], 16)
        require(digest(raw[start:start + size]) == row["sha256"], f"fixed table mismatch: {name}")
    start = int(mask["target_address"], 16) - 0x00424868
    size = int(mask["extent_hex"], 16)
    require(size == 68 and digest(raw[start:start + size]) == mask["sha256"], "inflate_mask mismatch")
    print("RAW MATCH fixed Huffman tables and inflate_mask: 4,420 bytes")


# The original whole-image gate already proved these producer slices against
# the private reference. Rebuilding their exact raw bytes and relocation counts
# is a separate, offline repeat of the source side of that proof.
ARCHIVE_UNITS = (
    ("deflate", 0x001908BC, 0x0019272C, 0x001B8910, 0x00424858, "deflateInit_",
     {"_dist_code": 0x001B9DB8, "_length_code": 0x001B9FB8, "_tr_align": 0x00197CB0,
      "_tr_flush_block": 0x00197F64, "_tr_init": 0x00196988, "_tr_stored_block": 0x00197BF4,
      "adler32": 0x00198AC0, "memcpy": 0x0019C364, "memset": 0x0019C39C,
      "z_errmsg": 0x00425A00, "zcalloc": 0x00198A84, "zcfree": 0x00198AA4},
     "zlib_buffer_api_00190700.asm", 16),
    ("inflate", 0x0019272C, 0x00193094, 0x001B89C8, 0x0042485C, "inflateReset",
     {"adler32": 0x00198AC0, "inflate_blocks": 0x001947D0, "inflate_blocks_free": 0x00195280,
      "inflate_blocks_new": 0x001946E8, "inflate_blocks_reset": 0x00194628,
      "inflate_blocks_sync_point": 0x0019532C, "inflate_set_dictionary": 0x001952E8,
      "zcalloc": 0x00198A84, "zcfree": 0x00198AA4}, None, 8),
    ("crc32", 0x00193094, 0x00193290, 0x001B8A80, 0x0042485C, "get_crc_table", {}, None, 2),
    ("trees", 0x00196980, 0x00198A58, 0x001B9768, 0x004259B8, "_tr_init",
     {"__muldi3": 0x001A1B20}, "zlib_trees_start_00196980.asm", 18),
)


def verify_archive_units(cc: Path, manifest: dict) -> None:
    frozen = json.loads((ANALYSIS / "code_windows.json").read_text())["result"]["selected_sources"]
    data_rows = {row["name"]: row for row in manifest["source_sections"]}
    total_slices = total_raw = total_listing = 0
    for name, base, end, ro, data, entry, providers, listing, expected_slices in ARCHIVE_UNITS:
        obj = BUILD / f"archive-{name}.o"
        run(cc, *FLAGS, "-I", SRC, "-I", ROOT / "matching/ee_abi_compat/zlib-ps2lib",
            "-I", ROOT / "include/ee_stage1_compat", "-c", SRC / f"{name}.c", "-o", obj)
        elf = ELFFile(obj)
        text_sec = next(s for s in elf.sections if s.name == ".text")
        require(text_sec.size == end - base, f"archive {name} code size drift")
        covered = set()
        rows = [row for row in frozen if base <= row["address"] and row["address"] + row["size"] <= end
                and row["object"].endswith(".o")]
        require(len(rows) == expected_slices, f"archive {name} frozen roster drift")
        for row in rows:
            offset, size = row["address"] - base, row["size"]
            symbol = elf.find_symbol(row["symbol"])
            require(symbol.value + row["source_offset"] == offset,
                    f"archive symbol address drift: {row['name']}")
            view = Symbol(symbol.name, offset, size, symbol.section_index, symbol.info)
            raw = elf.symbol_bytes(view, size)
            relocs = elf.relocation_masks(view, 4)
            require(digest(raw) == row["raw_sha256"] and len(relocs) == row["relocations"]
                    and all(r.known for r in relocs), f"archive object proof mismatch: {row['name']}")
            covered.update(range(row["address"], row["address"] + size, 4))
        linked = link(cc, "archive-" + name, [obj], "\n".join([
            f"ENTRY({entry})", *(f"PROVIDE({key} = 0x{value:08x});" for key, value in providers.items()),
            f"SECTIONS {{ .text 0x{base:08x} : {{ *(.text) }} .rodata 0x{ro:08x} : {{ *(.rodata) }} "
            f".data 0x{data:08x} : {{ *(.data) }} /DISCARD/ : {{ *(.bss*) *(COMMON) *(.reginfo) *(.pdr) "
            "*(.mdebug*) *(.comment) *(.note*) } }",
        ]))
        code = section(cc, linked, "text")
        require(len(code) == end - base, f"archive {name} linked length drift")
        listing_covered = set()
        if listing:
            for line in (ROOT / "analysis/functions" / listing).read_text().splitlines():
                m = INSN.match(line)
                if m and base <= int(m[1], 16) < end:
                    address = int(m[1], 16)
                    require(code[address - base:address - base + 4] == bytes.fromhex(m[2]),
                            f"archive {name} linked listing mismatch at {address:#x}")
                    listing_covered.add(address)
        require(covered | listing_covered == set(range(base, end, 4)), f"archive {name} proof coverage incomplete")
        rodata = section(cc, linked, "rodata")
        row = data_rows[name]
        require(len(rodata) == row["size"] and digest(rodata) == row["linked_sha256"],
                f"archive {name} linked rodata mismatch")
        raw_size = len(covered) * 4
        extra = len(listing_covered - covered) * 4
        total_slices += len(rows)
        total_raw += raw_size
        total_listing += extra
        print(f"MATCH {name}: {len(rows)} frozen object slices, {raw_size} raw + {extra} linked listing bytes; {len(rodata)} rodata")
    print(f"ZLIB archive producer gate: {total_slices} frozen slices / {total_raw} raw bytes + {total_listing} linked listing bytes")


def main() -> None:
    manifest = verify_sources()
    BUILD.mkdir(parents=True, exist_ok=True)
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    require(run(cc, "-dumpmachine").strip() == "ee" and run(cc, "-dumpversion").strip() == "3.2.2",
            "source proof requires EE GCC 3.2.2")
    objects = {}
    for name, (_, funcs) in FUNCTIONS.items():
        obj = BUILD / f"{name}.o"
        run(cc, *FLAGS, "-I", SRC, "-I", ROOT / "matching/ee_abi_compat/zlib-ps2lib",
            "-I", ROOT / "include/ee_stage1_compat", "-c", SRC / f"{name}.c", "-o", obj)
        elf = ELFFile(obj)
        for symbol, offset, size in funcs:
            sym = elf.find_symbol(symbol)
            require(sym.value == offset and sym.size == size, f"symbol boundary drift: {symbol}")
        objects[name] = obj
    blocks = link(cc, "blocks", [objects["infblock"]], """ENTRY(inflate_blocks_reset)
PROVIDE(inflate_codes_new = 0x0019533c);
PROVIDE(inflate_codes = 0x001953ac);
PROVIDE(inflate_codes_free = 0x00195b10);
PROVIDE(inflate_flush = 0x001967e8);
PROVIDE(inflate_mask = 0x00425970);
PROVIDE(inflate_trees_bits = 0x001964d4);
PROVIDE(inflate_trees_dynamic = 0x001965d4);
PROVIDE(inflate_trees_fixed = 0x001967b0);
PROVIDE(memcpy = 0x0019c364);
SECTIONS {
 .text 0x00194628 : { *(.text) }
 .rodata 0x001b92b8 : { *(.rodata) }
 /DISCARD/ : { *(.data*) *(.bss*) *(COMMON) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) }
}""")
    trees = link(cc, "trees", [objects["inftrees"], objects["infutil"]], """ENTRY(inflate_trees_bits)
PROVIDE(memcpy = 0x0019c364);
SECTIONS {
 .text 0x00195f80 : { *inftrees.o(.text) *infutil.o(.text) }
 .rodata 0x001b9448 : { *inftrees.o(.rodata) }
 .data 0x00424868 : { *inftrees.o(.data) *infutil.o(.data) }
 /DISCARD/ : { *(.bss*) *(COMMON) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) }
}""")
    verify_text(section(cc, blocks, "text"), 0x00194628, 0x0019533C, "zlib_inflate_blocks_00194628.asm")
    verify_text(section(cc, trees, "text"), 0x00195F80, 0x00196980, "zlib_inftrees_00195f80.asm", (0x00196370, 16))
    rows = {row["name"]: row for row in manifest["source_sections"]}
    for name, obj in (("infblock", blocks), ("inftrees", trees)):
        raw = section(cc, obj, "rodata")
        row = rows[name]
        require(len(raw) == row["size"] and digest(raw) == row["linked_sha256"], f"{name} rodata mismatch")
        print(f"RAW MATCH {name} rodata: {len(raw)} bytes")
    verify_data(section(cc, trees, "data"))
    print("ZLIB 1.1.3 DEFLATE/Huffman source gate: 11/11 MATCH")
    verify_archive_units(cc, manifest)


if __name__ == "__main__":
    main()
