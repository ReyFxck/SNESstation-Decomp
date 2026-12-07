#!/usr/bin/env python3
"""Inventory original zlib functions after rerunning the established source gates."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import subprocess
import sys
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/functions/archived_zlib_source_audit.tsv"
REF = ROOT / "third_party/historical_refs"
BUILD = ROOT / "build/matching"
# All ranges are already checked by the named proofs. The four archive units
# use frozen source slices plus partial listings, NOT complete linked listings.
UNITS = (
    ("buffer-api", "zlib-buffer-api", "compress", "zlib-1.1.3", 0x190700, 0x1907E8, True),
    ("buffer-api", "zlib-buffer-api", "uncompr", "zlib-1.1.3", 0x1907E8, 0x1908BC, True),
    ("huffman", "archive-deflate", "deflate", "snes9x-1.41-1-zlib", 0x1908BC, 0x19272C, False),
    ("huffman", "archive-inflate", "inflate", "snes9x-1.41-1-zlib", 0x19272C, 0x193094, False),
    ("huffman", "archive-crc32", "crc32", "snes9x-1.41-1-zlib", 0x193094, 0x193290, False),
    ("huffman", "blocks", "infblock", "snes9x-1.41-1-zlib", 0x194628, 0x19533C, True),
    ("decoder", "decoder", "infcodes", "zlib-1.1.3", 0x19533C, 0x195B40, True),
    ("decoder", "decoder", "inffast", "zlib-1.1.3", 0x195B40, 0x195F80, True),
    ("huffman", "trees", "inftrees", "snes9x-1.41-1-zlib", 0x195F80, 0x1967E8, True),
    ("huffman", "trees", "infutil", "snes9x-1.41-1-zlib", 0x1967E8, 0x196980, True),
    ("huffman", "archive-trees", "trees", "snes9x-1.41-1-zlib", 0x196980, 0x198A58, False),
    ("zutil-adler", "zutil-adler", "zutil", "zlib-1.1.3", 0x198A58, 0x198AC0, True),
    ("zutil-adler", "zutil-adler", "adler32", "zlib-1.1.3", 0x198AC0, 0x198C58, True),
)
FIELDS = ("address", "symbol", "size", "source", "source_sha256", "proof", "witness", "linked_sha256")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    verify_archives()
    for proof in sorted({u[0] for u in UNITS}):
        runner = ROOT / f"tools/run-zlib-{proof}-source-recovery.py"
        subprocess.run([sys.executable, str(runner)], check=True, stdout=subprocess.DEVNULL)
    targets = {int(r["address"], 16): r["name"] for r in csv.DictReader((ROOT / "analysis/progress_targets.csv").open())}
    rows = []
    for proof, elf_name, unit, archive, start, end, linked in UNITS:
        source = REF / archive / f"{unit}.c"
        elf = ELFFile(BUILD / f"zlib-{proof}-source-recovery" / f"{elf_name}.elf")
        for symbol in elf.symbols:
            if (symbol.info & 15 != 2 or not symbol.size or symbol.value not in targets
                    or targets[symbol.value] != symbol.name or not start <= symbol.value
                    or symbol.value + symbol.size > end):
                continue
            rows.append(dict(address=f"0x{symbol.value:08x}", symbol=symbol.name, size=str(symbol.size),
                             source=source.relative_to(ROOT).as_posix(), source_sha256=sha(source.read_bytes()),
                             proof="complete-linked-extent" if linked else "frozen-object-and-listing",
                             witness=f"tools/run-zlib-{proof}-source-recovery.py",
                             linked_sha256=sha(elf.symbol_bytes(symbol, symbol.size))))
    rows.sort(key=lambda r: r["address"])
    if len({r["address"] for r in rows}) != len(rows):
        raise SystemExit("ambiguous zlib target addresses")
    buf = io.StringIO(newline="")
    wr = csv.DictWriter(buf, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    if args.check:
        if OUT.read_text() != buf.getvalue():
            raise SystemExit("archived zlib proof ledger differs")
    else:
        OUT.write_text(buf.getvalue())
    print(f"archived zlib: {len(rows)} target entries with original source")


if __name__ == "__main__":
    main()
