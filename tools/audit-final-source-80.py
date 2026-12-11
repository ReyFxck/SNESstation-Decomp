#!/usr/bin/env python3
"""Audit the whole final 80-entry queue without conflating matches and provenance.

Index the exact source-name tokens in the pinned historical source corpus.
A hit is a lead, not a function-body or target-identity claim. A miss applies
only to the local corpus and query spellings, not to every historical source.
Independent rebuilt object/linked/listing evidence remains the authority.
"""
import argparse
import collections
import csv
import io
import re
import subprocess

import source_provenance as gate
from reconstructed_frontier import OUT as LOCAL

SCOPE = gate.ROOT / "analysis/source_tree/final_source_80_scope.tsv"
REPORT = gate.ROOT / "analysis/source_tree/final_source_80_audit.tsv"
DOC = gate.ROOT / "docs/status/FINAL_SOURCE_80_AUDIT.generated.md"
FIELDS = ("address", "audit_symbol", "verified_source", "source_sha256",
          "proof", "size", "relocations", "raw_sha256", "witness",
          "searched_names", "archive_name_hits", "disposition", "source_status")

# Only aliases supported by the existing local source, public ABI or
# known audit boundaries. Do not identify anonymous callbacks speculatively.
ALIASES = {
    0x105718: ("S9xGetSnapshotDirectory",),
    0x105898: ("S9xSyncSpeed",),
    0x105ae8: ("_splitpath",),
    0x104bbc: ("S9xReadJoypad",),
    0x105e48: ("S9xLoadSDD1Data",),
    0x1a06a0: ("sqrtf",), 0x1a06b0: ("fabsf",), 0x1a06c0: ("numtestf",),
    0x104e7c: ("SifExecModuleBuffer", "SifLoadModuleBuffer"),
}
# These names have related historical implementations but no exact
# original-body evidence for the entire audited partition.
RELATED = {
    0x10d7dc: "mixed-historical-C4-body-and-local-is_hex",
    0x176594: "nonmatching-historical-mixer-adaptation; exact-mnemonic-retained",
    0x18339c: "historical-logging-interface; target-no-op-not-upstream-body",
    0x1a06a0: "Newlib-software-vs-target-hardware",
    0x1a06b0: "Newlib-software-vs-target-hardware",
    0x1a06c0: "Newlib-source-does-not-reproduce-target-schedule",
    0x101880: "platform-callback-no-op-not-Win32-body",
    0x101888: "platform-callback-no-op-not-Win32-body",
    0x104e48: "historical-peer-port-body-verified; PS2-origin-unresolved",
    0x104e50: "historical-peer-port-body-verified; PS2-origin-unresolved",
    0x1059cc: "PS2-device-path-helper-not-upstream-declaration",
    0x105ae8: "PS2-device-path-helper-not-upstream-declaration",
    0x104e7c: "PS2-module-loader-wrapper-not-verified-SDK-implementation",
}

def archive_index():
    paths = set()
    for manifest in sorted(gate.REF.glob("*/SOURCE.sha256")):
        for line in manifest.read_text().splitlines():
            _, name = line.split(maxsplit=1)
            path = manifest.parent / name
            if path.suffix.lower() in (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".s", ".inc"):
                paths.add(path)
    # Include only hash-pinned files; comments are removed so copyright
    # headers and documentation do not create symbol-name leads.
    return [(p, re.sub(r"/\*.*?\*/|//[^\n]*", "", p.read_bytes().decode("latin-1"), flags=re.S))
            for p in sorted(paths)]

def names(row, address):
    result = []
    for symbol in row["symbol"].split("+"):
        if symbol.startswith("_Z"):
            symbol = subprocess.check_output(["c++filt", symbol], text=True).strip().split("(")[0]
        result.append(symbol)
    result.extend(ALIASES.get(address, ()))
    return tuple(dict.fromkeys(result))

