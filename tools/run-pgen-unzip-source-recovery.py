#!/usr/bin/env python3
"""Recompile pristine historical PGEN ZIP sources and check linked target bytes."""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from libgcc_contracts import resolve_tool

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "third_party/historical_refs/pgen-403f1710-unzip"
ABI = ROOT / "matching/ee_abi_compat/pgen-unzip"
GZIO = ROOT / "third_party/historical_refs/pgen-403f1710-gzio"
BUILD = ROOT / "build/matching/pgen-unzip-source-recovery"
FLAGS = (
    "-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
    "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
    "-march=r5900", "-mtune=r5900", "-Os", "-DPS2_EE", "-D_EE", "-DLSB_FIRST",
    "-DALIGN_DWORD", "-DCODE_PLATFORM=3",
)
TARGETS = {
    "unzip": (
        0x18F010, 0x424850, 0x1B88A0,
        {"aioRead": 0x19D120, "strcmp": 0x19C648, "aioLseek": 0x19D360,
         "malloc": 0x19E4B4, "free": 0x19E784, "aioOpen": 0x19CFC0,
         "aioClose": 0x19D090, "strlen": 0x19C5E8, "inflateInit2_": 0x192800,
         "crc32": 0x1930A0, "unShrink": 0x18EA58, "unReduce": 0x18E4C0,
         "explode": 0x18D918, "inflate": 0x19296C, "inflateEnd": 0x192784},
        {},
        {"text": (5872, "ceed22354d7d0b84532fc09b8ab71473f894c5641e51a51fb172c790816ff761"),
         "data": (8, "af5570f5a1810b7af78caf4bc70a660f0df51e42baf91d4de5b2328de0e83dfc"),
         "rodata": (96, "05f7728c2dbd0f21cd51b0de9e63cf0e5f2a59b78f456840759a195c3b67a9d0")},
        "unzip_api_0018f010.asm", 0x18F010,
    ),
    "unshrink": (
        0x18EA58, 0x426E3C, 0x1B88A0,
        {"area": 0x448200, "bits_left": 0x426E2C, "mask_bits": 0x4243D8,
         "bitbuf": 0x426E20, "zipeof": 0x426E2A,
         "flush_stack": 0x18E3AC, "FillBitBuffer": 0x18E440},
        {"maxcodemax": 0x426E34, "free_ent": 0x426E38,
         "codesize": 0x426E3C, "maxcode": 0x426E40},
        {"text": (1464, "40852924b73092544788f879408ed40adc08f6baedecf63d9851a6b80c1794f0")},
        "unshrink_0018ea64.asm", 0x18EA64,
    ),
}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(*args: str | Path) -> None:
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def main() -> None:
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    BUILD.mkdir(parents=True, exist_ok=True)
    names = set()
    for row in (SRC / "SOURCE.sha256").read_text().splitlines():
        expected, name = row.split()
        require(name not in names and Path(name).name == name, "invalid archive manifest")
        names.add(name)
        require(digest((SRC / name).read_bytes()) == expected, f"historical source drift: {name}")
    require(names == {"Makefile", "explode.c", "unreduce.c", "unshrink.c",
                      "unzip.c", "unz.h", "unzip.h", "unzipP.h"}, "archive roster drift")
    total = 0
    for stem, (text, data, rodata, providers, overrides, sections, listing, listing_start) in TARGETS.items():
        obj, elf, script = (BUILD / f"{stem}.{ext}" for ext in ("o", "elf", "ld"))
        run(cc, *FLAGS, "-I", ABI, "-I", SRC, "-I", GZIO, "-c", SRC / f"{stem}.c", "-o", obj)
        script.write_text(
            "\n".join(f"PROVIDE({name} = {va:#x});" for name, va in providers.items()) + "\n"
            + "\n".join(f"{name} = {va:#x};" for name, va in overrides.items()) + "\n"
            + f"SECTIONS {{ .text {text:#x} : {{ *(.text) }} "
            + f".data {data:#x} : {{ *(.data) }} .rodata {rodata:#x} : {{ *(.rodata) }} "
            + "/DISCARD/ : { *(.bss*) *(COMMON) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) } }\n"
        )
        run(cc.with_name("ee-ld"), "-EL", "-T", script, obj, "-o", elf)
        for section, (size, sha) in sections.items():
            out = BUILD / f"{stem}.{section}.bin"
            run(cc.with_name("ee-objcopy"), "-j", "." + section, "-O", "binary", elf, out)
            raw = out.read_bytes()
            require(len(raw) == size and digest(raw) == sha, f"{stem} {section} target mismatch")
            total += size
            if section == "text":
                words = {}
                skipped_zero_run = False
                previous = None
                for line in (ROOT / "analysis/functions" / listing).read_text().splitlines():
                    match = INSN.match(line)
                    if line.strip() == "...":
                        require(previous is not None, "unexpected listing ellipsis")
                        skipped_zero_run = True
                    if match:
                        address = int(match[1], 16)
                        if skipped_zero_run:
                            for skipped in range(previous + 4, address, 4):
                                words[skipped] = b"\0" * 4
                            skipped_zero_run = False
                        words[address] = bytes.fromhex(match[2])
                        previous = address
                for address in range(listing_start, text + size, 4):
                    offset = address - text
                    require(words.get(address) == raw[offset:offset + 4], f"{stem} listing mismatch {address:#x}")
            print(f"{stem} .{section}: {size} exact bytes")
    print(f"PASS: {total} exact linked bytes from unchanged historical sources")


if __name__ == "__main__":
    main()
