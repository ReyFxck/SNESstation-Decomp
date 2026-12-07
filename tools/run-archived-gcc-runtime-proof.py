#!/usr/bin/env python3
"""Verify GCC 3.2.2 runtime implementation provenance using public target spans.

C++ units are built directly from the archived source; libgcc members come
from the pinned historical stage-1 bootstrap (not independently compiled
here). Matches with relocations are explicitly normalized, not raw-linked.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from compare_elf_functions import ELFFile
from source_provenance import verify_archives

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
SRC = REF / "gcc-3.2.2-runtime"
BUILD = ROOT / "build/archived-gcc-runtime-proof"
OUT = ROOT / "analysis/functions/archived_gcc_runtime_source_audit.tsv"
CC = ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"
CXX = ROOT / "build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++"
BASE, END = 0x1A1B20, 0x1AB3C0
FIELDS = ("address", "name", "symbol", "size", "source", "source_sha256", "member", "profile",
          "proof", "raw_sha256", "target_sha256", "relocations", "witness")
INSN = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", re.I)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(*args):
    return subprocess.check_output([str(a) for a in args], stderr=subprocess.STDOUT)


def target_map():
    words = {}
    def add(addr, raw):
        if BASE <= addr < END:
            if words.setdefault(addr, raw) != raw:
                raise ValueError(f"conflicting target evidence {addr:#x}")
    for path in sorted((ROOT / "analysis/functions").glob("*.asm")):
        for line in path.read_text(errors="replace").splitlines():
            m = INSN.match(line)
            if m:
                add(int(m[1], 16), bytes.fromhex(m[2]))
    frozen = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    residual = (ROOT / "matching/candidates/stage3p_code_residual_exact.S").read_text()
    for row in frozen:
        if not BASE <= row["address"] < END or not row["object"].endswith("stage3p_code_residual_exact.S"):
            continue
        name = row["symbol"]
        m = re.search(rf"^{name}:\n(.*?)^\s*\.size {name},", residual, re.M | re.S)
        raw = b"".join(int(x, 16).to_bytes(4, "little") for x in re.findall(r"^\s*\.word (0x[0-9a-f]{8})", m[1], re.M))
        if len(raw) != row["size"] or sha(raw) != row["raw_sha256"]:
            raise ValueError("residual hash mismatch: " + name)
        for offset in range(0, len(raw), 4):
            add(row["address"] + offset, raw[offset:offset+4])
    return words


def prepare_headers():
    stage = BUILD / "include"
    bits = stage / "bits"
    bits.mkdir(parents=True, exist_ok=True)
    libstd = SRC / "libstdc++-v3"
    sup = libstd / "libsupc++"
    def link(p, dest):
        dest.unlink(missing_ok=True)
        dest.symlink_to(p)
    for p in sorted((libstd / "include/c_std").glob("std_*.h")):
        link(p, stage / p.name.removeprefix("std_").removesuffix(".h"))
    for name in ("new", "exception", "typeinfo", "cxxabi.h", "exception_defines.h", "unwind-cxx.h"):
        link(sup / name, stage / name)
    for p in sorted((libstd / "include/bits").iterdir()):
        if p.is_file():
            link(p, bits / p.name)
    link(libstd / "config/os/generic/bits/os_defines.h", bits / "os_defines.h")
    link(SRC / "gcc/gthr-single.h", bits / "gthr.h")
    for n in ("unwind.h", "unwind-pe.h"):
        link(SRC / "gcc" / n, stage / n)
    (bits / "c++config.h").write_text("""#ifndef _CPP_CPPCONFIG
