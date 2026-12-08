"""Check the independently compiled main-loop candidate without promotion."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

from compare_elf_functions import ELFFile
from run_match_miner import COMMON_FLAGS, PROFILES

ROOT = Path(__file__).resolve().parents[1]
BASE, SIZE = 0x104f18, 1944
SOURCE = "src/ps2/reconstructed_reference/candidates/frontend_main.cpp"
WITNESS = "matching/candidates/hunt1041_v81_final20_exact.S"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(cc, cxx, build):
    build = build / "main-candidate"
    build.mkdir(parents=True, exist_ok=True)
    obj, exe = build / "main.o", build / "main.elf"
    subprocess.run([str(cxx), *COMMON_FLAGS, *PROFILES["os"],
                    "-c", str(ROOT/SOURCE), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol("main_candidate")
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != SIZE or len(masks) != 220 or not all(m.known for m in masks):
        raise ValueError("main candidate extent or relocations changed")
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_main_candidate.ld"),
                    str(obj), "-o", str(exe)], check=True)
    final = ELFFile(exe)
    sym = final.find_symbol("main_candidate")
    raw = final.symbol_bytes(sym, SIZE)
    if sym.value != BASE or sha(raw) != "b7ba36b4b7f11895486b53e7adbb21057614ce4add7addfb7c6c5a420298fc8e":
        raise ValueError("linked main candidate changed")
    text = (ROOT/WITNESS).read_text().split("v81_00104f18:", 1)[1].split(".size v81_00104f18,", 1)[0]
    target = b"".join(int(x, 16).to_bytes(4, "little") for x in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", text))
    windows = json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    w = next(w for w in windows if w["address"] == BASE)
    if len(target) != SIZE or sha(target) != w["raw_sha256"] or w["size"] != SIZE:
        raise ValueError("main target witness changed")
    # The sole residual consists of permuted byte stores to distinct
    # settings offsets, with no intervening read or register modification.
    a, b = 0x1052b0-BASE, 0x1052dc-BASE
    if raw[:a] != target[:a] or raw[b:] != target[b:]:
        raise ValueError("main residual escaped its settings-store block")
    def stores(block):
        out = {}
        for i in range(0, len(block), 4):
            word = int.from_bytes(block[i:i+4], "little")
            op, rs, rt, off = word >> 26, (word >> 21) & 31, (word >> 16) & 31, word & 0xffff
            if op != 40 or rs != 16 or off in out:
                raise ValueError("settings block no longer consists of disjoint byte stores")
            out[off] = rt
        return out
    if stores(raw[a:b]) != stores(target[a:b]):
        raise ValueError("settings store effect changed")
    if sum(x != y for x, y in zip(raw, target)) != 6:
        raise ValueError("main candidate residual size changed")
    print("Main candidate: 1944 bytes, 220 resolved relocations, six differing bytes in three equivalent settings stores. NOT an exact source entry.")
