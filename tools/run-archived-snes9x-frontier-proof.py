#!/usr/bin/env python3
"""Audit remaining Snes9x functions against public target spans and V52 variants."""
from __future__ import annotations
import argparse
import csv
import importlib.util
import io
import json
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from compare_elf_functions import Symbol

ROOT = Path(__file__).resolve().parents[1]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/"tools"/path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

snes=load("archived_snes","run-archived-snes9x-proof.py")
gcc=load("archived_gcc","run-archived-gcc-runtime-proof.py")
OUT=ROOT/"analysis/functions/archived_snes9x_frontier_audit.tsv"
FIELDS=("address","symbol","size","source","source_sha256","implementation_sha256","header_profile",
        "compiler_profile","proof","raw_sha256","target_sha256","witness")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    p.add_argument("--jobs",type=int,default=4)
    args=p.parse_args()
    snes.prepare()
    import hunt1041_v52_closure as recipe
    layout=snes.BUILD/"ps2-variant"
    if layout.exists():shutil.rmtree(layout)
    shutil.copytree(snes.BUILD/"ps2-headers",layout)
    recipe.patch_sources(layout)
    tasks=[(unit,headers,profile) for headers in ("pristine","ps2-headers","ps2-variant")
           for profile in ("short-zlib","short-stdio","normal-zlib","normal-stdio")
           for unit in snes.UNITS if headers!="ps2-variant" or (layout/unit).read_bytes()!=(snes.CORE/unit).read_bytes()]
    original={r["address"] for r in csv.DictReader(snes.OUT.open(),delimiter="\t")}
    target_rows=list(csv.DictReader((ROOT/"analysis/progress_targets.csv").open()))
    sorted_targets=sorted((int(r["address"],16),r["name"]) for r in target_rows)
    gcc.BASE,gcc.END=0x10A000,0x18E000
    words=gcc.target_map()
    names=defaultdict(set)
    for file in sorted((ROOT/"analysis/matching").glob("*validated*.tsv")):
        for row in csv.DictReader(file.open(),delimiter="\t"):
            if row.get("address") and row.get("result")=="MATCH" and row.get("normalized_equal")=="True" and row.get("differing_bytes")=="0" and not row.get("unknown_relocations"):
                names[row["address"]].add(row.get("object_symbol"))
    witness=defaultdict(list)
    for path,row,raw,linked,syms in snes.load_rows():
        if row["address"] not in original:
            witness[raw].append((path,row,linked,syms))
    target_by_symbol=defaultdict(list)
    for i,(address,name) in enumerate(sorted_targets[:-1]):
        key=f"0x{address:08x}"
        if not gcc.BASE<=address<gcc.END or key in original:continue
        span=sorted_targets[i+1][0]-address
        if span%4 or span>50000:continue
        chunks=[words.get(a) for a in range(address,address+span,4)]
        if not all(b is not None for b in chunks):continue
        for sym in names[key]|{name}:
            target_by_symbol[sym].append((key,b"".join(chunks)))
    windows=json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    complete_units=[r for r in windows if not r["symbol"] and r["source_offset"]==0
                    and "/snes/" in r["object"] and r["new_bytes"]==r["size"]]
    target_addresses={r["address"] for r in target_rows}
    matches=defaultdict(list)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for task,path in pool.map(snes.compile_one,tasks):
            if path is None:continue
            unit,heads,profile=task
            elf=snes.ELFFile(path)
            source=snes.CORE/unit
            candidate=snes.BUILD/heads/unit
            text=next((sec for sec in elf.sections if sec.name==".text"),None)
            units=[]
            if text and text.size:
                body=elf.data[text.offset:text.offset+text.size]
                for w in complete_units:
                    if (Path(w["object"]).stem.lower()==Path(unit).stem.lower()
                            and text.size==w["size"] and snes.sha(body)==w["raw_sha256"]):
                        synthetic=Symbol("",0,text.size,text.index,2)
                        masks=elf.relocation_masks(synthetic,text.size)
                        if len(masks)==w["relocations"] and all(m.known for m in masks):
                            units.append(w)
            for sym in elf.symbols:
                if sym.info&15!=2 or not sym.size or not 0<sym.section_index<len(elf.sections):continue
                raw=elf.symbol_bytes(sym,sym.size)
                sha=snes.sha(raw)
                def append(address,proof,target_hash,witness_path):
                    matches[address].append(dict(address=address,symbol=sym.name,size=str(sym.size),
                        source=source.relative_to(ROOT).as_posix(),source_sha256=snes.sha(source.read_bytes()),
                        implementation_sha256=snes.sha(candidate.read_bytes()),header_profile=heads,
                        compiler_profile=profile,proof=proof,raw_sha256=sha,target_sha256=target_hash,witness=witness_path))
                if text and sym.section_index==text.index:
                    for w in units:
                        address=f"0x{w['address']+sym.value:08x}"
                        if address in target_addresses and address not in original and sym.value+sym.size<=text.size:
                            append(address,"frozen-object","","analysis/link_identity/code_windows.json#"+w["name"])
                for w,row,linked,syms in witness.get(sha,[]):
                    if str(sym.size)!=row["size"] or sym.name not in syms:continue
                    norm=snes.normalize(elf,sym,raw)
                    if norm is None or (row.get("normalized_sha256") and norm!=row["normalized_sha256"]):continue
                    if row["proof_level"]=="frozen-code-window" and len(elf.relocation_masks(sym,sym.size))!=int(row["relocations"]):continue
                    append(row["address"],"prior-linked-proof" if linked else "frozen-object",linked,w.relative_to(ROOT).as_posix())
                for address,data in target_by_symbol.get(sym.name,[]):
                    if not sym.size<=len(data)<=sym.size+64 or any(data[sym.size:]):continue
                    target=data[:sym.size]
                    masks=elf.relocation_masks(sym,sym.size)
                    if any(not m.known for m in masks):continue
                    ignored=bytearray(sym.size)
                    for m in masks:
                        for i,v in enumerate(m.mask_bytes):
                            if m.start+i<sym.size:ignored[m.start+i]|=v
                    if any((a^b)&(255^m) for a,b,m in zip(raw,target,ignored)):continue
                    append(address,"raw-target" if raw==target and not masks else "normalized-target",snes.sha(target),"public-listings+hash-pinned-residuals")
    # Frozen module configurations explicitly identify the original TU.
    # Use this provenance to distinguish duplicate static helpers.
    expected=defaultdict(set)
    for file in ("native_bulk_85336_config.json","native_core_206104_config.json"):
        for module in json.loads((ROOT/"analysis/functions"/file).read_text()):
            for function in module.get("functions",[]):
                expected[f"0x{function['address']:08x}"].add(module["original_source"])
    for row in json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]:
        name=Path(row["object"]).stem
        if "/snes/" not in row["object"]:continue
        for unit in snes.UNITS:
            if Path(unit).stem.lower()==name.lower():
                expected[f"0x{row['address']:08x}"].add(unit)
    rows=[]
    for address,candidates in sorted(matches.items()):
        # Prefer unchanged source and stronger direct evidence. Ambiguous
        # source locations are never resolved by arbitrary first match.
        if len(expected[address])==1:
            anchored=[r for r in candidates if Path(r["source"]).name in expected[address]]
            candidates=anchored or candidates
        plain=[r for r in candidates if r["source_sha256"]==r["implementation_sha256"]]
        candidates=plain or candidates
        strongest=min(("raw-target","normalized-target","prior-linked-proof","frozen-object").index(r["proof"]) for r in candidates)
        candidates=[r for r in candidates if ("raw-target","normalized-target","prior-linked-proof","frozen-object").index(r["proof"])==strongest]
        if len({(r["source"],r["symbol"]) for r in candidates})!=1:continue
        rows.append(candidates[0])
    stream=io.StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    if args.check:
        if OUT.read_text()!=stream.getvalue():raise SystemExit("frontier proof drift")
    else:OUT.write_text(stream.getvalue())
    print(f"Snes9x frontier: {len(rows)} additional entries, {len(matches)-len(rows)} ambiguous")
if __name__=="__main__":main()
