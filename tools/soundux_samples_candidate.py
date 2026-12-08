"""Verify the independently linked PS2 sound conversion candidate.

This candidate is not an exact source-proof entry. The final four
differing bytes exchange two stores inside each of two mono echo paths.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from build_source_tree import set_instruction_section_alignment
from compare_elf_functions import ELFFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "src/ps2/reconstructed_reference/candidates/soundux_samples.cpp"
WITNESS = "matching/candidates/hunt1041_v81_final20_exact.S"
BASE = 0x176594
SIZE = 5360
SYMBOL = "S9xMixSamplesO"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(cc, snes, build):
    build = build / "soundux-samples-candidate"
    build.mkdir(parents=True, exist_ok=True)
    obj = build / "samples.o"
    linked = build / "samples.elf"
    layout = snes.BUILD / "ps2-headers"
    includes = (snes.BUILD / "compat", snes.REF / "newlib-1.10.0-bac0006c-headers",
                layout, snes.REF / "snes9x-1.41-1-zlib")
    flags = [f for f in snes.FLAGS if f not in ("-O2", "-Os", "-fshort-double")] + ["-Os"]
    subprocess.run([str(snes.CXX), *flags, "-DZLIB", *("-I"+str(p) for p in includes),
                    "-c", str(ROOT / SOURCE), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol(SYMBOL)
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != SIZE or len(masks) != 216 or not all(m.known for m in masks):
        raise ValueError("soundux samples candidate object drift")
    set_instruction_section_alignment(obj, ".text", 4)
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT / "tools/reconstructed_soundux_samples_candidate.ld"),
                    str(obj), "-o", str(linked)], check=True)
    elf = ELFFile(linked)
    sym = elf.find_symbol(SYMBOL)
    raw = elf.symbol_bytes(sym, sym.size)
    if sym.value != BASE or sym.size != SIZE or sha(raw) != "6d8f23aac62e2b9c8a95920de7fd9d6466fc0e672f6fb8f500fd7f0035311c55":
        raise ValueError("soundux samples candidate linked hash drift")
    listing = (ROOT / WITNESS).read_text().split("v81_00176594:", 1)[1].split(".size v81_00176594,", 1)[0]
    target = b"".join(int(x, 16).to_bytes(4, "little") for x in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", listing))
    windows = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    window = next(w for w in windows if w["address"] == BASE)
    if len(target) != SIZE or sha(target) != window["raw_sha256"]:
        raise ValueError("soundux samples target witness drift")
    pairs = ((0x176d1c, 0x176d2c), (0x17702c, 0x17703c))
    offsets = {a-BASE for pair in pairs for a in pair}
    if {i for i, (a, b) in enumerate(zip(raw, target)) if a != b} != offsets:
        raise ValueError("soundux samples residual bytes changed")
    for first, last in pairs:
        i, j = first-BASE, last-BASE
        # sh a2,0(v1) and sh a2,2(v1) exchange positions. No intervening
        # reads: only stores to v0 and an unconditional branch whose delay
        # slot is the second v1 store.
        if (raw[i:i+4] != bytes.fromhex("000066a4") or
                raw[j:j+4] != bytes.fromhex("020066a4") or
                target[i:i+4] != raw[j:j+4] or target[j:j+4] != raw[i:i+4]):
            raise ValueError("soundux samples store pair drift")
        for k in range(i+4, j, 4):
            word = int.from_bytes(raw[k:k+4], "little")
            op = word >> 26
            if not ((op == 41 and (word >> 21 & 31) == 2 and (word >> 16 & 31) == 6)
                    or (op == 4 and (word >> 16 & 1023) == 0 and k == j-4)):
                raise ValueError("unexpected effect between soundux sample stores")
    print("Audio samples candidate: 5360 bytes, 216 resolved relocations, 4 differing bytes; NOT an exact source entry.")
