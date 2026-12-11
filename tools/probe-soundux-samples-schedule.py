#!/usr/bin/env python3
"""Optional store-expression and scheduling probe for the four-byte mixer mismatch.

This is a research probe, not a historical-lineage promotion. It builds
every permutation of the four existing mono stores, separating or chaining
adjacent assignments in all eight ways. It never changes the checked-in
candidate or patches compiled instructions. The extended suites test volatile
accesses, local pointer forms and zero-instruction scheduling barriers.
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import re
import subprocess

from build_source_tree import set_instruction_section_alignment
from compare_elf_functions import ELFFile
from soundux_samples_candidate import ROOT, SOURCE, WITNESS, BASE, SIZE, SYMBOL

ORIGINAL = "right_samples[J*2+0]=I;left_samples[J*2+1]=I;right_samples[J*2+1]=I;left_samples[J*2+0]=I;"


def expressions():
    targets = [store.split("=")[0] for store in ORIGINAL.rstrip(";").split(";")]
    for order in itertools.permutations(targets):
        for cuts in range(8):
            yield order[0] + "".join(("=I;" if cuts & (1 << i) else "=") + order[i+1]
                                     for i in range(3)) + "=I;"



def extended_expressions(suite):
    targets = [store.split("=")[0] for store in ORIGINAL.rstrip(";").split(";")]
    if suite == "volatile":
        for order in itertools.permutations(targets):
            for mask in range(1, 16):
                yield "".join((x if not mask & (1 << i) else
                               "((volatile short*)" + x.split("[")[0] + ")[" + x.split("[")[1]) + "=I;"
                              for i, x in enumerate(order))
        for order in itertools.permutations(range(4)):
            for qualifier in ("", "volatile "):
                for declaration in ("*r=right_samples+J*2,*l=left_samples+J*2;",
                                    "*l=left_samples+J*2,*r=right_samples+J*2;"):
                    for body in (("r[0]", "l[1]", "r[1]", "l[0]"), ("*r", "*(l+1)", "*(r+1)", "*l")):
                        yield "{" + qualifier + "short " + declaration + "".join(body[i]+"=I;" for i in order) + "}"
    elif suite in ("barrier", "combined"):
        for order in itertools.permutations(targets):
            if suite == "combined" and (order[0] != targets[2] or order[-1] != targets[0]):
                continue
            for mask in range(1, 8):
                for barrier in ('__asm__ __volatile__("" ::: "memory");',
                                '__asm__ __volatile__("" : : "r"(I));',
                                '__asm__ __volatile__("" : "+r"(I));'):
                    for volatile_mask in (range(1,16) if suite == "combined" else (0,)):
                        stores = [x if not volatile_mask & (1 << i) else
                                  "((volatile short*)" + x.split("[")[0] + ")[" + x.split("[")[1]
                                  for i,x in enumerate(order)]
                        yield "".join(x+"=I;"+(barrier if mask & (1 << i) else "") for i,x in enumerate(stores))
    else:
        raise ValueError("unknown mixer probe suite")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path,
                        default=ROOT/"build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++")
    parser.add_argument("--suite", choices=("basic", "volatile", "barrier", "combined"), default="basic")
    args = parser.parse_args()
    build = ROOT/("build/soundux-schedule-probe" + ("" if args.suite == "basic" else "-"+args.suite))
    build.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("archived_snes9x_soundux_probe", ROOT/"tools/run-archived-snes9x-proof.py")
    snes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(snes)
    snes.CXX = args.compiler.resolve()
    snes.BUILD = build/"headers"
    snes.prepare()
    layout = snes.BUILD/"ps2-headers"
    includes = (snes.BUILD/"compat", snes.REF/"newlib-1.10.0-bac0006c-headers",
                layout, layout/"unzip", snes.REF/"snes9x-1.41-1-zlib")
    flags = [f for f in snes.FLAGS if f not in ("-O2", "-Os", "-fshort-double")]+["-Os"]
    source = (ROOT/SOURCE).read_text()
    if source.count(ORIGINAL) != 2:
        raise ValueError("mixer mono echo store context drift")
    listing = (ROOT/WITNESS).read_text().split("v81_00176594:",1)[1].split(".size v81_00176594,",1)[0]
    target = b"".join(int(x,16).to_bytes(4,"little") for x in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",listing))
    windows = json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    witness = next(w for w in windows if w["address"] == BASE)
    if len(target) != SIZE or hashlib.sha256(target).hexdigest() != witness["raw_sha256"]:
        raise ValueError("mixer target witness drift")
    rows = []
    variants = expressions() if args.suite == "basic" else extended_expressions(args.suite)
    for i, expression in enumerate(variants):
        candidate = build/f"variant-{i:03d}.cpp"
        candidate.write_text(source.replace(ORIGINAL,expression))
        obj = candidate.with_suffix(".o")
        linked = candidate.with_suffix(".elf")
        subprocess.run([str(snes.CXX),*flags,"-DZLIB",*("-I"+str(p) for p in includes),"-c",str(candidate),"-o",str(obj)],
                       check=True,stdout=subprocess.DEVNULL)
        set_instruction_section_alignment(obj,".text",4)
        subprocess.run([str(snes.CXX.with_name("ee-ld")),"-EL","-T",str(ROOT/"tools/reconstructed_soundux_samples_candidate.ld"),
                        str(obj),"-o",str(linked)],check=True,stdout=subprocess.DEVNULL)
        elf = ELFFile(linked)
        sym = elf.find_symbol(SYMBOL)
        raw = elf.symbol_bytes(sym,sym.size)
        if sym.value != BASE:
            raise ValueError("mixer variant placement drift")
        differences = sum(a != b for a,b in zip(raw,target)) if len(raw)==SIZE else None
        rows.append({"variant":i,"expression":expression,"size":len(raw),"differing_bytes":differences,
                     "source_sha256":hashlib.sha256(candidate.read_bytes()).hexdigest(),
                     "linked_sha256":hashlib.sha256(raw).hexdigest()})
    best = min(row["differing_bytes"] for row in rows if row["differing_bytes"] is not None)
    exact = [row["variant"] for row in rows if row["differing_bytes"] == 0]
    result = {"suite":args.suite,"variants":len(rows),"best_differing_bytes":best,"exact_variants":exact,"results":rows}
    (build/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    print(f"Mixer schedule sweep: {len(rows)} variants; best={best} differing bytes; exact={len(exact)}")


if __name__ == "__main__":
    main()
