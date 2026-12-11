#!/usr/bin/env python3
"""Audit all 156 entries of the 35c1686 historical-source frontier.

A verified model or binary window is not evidence of the lost original
implementation. Record those separately and retain unresolved entries.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
from source_provenance import ROOT, OUT, UPSTREAM_CLASSES, VARIANT_CLASSES, read

SCOPE=ROOT/"analysis/source_tree/frontier_156_scope.tsv"
REPORT=ROOT/"analysis/source_tree/frontier_156_review.tsv"
SOURCE_PROOFS=ROOT/"analysis/functions/archived_final_frontier_audit.tsv"
FIELDS=("address","name","area","previous_status","source_status","disposition","source_model_hashes",
        "candidate_sources","provenance_witnesses","binary_window_witnesses","next_required_evidence")
ACTIONS={
    "historical-match-recorded":"locate exact cited historical revision and regenerate matching object",
    "source-proof-adaptation-unclassified":"derive implementation from a pinned upstream unit and compare complete instructions",
    "object-match-source-unclassified":"identify and recompile the historical implementation; object match alone is insufficient",
    "reconstruction-reviewed":"retain reviewed reconstruction; find independently attributable original source or prove an upstream derivation",
    "mnemonic-assembly-reconstruction-verified":"retain exact mnemonic assembly; separately investigate C++ and original file provenance",
    "reconstructed-source-verified":"retain independently verified C/assembly; original source provenance is unknown",
    "review-needed":"identify origin; retain model and binary evidence; no original-source identity claim",
}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    scope=read(SCOPE)
    if len(scope)!=156 or len({r["address"] for r in scope})!=156:
        raise SystemExit("frontier scope drift")
    inv={r["address"]:r for r in read(OUT)}
    readiness={r["address"]:r for r in read(ROOT/"analysis/source_readiness.csv",",")}
    witnesses=json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    proof_rows={r["address"]:r for r in read(SOURCE_PROOFS)}
    if not proof_rows.keys() <= {r["address"] for r in scope}:raise SystemExit("unexpected proof outside frontier")
    rows=[]
    for old in scope:
        a=old["address"];address=int(a,16);r=inv[a];model=readiness[a]
        if r["binary_status"]!="MATCHING" or model["matching_status"]!="MATCHING" or not model["source_files"]:
            raise SystemExit("binary/model inventory drift: "+a)
        hashes=[]
        for name in model["source_files"].split(";"):
            path=ROOT/name
            if not path.resolve().is_relative_to((ROOT/"src").resolve()) or not path.is_file():
                raise SystemExit("model path missing: "+name)
            hashes.append(name+"="+hashlib.sha256(path.read_bytes()).hexdigest())
        window_names=[w["name"] for w in witnesses if w["address"]<=address<w["address"]+w["size"]]
        if not window_names:
            raise SystemExit("no recorded binary window: "+a)
        level=r["source_status"]
        if level in (*UPSTREAM_CLASSES,*VARIANT_CLASSES):
            disposition="historical-source-evidence-verified"
            action="retain proof; original SNES Station file identity not established"
            if a not in proof_rows:raise SystemExit("frontier promotion missing proof: "+a)
        else:
            disposition="original-source-provenance-unresolved"
            action=ACTIONS[level]
            if r["area"]=="mathfp" and level!="reconstructed-source-verified":
                action="archived Newlib candidate did not reproduce target; identify PS2 math library variant"
            if address in (0x104e48,0x104e50):
                action="exact contemporary SVGA/XFree86 body verified; locate original PS2 author unit"
            if r["area"]=="unzip":
                action="retrieve pinned Snes9x 1.42 source archive and reproduce prior matching ZIP object"
        rows.append(dict(address=a,name=r["name"],area=r["area"],previous_status=old["source_status"],
                         source_status=level,disposition=disposition,source_model_hashes=";".join(hashes),
                         candidate_sources=r["candidate_sources"],provenance_witnesses=r["strongest_witnesses"],
                         binary_window_witnesses=";".join(window_names),next_required_evidence=action))
    stream=io.StringIO(newline="");writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n");writer.writeheader();writer.writerows(rows)
    if args.check:
        if REPORT.read_text()!=stream.getvalue():raise SystemExit("frontier review drift")
    else:REPORT.write_text(stream.getvalue())
    totals=collections.Counter(r["disposition"] for r in rows)
    print(f"Frontier reviewed: {len(rows)}/156; historical evidence verified={totals['historical-source-evidence-verified']}; unresolved={totals['original-source-provenance-unresolved']}")

if __name__=="__main__":main()
