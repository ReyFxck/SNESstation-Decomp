#!/usr/bin/env python3
"""Check pinned ZIP source objects and gsLib archive functions against public listings.

Only instruction bits controlled by recognized relocations may be ignored.
Missing listing words are never inferred, except explicit objdump zero runs.
An object match does not establish the identity of its original source.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
import subprocess
import zipfile
from pathlib import Path

from compare_elf_functions import ELFFile, compare_function
from libgcc_contracts import resolve_tool
from historical_data import relocations

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
BUILD = ROOT / "build/matching/gslib-legacy-zip-audit"
OUT = ROOT / "analysis/functions/gslib_legacy_zip_audit.tsv"
GS = REF / "pgen-403f1710-build-runtime"
GS_SOURCE = REF / "gslib-0.51-20050702"
MEMBERS = ("gsDriver.o", "gsPipe.o", "gsFont.o", "hw.o")
FLAGS = ("-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer", "-fstrict-aliasing",
         "-fno-common", "-fshort-double", "-mlong64", "-mhard-float", "-mno-abicalls",
         "-march=r5900", "-mtune=r5900", "-Os", "-DPS2_EE", "-D_EE", "-DLSB_FIRST",
         "-DALIGN_DWORD", "-DCODE_PLATFORM=3")
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def listing_words(paths):
    words = {}
    def put(address, data):
        if address in words and words[address] != data:
            raise ValueError(f"conflicting listing word {address:#x}")
        words[address] = data
    for path in paths:
        previous = None
        skipped = False
        for line in path.read_text().splitlines():
            if line.strip() == "...":
                if previous is None:
                    raise ValueError(f"unbounded ellipsis: {path}")
                skipped = True
                continue
            match = INSN.match(line)
            if not match:
                continue
            address = int(match[1], 16)
            if skipped:
                for a in range(previous + 4, address, 4):
                    put(a, bytes(4))
                skipped = False
            put(address, bytes.fromhex(match[2]))
            previous = address
    return words


def compare_extent(words, address, end, elf, symbol, allow_padding=False):
    """Compare the complete named symbol, and optionally prove actual zero padding."""
    extent = end - address
    sym = elf.find_symbol(symbol)
    size = sym.size
    if not size or size % 4 or extent % 4:
        raise ValueError(f"invalid symbol size {symbol}")
    padding = 0
    if allow_padding and size + 4 == extent:
        section = elf.sections[sym.section_index]
        at = section.offset + sym.value - section.address + size
        if (at + 4 <= section.offset + section.size
                and elf.data[at:at + 4] == bytes(4)
                and words.get(address + size) == bytes(4)):
            padding = 4
    if any(a not in words for a in range(address, end, 4)):
        return "LISTING_INCOMPLETE", size, padding, "", "", ""
    raw = b"".join(words[a] for a in range(address, end - padding, 4))
    result = compare_function(raw, 0, extent - padding, elf, symbol)
    status = ("MATCH" if result.matching and not result.unknown_relocation_types else "DIFFERENT")
    return status, size, padding, result.differing_bytes, result.raw_equal, len(result.relocation_ranges)


def gslib_name(symbol, demangled):
    if not symbol.startswith("_Z"):
        return symbol
    name = demangled.split("(")[0].replace("::", "_")
    if symbol == "_Z9InitGraphii":
        return "InitGraphField"
    if symbol == "_ZN6gsPipeaSERKS_":
        return "gsPipe_operator_assign"
    m = re.match(r"_ZN(?:6|8)(gsPipe|gsDriver)([CD])([12])E(.*)", symbol)
    if m:
        cls, kind, variant, args = m.groups()
        copy = "copy_" if kind == "C" and args == "RKS_" else ""
        return f"{cls}_{copy}{'ctor' if kind == 'C' else 'dtor'}_{'A' if variant == '2' else 'B'}"
    return name


def verify_sources(directory):
    for line in (directory / "SOURCE.sha256").read_text().splitlines():
        digest, name = line.split()
        file = directory / name
        if not file.resolve().is_relative_to(directory.resolve()) or sha(file.read_bytes()) != digest:
            raise ValueError(f"source drift: {directory / name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gslib-archive", type=Path, required=True,
                        help="lib/gslib051/lib/libgs.a from the pinned PGEN revision")
    parser.add_argument("--distribution-zip", type=Path,
                        help="optionally verify each preserved file against the original ZIP")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = (GS / "GSLIB_ARCHIVE.sha256").read_text().split()[0]
    if sha(args.gslib_archive.read_bytes()) != expected:
        raise SystemExit("gsLib archive SHA-256 mismatch")
    verify_sources(GS_SOURCE)
    for header in ("gsDefs.h", "gsDriver.h", "gsFont.h", "gsPipe.h", "hw.h"):
        if (GS_SOURCE / "source" / header).read_bytes() != (GS / "lib/gslib051/include" / header).read_bytes():
            raise SystemExit(f"gsLib historical header differs: {header}")
    if args.distribution_zip:
        if sha(args.distribution_zip.read_bytes()) != "9617072403d7d9a3394a970f8cb401081338313761983484306eb577276a7683":
            raise SystemExit("gsLib official ZIP SHA-256 mismatch")
        with zipfile.ZipFile(args.distribution_zip) as z:
            if z.testzip() or sha(z.read("gslib/lib/libgs.a")) != expected:
                raise SystemExit("gsLib official ZIP archive differs")
            for line in (GS_SOURCE / "SOURCE.sha256").read_text().splitlines():
                digest, name = line.split()
                if sha(z.read("gslib/" + name)) != digest:
                    raise SystemExit(f"gsLib official ZIP file differs: {name}")
    cc = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    cxx = resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"))
    BUILD.mkdir(parents=True, exist_ok=True)
    listings = ROOT / "analysis/functions"
    words = listing_words(sorted(listings.glob("gslib_*.asm")) +
                          sorted(listings.glob("unzip_*.asm")) +
                          [listings / "unreduce_0018e4c0.asm"])
    with (ROOT / "analysis/progress_targets.csv").open() as stream:
        targets = {int(r["address"], 16): r["name"] for r in csv.DictReader(stream)}
    boundaries = sorted(targets)
    rows = []
    def audit(elf, address, end, symbol, kind, source, padding=False):
        status, size, pad, diff, raw, relocs = compare_extent(words, address, end, elf, symbol, padding)
        rows.append(dict(address=f"0x{address:08x}", name=targets[address],
                         kind=kind, source=source, symbol=symbol, target_size=end-address,
                         symbol_size=size, padding_bytes=pad, result=status, differing_bytes=diff,
                         raw_equal=raw, relocation_ranges=relocs))
    for lineage in ("pgen-403f1710-unzip", "snes9x-1.41-1-unzip"):
        directory = REF / lineage
        verify_sources(directory)
        for stem in ("explode", "unreduce"):
            obj = BUILD / f"{lineage}-{stem}.o"
            subprocess.run([cc, *FLAGS, "-I", ROOT / "matching/ee_abi_compat/pgen-unzip",
                            "-I", directory, "-I", REF / "pgen-403f1710-gzio",
                            "-c", directory / f"{stem}.c", "-o", obj], check=True)
            elf = ELFFile(obj)
            names = {s.name for s in elf.symbols if s.size and s.info & 15 == 2}
            for address, end in zip(boundaries, boundaries[1:]):
                if 0x18C124 <= address < 0x18EA58 and targets[address] in names:
                    audit(elf, address, end, targets[address], "historical-source",
                          (directory / f"{stem}.c").relative_to(ROOT).as_posix())
    ar = cc.with_name("ee-ar")
    archive = args.gslib_archive.resolve()
    if subprocess.check_output([ar, "t", archive], text=True).splitlines() != list(MEMBERS):
        raise SystemExit("unexpected archive member roster")
    for member in MEMBERS:
        obj = BUILD / member
        obj.write_bytes(subprocess.check_output([ar, "p", archive, member]))
        elf = ELFFile(obj)
        symbols = [s.name for s in elf.symbols if s.size and s.info & 15 == 2]
        demangled = subprocess.check_output([cc.with_name("ee-c++filt"), *symbols], text=True).splitlines()
        names = {}
        for symbol, dem in zip(symbols, demangled, strict=True):
            name = gslib_name(symbol, dem)
            if name in names:
                raise ValueError(f"ambiguous historical symbol: {name}")
            names[name] = symbol
        for address, end in zip(boundaries, boundaries[1:]):
            if 0x198C58 <= address < 0x19BE70 and targets[address] in names:
                audit(elf, address, end, names[targets[address]], "historical-object",
                      f"pgen-403f1710:lib/gslib051/lib/libgs.a({member})", True)
    # Original hw.c independently regenerates all instructions and data in
    # the distributed member, including its relocation-controlled addends.
    hardware = BUILD / "hw-recompiled.o"
    subprocess.run([cc, "-O2", "-D_EE", "-G0", "-EL", "-mno-abicalls",
                    "-march=r5900", "-mtune=r5900", "-w",
                    "-c", GS_SOURCE / "source/hw.c", "-o", hardware], check=True)
    original = ELFFile(BUILD / "hw.o")
    rebuilt = ELFFile(hardware)
    for name in (".text", ".data", ".rel.text"):
        def section_bytes(elf):
            section = next(s for s in elf.sections if s.name == name)
            return elf.data[section.offset:section.offset + section.size]
        if section_bytes(original) != section_bytes(rebuilt):
            raise SystemExit(f"gsLib hw.c rebuild differs in {name}")
    # All available linked target words must also match, without reloc masks.
    script = BUILD / "hw.ld"
    script.write_text("SECTIONS { .text 0x19bd38 : { *(.text) } "
                      ".data 0x425a28 : { *(.data) } "
                      "/DISCARD/ : { *(.pdr) *(.reginfo) *(.mdebug*) *(.comment) *(.note*) } }\n")
    subprocess.run([cc.with_name("ee-ld"), "-EL", "-T", script, hardware,
                    "-o", BUILD / "hw.elf"], check=True)
    subprocess.run([cc.with_name("ee-objcopy"), "-j", ".text", "-O", "binary",
                    BUILD / "hw.elf", BUILD / "hw.text"], check=True)
    linked = (BUILD / "hw.text").read_bytes()
    if len(linked) != 312 or any(linked[a-0x19bd38:a-0x19bd38+4] != words[a]
                                for a in range(0x19bd38, 0x19be70, 4) if a in words):
        raise SystemExit("gsLib linked hw.c differs from public listing")
    for address, end in zip(boundaries, boundaries[1:]):
        if 0x19bd38 <= address < 0x19be70:
            audit(rebuilt, address, end, targets[address], "historical-source",
                  (GS_SOURCE / "source/hw.c").relative_to(ROOT).as_posix(), True)
    print("gsLib hw.c: 312 text and 16 data bytes match bundled object; all published linked words match")
    # Rebuild the complete three C++ translation units with the original
    # headers and the PS2LIB-compatible historical ABI.
    abi = REF / "ps2dev-bac0006c-abi"
    sdk = REF / "ps2sdk-01d62501-runtime"
    cpp_objects = []
    for stem in ("gsDriver", "gsPipe", "gsFont"):
        source = GS_SOURCE / "source" / f"{stem}.cpp"
        obj = BUILD / f"{stem}-recompiled.o"
        subprocess.run([cxx, "-O2", "-D_EE", "-G0", "-EL", "-mno-abicalls",
                        "-march=r5900", "-mtune=r5900", "-fno-exceptions", "-fno-rtti", "-w",
                        "-I", sdk / "ee/kernel/include", "-I", abi / "ps2sdk/common/include",
                        "-I", sdk / "ee/libc/include", "-I", abi / "ps2sdk/ee/libc/include",
                        "-c", source, "-o", obj], check=True)
        cpp_objects.append(obj)
        original = ELFFile(BUILD / f"{stem}.o")
        rebuilt = ELFFile(obj)
        sections = [s for s in original.sections if s.name in (".text", ".data", ".rodata", ".bss")
                    or s.name.startswith(".gnu.linkonce.t.")]
        for section in sections:
            peer = next((s for s in rebuilt.sections if s.name == section.name), None)
            if peer is None or section.size != peer.size:
                raise SystemExit(f"{stem} changed extent: {section.name}")
            if section.type != 8 and original.data[section.offset:section.offset+section.size] != rebuilt.data[peer.offset:peer.offset+peer.size]:
                raise SystemExit(f"{stem} changed bytes: {section.name}")
            if relocations(original, section.index) != relocations(rebuilt, peer.index):
                raise SystemExit(f"{stem} changed semantic relocations: {section.name}")
        def functions(elf):
            return sorted((s.name, s.value, s.size, elf.sections[s.section_index].name)
                          for s in elf.symbols if s.info & 15 == 2 and s.size)
        if functions(original) != functions(rebuilt):
            raise SystemExit(f"{stem}: changed function roster")
        for row in list(rows):
            if row["kind"] == "historical-object" and row["source"].endswith(f"({stem}.o)"):
                address = int(row["address"], 16)
                end = address + row["target_size"]
                audit(rebuilt, address, end, row["symbol"], "historical-source",
                      source.relative_to(ROOT).as_posix(), True)
        print(f"gsLib {stem}.cpp: all code, constant data, function extents and semantic relocations match bundled object")
    # Unlike normalization, this resolves providers to fixed target addresses.
    # The separate weak inline COMDAT lies at 0x1b0790, not after hw.c.
    script = BUILD / "gslib.ld"
    script.write_text("""PROVIDE(FlushCache = 0x19ceb0); PROVIDE(iFlushCache = 0x19cec0);
