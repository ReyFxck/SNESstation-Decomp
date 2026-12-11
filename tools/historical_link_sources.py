"""Relocation-native replacements for exact historical implementations.

The archived assembly remains an independent public witness. This module
rebuilds the historical source, checks its isolated linked bytes against that
witness, and then uses the normal Stage-3P source-object relocation path.
Do not change the immutable selected-source evidence roster when replacing
its final link producer. The same output-section addresses and sizes survive.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
from dataclasses import dataclass
from pathlib import Path

from compare_elf_functions import ELFFile
import historical_c4_lineage
import historical_path_lineage
import historical_sdd1_lineage
import historical_sound_snapshot_lineage

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "analysis/link_identity/historical_link_sources.json"
WINDOWS = ROOT / "analysis/link_identity/code_windows.json"
LEDGER = ROOT / "analysis/functions/archived_final_frontier_audit.tsv"
BUILD = ROOT / "build/historical-link-sources"


@dataclass(frozen=True)
class Producer:
    tag: str
    stem: str
    source: str
    address: int
    size: int
    offset: int
    relocations: int
    layout: tuple
    rodata_providers: tuple
    group: str


HIST = "src/snes9x/historical_reference/"
PS2 = "src/ps2/reconstructed_reference/"
PRODUCERS = (
    Producer("historical-path-split", "msdos_splitpath_ps2", HIST+"msdos_splitpath_ps2.c",
             0x105ae8, 464, 0, 15, ((".text",464),(".data",0),(".bss",0)), (), "v80"),
    Producer("historical-sdd1", "sdd1-lineage", HIST+"sdd1_loader_ps2.c",
             0x105e48, 524, 0, 43, ((".text",524),(".data",0),(".bss",0)), (), "v80"),
    Producer("c4-conv-oam", "c4-lineage/frontend_c4conv", PS2+"frontend_c4conv.cpp",
             0x10c340, 952, 0, 9, ((".text",952),(".data",88),(".bss",0)), (), "direct"),
    Producer("c4-scale-rotate", "c4-lineage/frontend_c4scale", PS2+"frontend_c4scale.cpp",
             0x10c6f8, 1208, 0, 29, ((".text",1208),(".data",0),(".bss",0)), (), "direct"),
    Producer("c4-transform-lines", "c4-lineage/frontend_c4transform", PS2+"frontend_c4transform.cpp",
             0x10cfa4, 772, 0, 46, ((".text",772),(".data",88),(".bss",0)), (), "direct"),
    Producer("historical-snapshot-zsnes", "sound-snapshot-lineage/snapshot_zsnes", HIST+"snapshot_zsnes_ps2.cpp",
             0x1728d4, 4944, 0, 204, ((".text",5052),(".data",96),(".bss",0),(".rodata",32)),
             ((".rodata",0x1b8390),), "v81"),
    Producer("historical-mix-stereo", "sound-snapshot-lineage/soundux_mix", HIST+"soundux_mix_ps2.cpp",
             0x175300, 2484, 0, 47, ((".text",4728),(".data",164),(".bss",65536),(".rodata",80)),
             ((".rodata",0x1b83f0),(".bss",0x42ecc0)), "v81"),
    Producer("historical-mix-mono", "sound-snapshot-lineage/soundux_mix", HIST+"soundux_mix_ps2.cpp",
             0x175cb4, 2244, 2484, 35, ((".text",4728),(".data",164),(".bss",65536),(".rodata",80)),
             ((".rodata",0x1b83f0),(".bss",0x42ecc0)), "v81"),
)
DIRECT = {p.tag: p for p in PRODUCERS if p.group == "direct"}
GROUPS = {group: tuple(p for p in PRODUCERS if p.group == group) for group in ("v80","v81")}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def windows():
    return json.loads(WINDOWS.read_text())["result"]["selected_sources"]


def contract():
    """Public metadata only; source and target witness pins, no ELF payload."""
    selected = {w["address"]: w for w in windows()}
    with LEDGER.open() as f:
        historical = {int(r["address"], 16): r for r in csv.DictReader(f, delimiter="\t")}
    rows = []
    for p in PRODUCERS:
        w = selected[p.address]
        if w["size"] != p.size or w["new_bytes"] != p.size or w["source_offset"] != 0 or w["relocations"]:
            raise ValueError("historical direct source witness drift: " + p.tag)
        source_hash = digest((ROOT/p.source).read_bytes())
        lineage = historical[p.address]
        if (lineage["implementation_sha256"] != source_hash or lineage["proof"] != "linked-target"
                or lineage["raw_sha256"] != w["raw_sha256"] or int(lineage["size"]) != p.size
                or lineage["target_sha256"] != w["raw_sha256"]
                or digest((ROOT/lineage["source"]).read_bytes()) != lineage["source_sha256"]):
            raise ValueError("historical lineage/producer mismatch: " + p.tag)
        rows.append({"tag": p.tag, "source": p.source, "source_sha256": source_hash,
                     "archived_source": lineage["source"], "archived_source_sha256": lineage["source_sha256"],
                     "address": f"0x{p.address:08x}", "size": p.size, "relocations": p.relocations,
                     "source_offset": p.offset, "group": p.group, "raw_sha256": w["raw_sha256"],
                     "object_layout": dict(p.layout), "providers": dict(p.rodata_providers),
                     "witness": w["name"]})
    return {"format": "snesstation-historical-link-producers-v1", "producers": rows,
            "bytes": sum(p.size for p in PRODUCERS),
            "relocations": sum(p.relocations for p in PRODUCERS),
            "whole_image_reverified": False}


def validate():
    if json.loads(MANIFEST.read_text()) != contract():
        raise ValueError("historical link producer contract drift")


def prepare(cxx: Path, build: Path = BUILD):
    """Freshly compile the preserved inputs with the existing lineage gates."""
    validate()
    build.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location("archived_snes9x_link_inputs", ROOT/"tools/run-archived-snes9x-proof.py")
    snes = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(snes)
    snes.CXX = cxx
    # Keep the compatibility headers of this proof isolated from other builds.
    snes.BUILD = build / "snes-headers"
    snes.prepare()
    cc = cxx.with_name("ee-gcc")
    selected = windows()
    def no_ledger(*args):
        pass
    historical_path_lineage.verify(cc, build, selected, no_ledger)
    historical_sdd1_lineage.verify(cc, build, selected, no_ledger)
    historical_c4_lineage.verify(cxx, build, selected, no_ledger)
    historical_sound_snapshot_lineage.verify(snes, build, selected, no_ledger)
    return build


def expected_bytes(p: Producer, prepared: Path):
    f = ELFFile(prepared/(p.stem+".elf"))
    sec = next(s for s in f.sections if s.name == ".text")
    start = sec.offset + p.address - sec.address
    raw = f.data[start:start+p.size]
    w = next(w for w in windows() if w["address"] == p.address)
    if len(raw) != p.size or digest(raw) != w["raw_sha256"]:
        raise ValueError("historical producer linked hash drift: " + p.tag)
    return raw


def derive(gate, p: Producer, prepared: Path, build: Path, objcopy: Path,
           aliases: dict, reference: bytes | None = None):
    """Return real relocatable source object + its fixed output section.

    The private whole-image oracle is used only when the full build has one.
    For the public proof, populate just the selected range from the freshly
    provider-linked source whose hash was independently checked above.
    """
    raw = expected_bytes(p, prepared)
    start = p.address - gate.TARGET_BASE
    if reference is None:
        reference = bytes(start) + raw
    elif reference[start:start+p.size] != raw:
        raise ValueError("historical source/private reference mismatch: " + p.tag)
    obj = prepared/(p.stem+".o")
    layout = dict(p.layout)
    output, section = gate.link_historical_code(
        reference, build, objcopy, aliases, tag=p.tag,
        specification=(obj.resolve().as_posix(), p.address, p.size, p.rodata_providers),
        expected_relocations=p.relocations, expected_layout={k:v for k,v in layout.items() if k!=".text"},
        named_data_symbols=frozenset(), source_offset=p.offset,
        source_tail=layout[".text"]-p.offset-p.size,
    )
    return output, section


def replace_group(gate, key, output, prefix, spans, prepared, build, objcopy, linker, aliases, reference=None):
    """Replace exact assembly sections, keeping the single grouped ELF input.

    All other group members remain unchanged. The old sections are removed,
    not appended beside the new code. A relocatable link keeps the section
    layout and actual compiler-generated relocations for the final linker.
    """
    batch = GROUPS.get(key, ())
    if not batch:
        return output
    roster = {(address,size) for _,address,size in spans}
    if not all((p.address,p.size) in roster for p in batch):
        raise ValueError("historical group replacement missing audited range")
    old = ELFFile(output)
    old_sections = {s.name:s for s in old.sections}
    members = []
    names = []
    # Binutils 2.14 partial links can crash on mixed MIPS debug records.
    # These sections are discarded by the final link anyway.
    strip_debug = [item for name in (".mdebug", ".mdebug.eabi64", ".comment", ".pdr")
                   for item in ("--remove-section", name)]
    for p in batch:
        name = prefix+f".{p.address:08x}"
        sec = old_sections[name]
        if old.data[sec.offset:sec.offset+sec.size] != expected_bytes(p, prepared):
            raise ValueError("historical source/old group bytes mismatch: "+p.tag)
        obj, section = derive(gate,p,prepared,build,objcopy,aliases,reference)
        renamed = build/(p.tag+"-group-section.o")
        gate.run([objcopy,*strip_debug,"--rename-section",section[0]+f".{p.address:08x}="+name,obj,renamed])
        members.append(renamed)
        names.append(name)
    remaining = build/(key+"-without-historical.o")
    gate.run([objcopy,*strip_debug,*(item for name in names for item in ("--remove-section",name)),output,remaining])
    combined = build/(key+"-historical-linked.o")
    gate.run([linker,"-EL","-r",remaining,*members,"-o",combined])
    # Check the section roster and extent now; final linking resolves aliases.
    final = ELFFile(combined)
    actual = {s.name:s for s in final.sections if s.name.startswith(prefix+".")}
    wanted = {prefix+f".{addr:08x}": size for _,addr,size in spans}
    if {name:s.size for name,s in actual.items()} != wanted:
        raise ValueError("historical replacement altered group extent")
    for p, name in zip(batch, names):
        if not any(s.name == ".rel"+name and s.size == 8*p.relocations for s in final.sections):
            raise ValueError("historical group relocation count drift: "+p.tag)
    for name,s in actual.items():
        if name not in names:
            old_sec=old_sections[name]
            if final.data[s.offset:s.offset+s.size] != old.data[old_sec.offset:old_sec.offset+old_sec.size]:
                raise ValueError("historical replacement changed an unrelated section")
    return combined


def link_sections(gate, linker, objects, sections, aliases, build, stem):
    """Use the same fixed-section placements and provider bindings as Stage-3P."""
    script = build/(stem+".ld")
    rules = [f"{name} = 0x{address:x};" for name,address in sorted(aliases.items())]
    rules += ["SECTIONS {"]
    for prefix,address,size,_ in sorted(sections,key=lambda x:x[1]):
        section = prefix+f".{address:08x}"
        rules.append(f" {section} 0x{address:x} : {{ KEEP(*({section})) }}")
    rules += [" /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.data*) *(.bss*) *(.eh_frame*) *(.gcc_except_table*) }","}"]
    script.write_text("\n".join(rules)+"\n")
    out=build/(stem+".elf")
    gate.run([linker,"-EL","-T",script,*objects,"-o",out])
    e=ELFFile(out)
    by_name={s.name:s for s in e.sections}
    result = {}
    for prefix,address,size,_ in sections:
        section = by_name[prefix+f".{address:08x}"]
        if section.address != address or section.size != size or address in result:
            raise ValueError("historical linked section placement drift")
        result[address] = e.data[section.offset:section.offset+size]
    return result


def public_proof(cxx, build=BUILD):
    """Build the same replacement path without private reference inputs."""
    import code_windows as gate
    prepared=prepare(cxx,build/"producers")
    objcopy=cxx.with_name("ee-objcopy")
    linker=cxx.with_name("ee-ld")
    selected=windows()
    aliases={}
    all_objects, all_sections, all_expected = [], [], {}
    for p in DIRECT.values():
        obj,sec=derive(gate,p,prepared,build,objcopy,aliases)
        raw=link_sections(gate,linker,[obj],[sec],aliases,build,p.tag)[p.address]
        if raw!=expected_bytes(p,prepared):
            raise ValueError("historical direct slot final link drift: "+p.tag)
        all_objects.append(obj)
        all_sections.append(sec)
        all_expected[p.address] = raw
    for key,source,object_name,prefix in gate.DIRECT_ASSEMBLY_GROUPS:
        if key not in GROUPS:
            continue
        spans=gate.selected_symbol_spans(selected,object_name)
        retired={(r[2],r[4]) for r in gate.DIRECT_RECOVERED_SOURCE_SLICES}
        spans=[s for s in spans if (s[1],s[2]) not in retired]
        old=gate.build_assembly_group(cxx, objcopy, build, key, ROOT/source, prefix, spans)
        sections=[(prefix,address,size,None) for _,address,size in spans]
        old_raw=link_sections(gate,linker,[old],sections,{},build,key+"-old")
        for address, raw in old_raw.items():
            witness = next(row for row in selected if row["address"] == address)
            if digest(raw) != witness["raw_sha256"]:
                raise ValueError("old assembly group witness hash drift")
        new=replace_group(gate,key,old,prefix,spans,prepared,build,objcopy,linker,aliases)
        new_raw=link_sections(gate,linker,[new],sections,aliases,build,key+"-new")
        if new_raw!=old_raw:
            raise ValueError("historical grouped final link bytes differ: "+key)
        all_objects.append(new)
        all_sections.extend(sections)
        all_expected.update(old_raw)
    if link_sections(gate,linker,all_objects,all_sections,aliases,build,"all-producers") != all_expected:
        raise ValueError("merged historical link bytes drift")
    print(f"Historical final-link providers: {len(PRODUCERS)} / {contract()['bytes']} bytes / {contract()['relocations']} relocations; public old/new link identical")


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",type=Path,default=ROOT/"build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++")
    args=p.parse_args()
    public_proof(args.compiler.resolve())
