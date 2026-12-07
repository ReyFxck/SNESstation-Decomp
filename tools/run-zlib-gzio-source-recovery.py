#!/usr/bin/env python3
"""Prove the entire historical PGEN gzip module and its one-call target variant."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from libgcc_contracts import resolve_tool

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "third_party/historical_refs/pgen-403f1710-gzio"
BUILD = ROOT / "build/matching/zlib-gzio-source-recovery"
ABI = ROOT / "matching/ee_abi_compat/pgen-gzio"
BASE, END = 0x00193290, 0x00194628
SOURCE_HASHES = {
    "aio-fio.h": "8bde7296ee9ea48b2229ce83fcea7134997634c6331fac9f2307c62b3a486b66",
    "gzio.c": "465832ef6d93ee858eb81b3b83daac650e17a9d95c5e5a5c512f45c5e3df9e6c",
    "zconf.h": "e742cba31fd322968c61c82fdc895e1a51286fe57bc7ceb41ac726cc0ede8626",
    "zlib.h": "56ff7663df8470fddf2e64a4a57da1d4e17d041f0b895a53ae5fab0d492d7e0b",
    "zutil.h": "f1b4601fcb9ecef382e5a9d8ad61740ff4c4bd3908ad73a7f7c57a9ecf441f1c",
}
FLAGS = (
    "-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
    "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
    "-march=r5900", "-mtune=r5900", "-Os", "-DPS2_EE", "-D_EE", "-DLSB_FIRST",
    "-DALIGN_DWORD", "-DCODE_PLATFORM=3",
)
PROVIDERS = {
    "aioClose": 0x19D090, "aioLseek": 0x19D360, "aioOpen": 0x19CFC0,
    "aioRead": 0x19D120, "aioWrite": 0x19D244, "crc32": 0x1930A0,
    "deflate": 0x190FA0, "deflateEnd": 0x191308, "deflateInit2_": 0x1908EC,
    "deflateParams": 0x190DC0, "fioPutc": 0x19D534, "free": 0x19E784,
    "inflate": 0x19296C, "inflateEnd": 0x192784, "inflateInit2_": 0x192800,
    "inflateReset": 0x19272C, "malloc": 0x19E4B4, "memcpy": 0x19C364,
    "memset": 0x19C39C, "sprintf": 0x19E3D0, "strcat": 0x19C3D4,
    "strcpy": 0x19C528, "strlen": 0x19C5E8, "vsprintf": 0x19E364,
    "z_errmsg": 0x425A00,
}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(message)


def run(*args: str | Path) -> None:
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def main() -> None:
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    BUILD.mkdir(parents=True, exist_ok=True)
    variant = BUILD / "source"
    variant.mkdir(exist_ok=True)
    for name, expected in SOURCE_HASHES.items():
        require(digest((SRC / name).read_bytes()) == expected, f"historical source drift: {name}")
        shutil.copyfile(SRC / name, variant / name)
    source = variant / "gzio.c"
    raw = source.read_bytes()
    old, new = b"gzputc(file, x & 0xff);", b"fioPutc(x & 0xff, file);"
    require(raw.count(old) == 1, "historical putLong call drift")
    source.write_bytes(raw.replace(old, new))

    obj, elf, script = BUILD / "gzio.o", BUILD / "gzio.elf", BUILD / "gzio.ld"
    run(cc, *FLAGS, "-I", ABI, "-I", variant, "-c", source, "-o", obj)
    script.write_text("\n".join(f"PROVIDE({name} = {address:#010x});" for name, address in PROVIDERS.items()) + """
errno = 0x00425a70;
SECTIONS {
 .text 0x00193290 : { *(.text) }
 .rodata 0x001b9280 : { *(.rodata) }
 .data 0x00424860 : { *(.data) }
 /DISCARD/ : { *(.bss*) *(COMMON) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) }
}
""")
    run(cc.with_name("ee-ld"), "-EL", "-T", script, obj, "-o", elf)
    sections = {}
    for section in ("text", "rodata", "data"):
        out = BUILD / f"gzio.{section}.bin"
        run(cc.with_name("ee-objcopy"), "-j", f".{section}", "-O", "binary", elf, out)
        sections[section] = out.read_bytes()

    text = sections["text"]
    require(len(text) == END - BASE, "linked text size drift")
    # 1252 complete words from the public listing plus the existing frozen
    # eight-byte aioError leaf hash preceding that listing.
    listing = ROOT / "analysis/functions/zlib_gzio_00193298.asm"
    words = {}
    for line in listing.read_text().splitlines():
        match = INSN.match(line)
        if match:
            address, word = int(match[1], 16), bytes.fromhex(match[2])
            require(address not in words, f"duplicate listing word: {address:#x}")
            words[address] = word
    require(set(words) == set(range(BASE + 8, END, 4)), "public gzio listing coverage drift")
    for address, word in words.items():
        require(text[address - BASE:address - BASE + 4] == word, f"code mismatch: {address:#x}")
    manifest = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())
    row = next(row for row in manifest["result"]["selected_sources"] if row["name"] == "stage3p_tail_gap_00193290")
    require(row["address"] == BASE and row["size"] == 8 and digest(text[:8]) == row["raw_sha256"],
            "aioError prefix mismatch")
    require(digest(text) == "858afcbbf0c1f0cf5c0b6c8c079f3d20743d6f5e225b396c3c8de296916f6c9b",
            "whole gzio text hash mismatch")
    rodata_manifest = json.loads((ROOT / "analysis/link_identity/window11_rodata.json").read_text())
    ro = next(row for row in rodata_manifest["source_sections"] if row["name"] == "gzio")
    require(len(sections["rodata"]) == ro["size"] == 56 and digest(sections["rodata"]) == ro["linked_sha256"],
            "gzio rodata mismatch")
    # errno is linked at its true independent address; the object's trailing
    # eight bytes are not part of the contiguous target gz_magic allocation.
    require(len(sections["data"]) == 16, "gzio data section layout drift")
    magic = sections["data"][:8]
    require(digest(magic) == "726e93918cc0c08e90b8acf61fa02f457571446c5429c3fd58c231d769c0a559",
            "gz_magic mismatch")
    (BUILD / "gzio.magic.bin").write_bytes(magic)
    print("RAW MATCH: gzio 5,016 text bytes, 56 rodata bytes, 8 gz_magic bytes")
    print("Historical PGEN source + one documented target-call adaptation; no private ELF needed.")


if __name__ == "__main__":
    main()