PROVIDE(free = 0x19e784); PROVIDE(memalign = 0x19e698);
PROVIDE(memcpy = 0x19c364); PROVIDE(puts = 0x19e414);
SECTIONS {
  .text 0x198c58 : { gsDriver-recompiled.o(.text) gsPipe-recompiled.o(.text) gsFont-recompiled.o(.text) hw-recompiled.o(.text) }
  .text.inline 0x1b0790 : { gsFont-recompiled.o(.gnu.linkonce.t._ZN8gsDriver17getTexSizeFromIntEi) }
  .rodata 0x1ba248 : { gsDriver-recompiled.o(.rodata) gsPipe-recompiled.o(.rodata) gsFont-recompiled.o(.rodata) }
  .data 0x425a28 : { hw-recompiled.o(.data) }
  .bss 0x43ecd0 (NOLOAD) : { gsPipe-recompiled.o(.bss) }
  /DISCARD/ : { *(.pdr) *(.reginfo) *(.mdebug*) *(.comment) *(.note*) }
}
""")
    run_objects = [p.name for p in [*cpp_objects, hardware]]
    subprocess.run([cc.with_name("ee-ld"), "-EL", "-T", script.name,
                    *run_objects, "-o", "gslib.elf"], cwd=BUILD, check=True)
    for section in ("text", "rodata", "text.inline"):
        subprocess.run([cc.with_name("ee-objcopy"), "-j", "." + section, "-O", "binary",
                        "gslib.elf", "gslib." + section], cwd=BUILD, check=True)
    text = (BUILD / "gslib.text").read_bytes()
    if len(text) != 12824 or sha(text) != "5de30e09a0597d71d376aa8dccefc2d7f676c2c4ca39ce7958a449292d1e89ec":
        raise SystemExit("linked gsLib text drift")
    covered = [a for a in words if 0x198c58 <= a < 0x19be70]
    if len(covered) != 3184 or any(text[a-0x198c58:a-0x198c58+4] != words[a] for a in covered):
        raise SystemExit("linked gsLib code differs from public listing")
    rodata = (BUILD / "gslib.rodata").read_bytes()
    expected_rodata = [(0, 152, "c82d7de0320af4f6b98f03fe8bbeb8a428c1dac7ec7d09df5f962e6d8dbbfd9f"),
                       (152, 296, "62fd614828a619a47eaccbae4d5212a07b2e52d993f61d4e084b95f5364410ed"),
                       (448, 84, "a8ada467c705deb324357fcca9ab97730c37863b3f421df9726ca4bbde613591")]
    if len(rodata) != 532 or any(sha(rodata[start:start+size]) != digest for start,size,digest in expected_rodata):
        raise SystemExit("gsLib rodata differs from frozen target hashes")
    print("gsLib linked: 12,736/12,824 published text bytes checked, 532/532 target-hashed rodata bytes exact")
    for row in rows:
        row["linked_listing_equal"] = ""
        if row["kind"] == "historical-source" and row["source"].startswith(GS_SOURCE.relative_to(ROOT).as_posix()):
            # All available linked words have been checked above. Only a
            # complete extent can be designated a linked-source match.
            row["linked_listing_equal"] = "True" if row["result"] == "MATCH" else "INCOMPLETE"
    rows.sort(key=lambda r: (r["kind"], r["address"], r["source"]))
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        if OUT.read_text() != buffer.getvalue():
            raise SystemExit("historical function audit changed")
    else:
        OUT.write_text(buffer.getvalue())
    from collections import Counter
    for kind in ("historical-source", "historical-object"):
        print(kind, dict(Counter(r["result"] for r in rows if r["kind"] == kind)))


if __name__ == "__main__":
    main()
