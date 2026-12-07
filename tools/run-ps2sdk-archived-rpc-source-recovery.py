#!/usr/bin/env python3
"""Rebuild archived PS2LIB memory-card and pad sources without SDK downloads."""
from __future__ import annotations
import hashlib
import re
import runpy
import subprocess
from pathlib import Path
from libgcc_contracts import resolve_tool

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
SDK = REF / "ps2sdk-01d62501-runtime"
ABI = REF / "ps2dev-bac0006c-abi/ps2sdk/common/include"
BUILD = ROOT / "build/matching/archived-ps2sdk-rpc"
MC_FLAGS = ("-D_EE", "-DPS2_EE", "-G0", "-EL", "-pipe", "-w", "-Os")
PAD_FLAGS = ("-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
             "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
             "-march=r5900", "-mtune=r5900", "-DPS2_EE", "-D_EE", "-DLSB_FIRST",
             "-DALIGN_DWORD", "-DCODE_PLATFORM=3", "-Os")
MC_PROVIDERS = {"FlushCache": 0x19CEB0, "SifBindRpc": 0x19C688, "SifCallRpc": 0x19C7B0,
                "SifCheckStatRpc": 0x1A1AF4, "SifInitRpc": 0x19CC0C,
                "SifWriteBackDCache": 0x19CF10, "memcpy": 0x19C364,
                "strlen": 0x19C5E8, "strncpy": 0x19C550}
PAD_PROVIDERS = {"SyncDCache": 0x1AB3C0, "SifBindRpc": 0x19C688,
                 "SifCallRpc": 0x19C7B0, "memset": 0x19C39C,
                 "memcpy": 0x19C364, "strcpy": 0x19C528}
MC_SHA = "b915d37eb9624421d41236331beea6935afa3530c05922ee8c129d22b55dff6a"
PAD_SHA = "4d714966fd10ffee85f0511305aa289152096bd782fa8d54c42dbc1471c44971"
PAD_VARIANT_SHA = "4d96a31c5f8d3f814f3bec872fadf6afd9a4cb67c12705053a9073ae4f8e76d1"
WORD = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def require(ok: bool, message: str) -> None:
    if not ok:
        raise SystemExit(message)

def run(*args: str | Path) -> None:
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)

def mc_listing() -> dict[int, bytes]:
    words = {}
    previous = None
    zero = False
    for line in (ROOT / "analysis/functions/libmc_frontier_001a0740.asm").read_text().splitlines():
        if line.strip() == "...":
            require(previous is not None, "unexpected ellipsis")
            zero = True
        match = WORD.match(line)
        if match:
            address = int(match[1], 16)
            if zero:
                for va in range(previous + 4, address, 4):
                    words[va] = b"\0" * 4
            zero = False
            previous = address
            words[address] = bytes.fromhex(match[2])
    return words

def prove(cc: Path, name: str, source: Path, subsystem: str, flags: tuple,
          providers: dict, text: int, data: int, rodata: int, bss: int,
          size: int, sha: str) -> bytes:
    obj, elf, ldscript, output = (BUILD / f"{name}.{ext}" for ext in ("o", "elf", "ld", "bin"))
    includes = (SDK / f"ee/rpc/{subsystem}/include", SDK / "ee/kernel/include",
                SDK / "ee/libc/include", ABI)
    run(cc, *flags, *(arg for path in includes for arg in ("-I", path)), "-c", source, "-o", obj)
    ldscript.write_text("\n".join(f"PROVIDE({k} = {v:#x});" for k, v in providers.items()) + f"""
SECTIONS {{
 .text {text:#x} : {{ *(.text) }}
 .data {data:#x} : {{ *(.data) }}
 .rodata {rodata:#x} : {{ *(.rodata) }}
 .bss {bss:#x} (NOLOAD) : {{ *(.bss) *(COMMON) }}
 /DISCARD/ : {{ *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }}
}}
""")
    run(cc.with_name("ee-ld"), "-EL", "-T", ldscript, obj, "-o", elf)
    run(cc.with_name("ee-objcopy"), "-j", ".text", "-O", "binary", elf, output)
    raw = output.read_bytes()
    require(len(raw) == size and digest(raw) == sha, f"{name}: frozen text mismatch")
    return raw

def main() -> None:
    from source_provenance import verify_archives
    verify_archives()
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    BUILD.mkdir(parents=True, exist_ok=True)
    mc = SDK / "ee/rpc/memorycard/src/libmc.c"
    pad = SDK / "ee/rpc/pad/src/libpad.c"
    require(digest(mc.read_bytes()) == MC_SHA and digest(pad.read_bytes()) == PAD_SHA, "original source drift")
    raw = pad.read_bytes()
    old, new = b"#define ROM_PADMAN 1", b"#define NEW_PADMAN 1"
    require(raw.count(old) == 1, "historical pad selector drift")
    variant = raw.replace(old, new, 1)
    require(digest(variant) == PAD_VARIANT_SHA, "pad variant drift")
    pad_variant = BUILD / "libpad-newpadman.c"
    pad_variant.write_bytes(variant)
    mc_raw = prove(cc, "libmc", mc, "memorycard", MC_FLAGS, MC_PROVIDERS,
                   0x1A0740, 0x425AC8, 0x1BA758, 0x4464C0, 5044,
                   "4f3de7bf33776596b9aa7c9f71d9c3d54f1418b65d6162019de33f0f86419427")
    words = mc_listing()
    require(all(words.get(0x1A0740 + i) == mc_raw[i:i+4] for i in range(0, len(mc_raw), 4)),
            "libmc listing mismatch")
    pad_raw = prove(cc, "libpad", pad_variant, "pad", PAD_FLAGS, PAD_PROVIDERS,
                    0x1A8420, 0x426524, 0x1BACC8, 0x447780, 3288,
                    "21d12d1511e5fe2e3538a24aa01414bb8242601b50bc9b9051557522ebb3e934")
    listing, known = runpy.run_path(str(ROOT / "tools/run-libpad-prefix-source-recovery.py"))["target_image"]()
    require(all(va in known for va in range(0x1A8420, 0x1A90F8))
            and listing[0xA8420:0xA90F8] == pad_raw, "libpad listing mismatch")
    print("PASS: libmc 5044/5044; libpad 3288/3288; total 8332 exact linked text bytes")

if __name__ == "__main__":
    main()