def generate():
    gate.verify_archives()
    scope = gate.read(SCOPE)
    if len(scope) != 80 or len({r["address"] for r in scope}) != 80:
        raise ValueError("final 80-entry scope drift")
    inv = {r["address"]: r for r in gate.read(gate.OUT)}
    local = {r["address"]: r for r in gate.read(LOCAL)}
    remaining = {r["address"] for r in gate.read(gate.QUEUE)}
    corpus = archive_index()
    rows = []
    for item in scope:
        key = item["address"]
        address = int(key, 16)
        r = local[key]
        status = inv[key]["source_status"]
        if gate.digest(gate.ROOT / r["source"]) != r["source_sha256"]:
            raise ValueError("local verified source drift: " + key)
        symbols = names(r, address)
        pattern = re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(map(re.escape, symbols)) + r")(?![A-Za-z0-9_])\s*\(")
        hits = [gate.rel(p) for p, text in corpus if pattern.search(text)]
        if status in (*gate.UPSTREAM_CLASSES, *gate.VARIANT_CLASSES):
            disposition = "historical-variant-verified"
        elif address == 0x10038c:
            disposition = "frontend-display-scheduling-mismatch; exact-mnemonic-retained"
        else:
            disposition = RELATED.get(address, "local-port-source-only; archive-name-hit-unproved" if hits
                                      else "local-port-source-only; no-name-hit-in-pinned-corpus")
        if (key in remaining) == (disposition == "historical-variant-verified"):
            raise ValueError("inconsistent historical review status: " + key)
        rows.append(dict(address=key, audit_symbol=r["symbol"], verified_source=r["source"],
                         source_sha256=r["source_sha256"], proof=r["proof"], size=r["size"],
                         relocations=r["relocations"], raw_sha256=r["raw_sha256"], witness=r["witness"],
                         searched_names=";".join(symbols), archive_name_hits=";".join(hits),
                         disposition=disposition, source_status=status))
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader(); writer.writerows(rows)
    proven = sum(r["disposition"] == "historical-variant-verified" for r in rows)
    total = sum(int(r["size"]) for r in rows)
    proof_counts = collections.Counter(r["proof"] for r in rows)
    lines = ["# Final 80-entry historical-source review", "",
             "> Generated by `tools/audit-final-source-80.py`.", "",
             f"All {len(rows)} entries from the frozen 80-entry queue have verified source/assembly evidence covering {total:,} audited bytes.",
             f"Historical variants newly proved: **{proven}**. Original provenance unresolved: **{80-proven}**.", "",
             f"Indexed {len(corpus)} hash-pinned historical C/C++/assembly/header inputs. Symbol-name hits include declarations and calls; they are leads, not body matches. No hit does not establish that an original file never existed.", "",
             "The independent compiler/linker gate validates every local witness. The archived S-DD1 loader independently regenerates the original Win32 algorithm, with explicitly documented PS2 fileIO and path selection changes. The MS-DOS path helpers independently reproduce the 284-byte frozen object and 464-byte linked target after documented PS2 adaptations. The archived 2004 PGEN module loader independently reproduces the 156-byte linked target after the documented return-value and declaration adaptation, without changing the canonical object. The two exact mnemonic sources and the nonmatching C++ candidates remain preserved. The Snes9x 1.41-1 and 1.42 SVGA/XFree86 disabled-input callback bodies independently reproduce two eight-byte target functions; the SVGA bodies now appear in the canonical PS2 source with C linkage. This is peer-port evidence, not proof of PS2 author-file origin.", "",
             "## Existing binary proof categories", "",
             "| Proof | Entries |", "|---|---:|"]
    lines.extend(f"| `{proof}` | {count} |" for proof, count in sorted(proof_counts.items()))
    lines.extend(["", "## All reviewed entries", "",
                  "| Address | Audited symbol | Bytes | Historical review |",
                  "|---|---|---:|---|"])
    lines.extend(f"| `{r['address']}` | `{r['audit_symbol']}` | {r['size']} | {r['disposition']} |" for r in rows)
    lines.extend(["", "The [machine-readable audit](../../analysis/source_tree/final_source_80_audit.tsv) records the verified source, full source and code hashes, relocation counts, frozen witnesses and candidate names/paths for every entry.",
                  "Historical provenance is not credited without independently reproduced target evidence. The original author files of the PS2 frontend have not been located.", ""])
    return {REPORT: out.getvalue(), DOC: "\n".join(lines)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, content in generate().items():
        if args.check:
            if path.read_text() != content:
                raise SystemExit("final 80-entry audit drift: " + str(path))
        else:
            path.write_text(content)
    print("Final source queue reviewed: 80/80")

if __name__ == "__main__":
    main()
