#!/usr/bin/env python3
"""Rebuild unmodified Snes9x implementation units against existing frozen proofs.

The historical PS2 header profile is a reconstruction, not original SNES
Station headers. Match the original function symbol, extent, raw instruction
hash and (when available) relocation-normalized hash from the prior proof.
Never claim a newly compared private ELF or promote a hash-only guess.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare_elf_functions import ELFFile
from build_source_tree import SOURCE_FIXED_FLAGS
from source_provenance import verify_archives, PROOF_LEVELS

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
CORE = REF / "snes9x-1.41-1-core"
PRESERVED = ROOT / "src/snes9x/historical_reference"
BUILD = ROOT / "build/archived-snes9x-proof"
OUT = ROOT / "analysis/functions/archived_snes9x_source_audit.tsv"
CXX = ROOT / "build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"
FLAGS = tuple(f for f in SOURCE_FIXED_FLAGS["src/snes9x/native_cpu_interrupts.cpp"] if f != "-ffunction-sections")
UNITS = ("2XSAI.CPP", "APU.CPP", "CHEATS.CPP", "CLIP.CPP", "CPU.CPP", "CPUEXEC.CPP",
         "CPUOPS.CPP", "DMA.CPP", "DSP1.CPP", "DSP1EMU.C", "GFX.CPP", "GLOBALS.CPP",
         "MEMMAP.CPP", "SA1CPU.CPP", "SDD1.CPP", "SNAPSHOT.CPP", "SNES9X.CPP",
         "SOUNDUX.CPP", "SPC700.CPP", "TILE.CPP", "c4.cpp", "c4emu.cpp", "cheats2.cpp",
         "data.cpp", "dsp2emu.c", "fxemu.cpp", "fxinst.cpp", "obc1.cpp", "ppu.cpp",
         "sa1.cpp", "seta.cpp", "seta010.cpp", "seta011.cpp", "seta018.cpp",
         "snaporig.cpp", "sound.cpp", "spc7110.cpp", "srtc.cpp")
FIELDS = ("address", "symbol", "size", "source", "source_sha256", "header_profile",
          "compiler_profile", "historical_raw_sha256", "normalized_sha256",
          "witness", "witness_proof", "witness_linked_sha256", "status")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_rows():
    targets = {r["address"] for r in csv.DictReader((ROOT / "analysis/progress_targets.csv").open())}
    for path in sorted((ROOT / "analysis/functions").glob("*exact*.tsv")):
        for row in csv.DictReader(path.open(), delimiter="\t"):
            if row.get("address") not in targets or row.get("proof_level") not in PROOF_LEVELS:
                continue
            raw = row.get("historical_raw_sha256") or row.get("raw_sha256")
            linked = row.get("target_sha256") or row.get("linked_sha256")
            if not raw or len(raw) != 64 or not linked or len(linked) != 64:
                continue
            names = {row.get("symbol"), row.get("historical_symbol"), row.get("reference_symbol")}
            yield path, row, raw, linked, names - {None, ""}

    frozen = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    for row in frozen:
        address = f"0x{row['address']:08x}"
        if (address not in targets or not row["symbol"] or row["source_offset"] != 0
                or row["size"] != row["new_bytes"]
                or not ("/snes/" in row["object"] or "/snes9x/" in row["object"])):
            continue
        yield ROOT / "analysis/link_identity/code_windows.json", {
            "address": address, "size": str(row["size"]), "proof_level": "frozen-code-window",
            "relocations": str(row["relocations"]),
        }, row["raw_sha256"], "", {row["symbol"]}


# Header-only profile copied from the frozen V52 recipe.
def patch_layout_headers(layout: Path, replace_once) -> None:
    getset = layout / "getset.h"
    function_marker = "INLINE uint16 S9xGetWord (uint32 Address)"
    replace_once(
        getset,
        function_marker,
        "struct Hunt1041UnalignedUint32\n"
        "{\n"
        "    uint32 value;\n"
        "} __attribute__((packed));\n\n"
        + function_marker,
        "S9xGetWord packed access type",
    )
    replace_once(
        getset,
        "#ifdef FAST_LSB_WORD_ACCESS\n"
        "\t\treturn (*(uint16 *) (GetAddress + (Address & 0xffff)));\n"
        "#else",
        "#ifdef FAST_LSB_WORD_ACCESS\n"
        "\t\tregister uint32 value __asm__ (\"$16\") =\n"
        "\t\t\t((Hunt1041UnalignedUint32 *)\n"
        "\t\t\t (GetAddress + (Address & 0xffff)))->value;\n"
        "\t\tvalue &= 0xffff;\n"
        "\t\t__asm__ (\"\" : \"+r\" (value));\n"
        "\t\treturn value;\n"
        "#else",
        "S9xGetWord access",
    )

    replace_once(
        layout / "port.h",
        "/* #define PIXEL_FORMAT RGB565 */\n#define GFX_MULTI_FORMAT",
        "#define PIXEL_FORMAT BGR555\n"
        "/* Fixed 15-bit pixel profile used by the PS2 frontend. */",
        "BGR555",
    )
    replace_once(
        layout / "snes9x.h",
        "  /*   uint32 StrikeGunnerOffsetHack; */\n"
        "    bool8  ChuckRock;",
        "  /*   uint32 StrikeGunnerOffsetHack; */\n"
        "    bool8  PS2PortLayoutByte;\n"
        "    bool8  ChuckRock;",
        "Settings one-byte port layout",
    )



def preserved_source(unit):
    """Return the archived bytes from the readable, complete src copy."""
    original = (CORE / unit).read_bytes()
    recovered = (PRESERVED / unit).read_bytes().decode("utf-8").encode("latin-1")
    if recovered != original:
        raise ValueError("preserved source differs from pinned upstream: " + unit)
    return recovered


def prepare():
    sys.path.insert(0, str(ROOT / "tools/history/research"))
    import hunt1041_v52_closure as recipe
    verify_archives()
    preserved = {unit: preserved_source(unit) for unit in UNITS}
    BUILD.mkdir(parents=True, exist_ok=True)
    compat = BUILD / "compat"
    compat.mkdir(exist_ok=True)
    recipe.write_compat_headers(compat)
    for profile in ("pristine", "ps2-headers"):
        layout = BUILD / profile
        if layout.exists():
            shutil.rmtree(layout)
        shutil.copytree(CORE, layout)
        shutil.copytree(REF / "snes9x-1.41-1-unzip", layout / "unzip")
        if profile == "ps2-headers":
            patch_layout_headers(layout, recipe.replace_once)
        for unit, data in preserved.items():
            # Keep the historical include layout and original source encoding,
            # but actually compile the verified copy under src.
            (layout / unit).write_bytes(data)
            if (CORE / unit).read_bytes() != (layout / unit).read_bytes():
                raise SystemExit("implementation source was modified: " + unit)


def compile_one(task):
    unit, headers, profile = task
    layout = BUILD / headers
    flags = list(FLAGS)
    if profile.startswith("normal"):
        flags.remove("-fshort-double")
    if profile.endswith("zlib"):
        flags += ["-DZLIB"]
    out = BUILD / ("objects/" + headers + "/" + profile + "/" + unit + ".o")
    out.parent.mkdir(parents=True, exist_ok=True)
    includes = [BUILD / "compat", REF / "newlib-1.10.0-bac0006c-headers", layout,
                layout / "unzip", REF / "snes9x-1.41-1-zlib"]
    result = subprocess.run([str(CXX), *flags, *("-I" + str(p) for p in includes),
                             "-x", "c++", "-c", str(layout / unit), "-o", str(out)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        out.with_suffix(".log").write_bytes(result.stderr)
        return task, None
    return task, out


def normalize(elf, symbol, raw):
    buf = bytearray(raw)
    for mask in elf.relocation_masks(symbol, symbol.size):
        if not mask.known:
            return None
        for index, value in enumerate(mask.mask_bytes):
            buf[mask.start + index] &= 255 ^ value
    return sha(buf)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if (subprocess.check_output([CXX, "-dumpmachine"], text=True).strip() != "ee"
            or subprocess.check_output([CXX, "-dumpversion"], text=True).strip() != "3.2.2"):
        raise SystemExit("archived Snes9x requires historical EE GCC 3.2.2")
    prepare()
    witnesses = list(load_rows())
    by_hash = {}
    for witness in witnesses:
        by_hash.setdefault(witness[2], []).append(witness)
    tasks = [(unit, headers, profile) for headers in ("pristine", "ps2-headers")
             for profile in ("short-zlib", "short-stdio", "normal-zlib", "normal-stdio")
             for unit in UNITS]
    matches = {}
    fails = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for task, path in pool.map(compile_one, tasks):
            unit, headers, profile = task
            if path is None:
                fails.append(task)
                continue
            elf = ELFFile(path)
            for sym in elf.symbols:
                if sym.info & 15 != 2 or not sym.size or not 0 < sym.section_index < len(elf.sections):
                    continue
                raw = elf.symbol_bytes(sym, sym.size)
                digest = sha(raw)
                if digest not in by_hash:
                    continue
                for witness, row, _, linked, names in by_hash[digest]:
                    if str(sym.size) != row["size"] or sym.name not in names:
                        continue
                    norm = normalize(elf, sym, raw)
                    if (norm is None or (row.get("normalized_sha256") and norm != row["normalized_sha256"])
                            or (row["proof_level"] == "frozen-code-window" and
                                len(elf.relocation_masks(sym, sym.size)) != int(row["relocations"]))):
                        continue
                    record = dict(address=row["address"], symbol=sym.name, size=str(sym.size),
                                  source=(CORE / unit).relative_to(ROOT).as_posix(),
                                  source_sha256=sha((CORE / unit).read_bytes()), header_profile=headers,
                                  compiler_profile=profile, historical_raw_sha256=digest,
                                  normalized_sha256=norm, witness=witness.relative_to(ROOT).as_posix(),
                                  witness_proof=row["proof_level"], witness_linked_sha256=linked,
                                  status="ARCHIVED_IMPLEMENTATION_REBUILT")
                    matches.setdefault(row["address"], []).append(record)
    rows = []
    for address, candidates in sorted(matches.items()):
        linked_candidates = [r for r in candidates if r["witness_linked_sha256"]]
        candidates = linked_candidates or candidates
        if len({(r["source"], r["symbol"]) for r in candidates}) != 1:
            print("ambiguous source", address)
            continue
        rows.append(candidates[0])
    buf = io.StringIO(newline="")
    wr = csv.DictWriter(buf, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    if args.check:
        # Validate every frozen claim, not the host-dependent discovery set.
        # Different host builds of GCC can expose additional candidates (or
        # additional ambiguous inline copies). Never silently promote these,
        # and never accept a missing or changed frozen witness.
        frozen = list(csv.DictReader(OUT.open(), delimiter="\t"))
        addresses = {r["address"] for r in frozen}
        if len(addresses) != len(frozen):
            raise SystemExit("duplicate address in archived Snes9x proof ledger")
        unavailable = [r["address"] for r in frozen
                       if r not in matches.get(r["address"], [])]
        if unavailable:
            raise SystemExit("archived Snes9x frozen witnesses did not reproduce: "
                             + ", ".join(unavailable))
        print(f"verified {len(frozen)} frozen Snes9x witnesses")
        print(f"additional uncommitted discovery candidates: {len(set(matches) - addresses)}")
    else:
        OUT.write_text(buf.getvalue())
    print(f"archived Snes9x: {len(rows)} unique audited addresses, {len(tasks)-len(fails)}/{len(tasks)} builds succeeded")
    print("compile failures:", sorted({unit for unit, _, _ in fails}))


if __name__ == "__main__":
    main()