#define _CPP_CPPCONFIG 1
#include <bits/os_defines.h>
#define __GLIBCPP__ 20030205
#define _GLIBCPP_NO_TEMPLATE_EXPORT 1
#define _GLIBCPP_FULLY_COMPLIANT_HEADERS 1
#define _GLIBCPP_RESOLVE_LIB_DEFECTS 1
#define _GLIBCPP_AT_AT "@@"
#define __GXX_MERGED_TYPEINFO_NAMES 0
#endif
""")
    return stage


def objects():
    stage = prepare_headers()
    sup = SRC / "libstdc++-v3/libsupc++"
    newlib = REF / "newlib-1.10.0-bac0006c-headers"
    flags = ("-nostdinc++", f"-I{stage}", f"-I{sup}", f"-I{newlib}", "-G0", "-O2", "-EL",
             "-pipe", "-fomit-frame-pointer", "-fstrict-aliasing", "-fno-common", "-fshort-double",
             "-mhard-float", "-mno-abicalls", "-march=r5900", "-mtune=r5900")
    for source in sorted(sup.glob("*.cc")):
        obj = BUILD / (source.stem + ".o")
        try:
            run(CXX, *flags, "-c", source, "-o", obj)
        except subprocess.CalledProcessError as exc:
            print("C++ probe rejected", source.name, exc.output.decode(errors="replace")[-500:])
            continue
        yield source, obj, "archived-libsupcxx-o2-long32"
    libgcc = Path(run(CC, "-print-libgcc-file-name").decode().strip())
    ar = CC.with_name("ee-ar")
    for member in run(ar, "t", libgcc).decode().splitlines():
        if member.startswith("unwind-"):
            source = SRC / "gcc" / (member[:-2] + ".c")
        elif member.endswith(("_df.o", "_sf.o")):
            source = SRC / "gcc/config/fp-bit.c"
        else:
            source = SRC / "gcc/libgcc2.c"
        if not source.is_file():
            continue
        bootstrap_source = CC.parents[2] / "source/gcc-3.2.2" / source.relative_to(SRC)
        if source.read_bytes() != bootstrap_source.read_bytes():
            raise SystemExit("bootstrap implementation differs: " + str(source))
        obj = BUILD / ("gcc-" + member)
        obj.write_bytes(run(ar, "p", libgcc, member))
        yield source, obj, "pinned-stage1-libgcc-member"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    verify_archives()
    for cc in (CC, CXX):
        if run(cc, "-dumpmachine").strip() != b"ee" or run(cc, "-dumpversion").strip() != b"3.2.2":
            raise SystemExit("wrong compiler")
    BUILD.mkdir(parents=True, exist_ok=True)
    target_rows = list(csv.DictReader((ROOT / "analysis/progress_targets.csv").open()))
    targets = [(int(r["address"],16),r["name"]) for r in target_rows]
    areas = {int(r["address"],16):r["area"] for r in target_rows}
    targets.sort()
    words = target_map()
    old_names = defaultdict(set)
    for p in sorted((ROOT / "analysis/matching").glob("*validated*.tsv")):
        for r in csv.DictReader(p.open(), delimiter="\t"):
            if r.get("address") and r.get("result") == "MATCH" and r.get("normalized_equal") == "True" and r.get("differing_bytes") == "0" and not r.get("unknown_relocations"):
                old_names[int(r["address"],16)].add(r.get("object_symbol",""))
    # The inventory uses descriptive aliases for Itanium C++ names.
    aliases = {"fde_get_cie_encoding": "get_cie_encoding",
               "__udivmoddi4_div_clone": "__udivmoddi4", "__udivmoddi4_udiv_clone": "__udivmoddi4", "__udivmoddi4_umod_clone": "__udivmoddi4",
               "operator_delete": "_ZdlPv", "operator_delete_array": "_ZdaPv",
               "std_set_new_handler": "_ZSt15set_new_handlerPFvvE"}
    for label, encoded in (("exception","9exception"),("bad_exception","13bad_exception"),("bad_alloc","9bad_alloc")):
        for variant in ("D0","D1","D2"):
            aliases[f"std_{label}_destructor_{variant}"]=f"_ZNSt{encoded}{variant}Ev"
    for addr,name in targets:
        if name in aliases: old_names[addr].add(aliases[name])
    frozen = {r["address"]:r for r in json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"] if r["symbol"]}
    matches = defaultdict(list)
    for source, path, profile in objects():
        elf = ELFFile(path)
        for sym in elf.symbols:
            if (sym.info & 15 != 2 or not sym.size or sym.size % 4
                    or not 0 < sym.section_index < len(elf.sections)):
                continue
            raw = elf.symbol_bytes(sym,sym.size)
            masks = elf.relocation_masks(sym,sym.size)
            if any(not m.known for m in masks):
                continue
            ignore = bytearray(sym.size)
            for m in masks:
                for k,b in enumerate(m.mask_bytes):
                    if m.start+k < sym.size:
                        ignore[m.start+k] |= b
            for i,(addr,name) in enumerate(targets[:-1]):
                if not BASE <= addr < END or areas[addr] not in {"cpp", "cpp-eh", "cpp-rtti", "cpp-runtime", "gcc-runtime", "libgcc", "unwind", "unwind-fde", "dispatch-leaf"}: continue
                if 0x1A8420 <= addr < 0x1A90F8: continue
                span = targets[i+1][0]-addr
                if not sym.size <= span <= sym.size+64:
                    continue
                # Identity must be a named function, prior accepted symbol,
                # or a unique candidate across all original units.
                required_members = {"__udivmoddi4_div_clone": "gcc-_divdi3.o",
                                    "__udivmoddi4_udiv_clone": "gcc-_udivdi3.o",
                                    "__udivmoddi4_umod_clone": "gcc-_umoddi3.o",
                                    "fde_get_cie_encoding": "gcc-unwind-dw2-fde.o"}
                if name in required_members and path.name != required_members[name]:
                    continue
                named = sym.name == name or sym.name in old_names[addr]
                block = [words.get(a) for a in range(addr,addr+span,4)]
                mode = None
                target = b""
                if all(w is not None for w in block):
                    data = b"".join(block)
                    target = data[:sym.size]
                    if all(x==0 for x in data[sym.size:]) and all(not ((a^b)&(255^m)) for a,b,m in zip(raw,target,ignore)):
                        mode = "raw-target" if not masks and raw==target else "normalized-target"
                f = frozen.get(addr)
                if not mode and f and f["symbol"]==sym.name and f["source_offset"]==0 and f["size"]==sym.size and f["raw_sha256"]==sha(raw) and f["relocations"]==len(masks):
                    mode, named = "frozen-object", True
                    target = b""
                if not mode: continue
                matches[addr].append((named, sym.value, elf.sections[sym.section_index].name, dict(address=f"0x{addr:08x}",name=name,symbol=sym.name,size=str(sym.size),
                    source=source.relative_to(ROOT).as_posix(),source_sha256=sha(source.read_bytes()),member=path.name,
                    profile=profile,proof=mode,raw_sha256=sha(raw),target_sha256=sha(target) if target else "",
                    relocations=str(len(masks)),witness="public-listings+hash-pinned-residuals" if mode!="frozen-object" else "analysis/link_identity/code_windows.json")))
    def unique(candidates):
        return len({(r["source"],r["symbol"],r["member"]) for _,_,_,r in candidates})==1
    resolved = {}
    for addr, candidates in matches.items():
        named = [c for c in candidates if c[0]]
        candidates = named or candidates
        if unique(candidates):
            resolved[addr] = candidates[0]
    # Resolve duplicates only when at least two independently accepted entries
    # establish the same translation-unit section base. Match the exact symbol
    # offset, not merely a coincidental short instruction fingerprint.
    anchors = defaultdict(set)
    for addr, (_, offset, section, row) in resolved.items():
        anchors[(row["member"],section,addr-offset)].add(addr)
    for addr,candidates in matches.items():
        if addr in resolved: continue
        candidates = [c for c in candidates
                      if len(anchors[(c[3]["member"],c[2],addr-c[1])])>=2]
        if candidates and unique(candidates):
            resolved[addr]=candidates[0]
    rows=[v[3] for _,v in sorted(resolved.items())]
    buf=io.StringIO(newline="")
    wr=csv.DictWriter(buf,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    wr.writeheader();wr.writerows(rows)
    if args.check:
        if OUT.read_text()!=buf.getvalue():raise SystemExit("GCC runtime audit drift")
    else:OUT.write_text(buf.getvalue())
    print(f"GCC runtime: {len(rows)} verified entries; {len(matches)-len(rows)} ambiguous")

if __name__=="__main__":main()
