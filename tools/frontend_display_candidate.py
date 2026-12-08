"""Check the nonmatching display candidate independently, without promotion.

The four differences are restricted to argument setup within individual
basic blocks. Compare symbolic register/stack state after each block,
including the delay slot of the two unconditional branches.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess

from build_source_tree import set_instruction_section_alignment
from compare_elf_functions import ELFFile
from run_match_miner import COMMON_FLAGS, PROFILES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "src/ps2/reconstructed_reference/candidates/frontend_display.cpp"
WITNESS = "matching/candidates/hunt1041_v80_quickwins_exact.S"
BASE = 0x10038c
# First differing instruction through last differing instruction inclusive.
RANGES = ((0x10049c, 0x1004b0), (0x1004e4, 0x1004f8),
          (0x10052c, 0x100544), (0x100564, 0x10057c))


def words(data):
    return [int.from_bytes(data[i:i+4], "little") for i in range(0, len(data), 4)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def symbolic_state(block):
    reg = [("input", i) for i in range(32)]
    reg[0] = 0
    stack = {}
    jump = None
    for index, word in enumerate(block):
        opcode, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
        imm = word & 0xffff
        signed = imm - 65536 if imm & 0x8000 else imm
        if opcode == 9 and rs == 0 and rt in (10, 11):
            reg[rt] = signed
        elif opcode == 0 and word & 0x3f == 0x2d and rs == rt == 0 and (word >> 11) & 31 == 9:
            reg[9] = 0
        elif opcode == 43 and rs == 29 and signed in (8, 16) and rt in (2, 12, 18):
            if signed in stack:
                raise ValueError("duplicate outgoing stack slot write")
            stack[signed] = reg[rt]
        elif opcode == 4 and rs == rt == 0 and index == len(block)-2:
            jump = (index, signed)
        else:
            raise ValueError(f"unexpected instruction in scheduling-only block: {word:#010x}")
    return reg, stack, jump


def verify(cc, cxx, build):
    build = build / "display-candidate"
    build.mkdir(parents=True, exist_ok=True)
    obj = build / "display.o"
    exe = build / "display.elf"
    subprocess.run([str(cxx), *COMMON_FLAGS, *PROFILES["os"],
                    "-c", str(ROOT/SOURCE), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol("init_display")
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != 548 or len(masks) != 47 or not all(m.known for m in masks):
        raise ValueError("display candidate object changed")
    set_instruction_section_alignment(obj, ".text", 4)
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_display_candidate.ld"),
                    str(obj), "-o", str(exe)], check=True)
    linked = ELFFile(exe)
    sym = linked.find_symbol("init_display")
    raw = linked.symbol_bytes(sym, sym.size)
    if sym.value != BASE or sha(raw) != "edcd2f355b46fad4f2f90fa6ae7e637da72588973d14bd0796d1698c76b0ab45":
        raise ValueError("linked display candidate changed")
    text = (ROOT/WITNESS).read_text().split("v80_0010038c:",1)[1].split(".size v80_0010038c,",1)[0]
    target = b"".join(int(x, 16).to_bytes(4, "little") for x in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", text))
    windows = json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    w = next(w for w in windows if w["address"] == BASE)
    if len(raw) != len(target) or sha(target) != w["raw_sha256"] or len(target) != w["size"]:
        raise ValueError("display target witness changed")
    permitted = set()
    for start, end in RANGES:
        a, b = start-BASE, end-BASE
        x, y = words(raw[a:b]), words(target[a:b])
        if sorted(x) != sorted(y) or symbolic_state(x) != symbolic_state(y):
            raise ValueError(f"display argument state changed at {start:#x}")
        permitted.update(range(a,b))
    differences = [i for i, (a,b) in enumerate(zip(raw,target)) if a != b]
    if len(differences) != 68 or not set(differences) <= permitted:
        raise ValueError("unexpected display byte difference")
    insns = sum(x != y for x,y in zip(words(raw),words(target)))
    if insns != 20:
        raise ValueError("display candidate instruction count changed")
    print("Display candidate: 548 bytes, 47 resolved relocations, 68 differing bytes in 20 instructions; four equivalent argument schedules. NOT an exact source entry.")
