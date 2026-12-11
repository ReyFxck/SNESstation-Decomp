"""Rebuild C4 partitions from the archived bodies and explicit PS2 ABI scaffolding."""
from pathlib import Path
import hashlib
import re
import subprocess

from compare_elf_functions import ELFFile
from build_source_tree import set_instruction_section_alignment
from preserved_snes9x import CORE, ROOT, preserved_source
from run_match_miner import COMMON_FLAGS, PROFILES

TASKS = (
    ("conv", "C4ConvOAM", 0x10c340, 952, 9),
    ("scale", "C4DoScaleRotate", 0x10c6f8, 1208, 29),
    ("transform", "C4TransformLines", 0x10cfa4, 772, 46),
    ("set", "S9xSetC4", 0x10d7dc, 2828, 128),
)

def body(text, name):
    # These archived functions use unindented closing braces, checked
    # against the complete staged body, not a normalized token comparison.
    match = re.search(r'^(?:static |extern "C" )?void ' + name +
                      r'\s*\([^\n]*\)\s*\{', text, re.M)
    end = re.search(r'^}', text[match.end():], re.M)
    return text[match.start():match.end() + end.end()]

def regenerate(stem, name, upstream, local):
    original = body(upstream, name)
    patched = re.sub(r'^(?:static )?void ', 'extern "C" void ', original)
    if stem == "set":
        old = "(tmp/READ_WORD(Memory.C4RAM+0x1f83))*READ_WORD(Memory.C4RAM+0x1f81)"
        if patched.count(old) != 1:
            raise ValueError("S9xSetC4 signed multiply patch context drift")
        patched = patched.replace(old, "(int32)(" + old + ")")
    existing = body(local, name)
    if patched != existing:
        raise ValueError("historical C4 body or comments differ: " + name)
    return local.replace(existing, patched, 1)

def verify(cxx, build, windows, add):
    upstream_path = CORE / "c4emu.cpp"
    upstream = preserved_source("c4emu.cpp").decode("latin-1")
    build = build / "c4-lineage"
    build.mkdir(parents=True, exist_ok=True)
    for stem, name, address, size, relocations in TASKS:
        local = ROOT / f"src/ps2/reconstructed_reference/frontend_c4{stem}.cpp"
        candidate = build / local.name
        candidate.write_text(regenerate(stem, name, upstream, local.read_text()))
        if candidate.read_bytes() != local.read_bytes():
            raise ValueError("generated C4 partition differs from src: " + name)
        obj = candidate.with_suffix(".o")
        extra = ("-fbuiltin",) if stem == "set" else ()
        subprocess.run([str(cxx), *COMMON_FLAGS, *PROFILES["os"], *extra,
                        "-c", str(candidate), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        sym = elf.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != size or len(masks) != relocations or not all(m.known for m in masks):
            raise ValueError("C4 object extent/relocation drift: " + name)
        set_instruction_section_alignment(obj, ".text", 4)
        linked = obj.with_suffix(".elf")
        subprocess.run([str(cxx.with_name("ee-ld")), "-EL", "-T",
                        str(ROOT / f"tools/reconstructed_frontend_c4{stem}.ld"),
                        str(obj), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        fs = final.find_symbol(name)
        if fs.value != address or fs.size != size:
            raise ValueError("C4 linked extent drift: " + name)
        raw = final.symbol_bytes(fs, size)
        # S9xSetC4 shares an audited partition with a local is_hex helper.
        # Verify both, but do not award full historical provenance to that row.
        if stem == "set":
            helper = final.find_symbol("is_hex")
            if helper.value != address + size or helper.size != 84:
                raise ValueError("S9xSetC4 companion extent drift")
            raw += final.symbol_bytes(helper, 84)
        w = next(w for w in windows if w["address"] == address)
        digest = hashlib.sha256(raw).hexdigest()
        if w["source_offset"] or w["new_bytes"] != w["size"] or len(raw) != w["size"] or digest != w["raw_sha256"]:
            raise ValueError("C4 linked target drift: " + name)
        if stem != "set":
            add(address, name, upstream_path, candidate, raw, "linked-target",
                "analysis/link_identity/code_windows.json#" + w["name"], digest)
        print(f"C4 lineage: {name} ({size} linked bytes, {relocations} relocations); "
              + ("mixed partition retained" if stem == "set" else "historical body verified"), flush=True)
