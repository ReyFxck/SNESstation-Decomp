"""Rebuild the nonmatching GUI source independently and check its one-word residual."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from run_match_miner import COMMON_FLAGS, PROFILES

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x102ab0
SIZE = 2148
SOURCE = "src/ps2/reconstructed_reference/candidates/frontend_gui.cpp"
WITNESS = "matching/candidates/hunt1041_v81_final20_exact.S"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(cc, cxx, build):
    build = build / "gui-candidate"
    build.mkdir(parents=True, exist_ok=True)
    obj, exe = build / "gui.o", build / "gui.elf"
    subprocess.run([str(cxx), *COMMON_FLAGS, *PROFILES["os"],
                    "-fno-short-double", "-c", str(ROOT/SOURCE),
                    "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol("top_level_gui")
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != SIZE or len(masks) != 180 or not all(m.known for m in masks):
        raise ValueError("GUI candidate extent or relocations changed")
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_gui_candidate.ld"),
                    str(obj), "-o", str(exe)], check=True)
    final = ELFFile(exe)
    sym = final.find_symbol("top_level_gui")
    raw = final.symbol_bytes(sym, SIZE)
    if sym.value != BASE or sha(raw) != "8722cdd1afa96cffe7ae3197790703fc37c35996ddbabddbf6be2e5d3503e272":
        raise ValueError("linked GUI candidate changed")
    text = (ROOT/WITNESS).read_text().split("v81_00102ab0:", 1)[1].split(".size v81_00102ab0,", 1)[0]
    target = b"".join(int(x, 16).to_bytes(4, "little") for x in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", text))
    windows = json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    w = next(w for w in windows if w["address"] == BASE)
    if len(target) != SIZE or sha(target) != w["raw_sha256"] or w["size"] != SIZE:
        raise ValueError("GUI target witness changed")
    # Both streams load s6=1 at +0x18; no intervening instruction
    # writes s6. The sole difference at +0x2c assigns s7=s6 vs s7=1.
    if (raw[:0x2c] != target[:0x2c] or raw[0x30:] != target[0x30:]
            or raw[0x18:0x1c] != bytes.fromhex("01001624")
            or raw[0x2c:0x30] != bytes.fromhex("2db8c002")
            or target[0x2c:0x30] != bytes.fromhex("01001724")):
        raise ValueError("GUI residual is no longer the constant assignment")
    table = next(s for s in final.sections if s.name == ".rodata")
    if (table.address != 0x1b0ba0 or table.size != 16
            or final.data[table.offset:table.offset+16] != bytes.fromhex(
                "333333333333c33f333333333333c33f")):
        raise ValueError("GUI candidate scrolling constants changed")
    print("GUI candidate: 2148 bytes, 180 resolved relocations, one equivalent constant assignment. NOT an exact source entry.")
