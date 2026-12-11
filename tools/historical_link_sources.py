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
import shutil
from dataclasses import dataclass
from pathlib import Path

from compare_elf_functions import ELFFile
from objdump_listing_to_binary import rebuild_listing_range
import historical_c4_lineage
import historical_path_lineage
import historical_sdd1_lineage
import historical_sound_snapshot_lineage
import historical_memory_init
import historical_dsp1
import archived_ips
import archived_spc7110
import frontend_link_sources
import historical_sound_reset_link
from preserved_snes9x import CORE, preserved_source

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "analysis/link_identity/historical_link_sources.json"
WINDOWS = ROOT / "analysis/link_identity/code_windows.json"
LEDGER = ROOT / "analysis/functions/archived_final_frontier_audit.tsv"
LOCAL_LEDGER = ROOT / "analysis/functions/reconstructed_frontier_audit.tsv"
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
    witness_address: int | None = None
    partition_sha256: str | None = None
    unpaired_highs: tuple = ()
    archive_unit: str | None = None
    mixed: bool = False
    named_data_symbols: tuple = ()
    named_data_targets: tuple = ()
    normalized: bool = False
    raw_listing: str | None = None
    relocation_addends: tuple = ()
    local_kind: str | None = None
    group_target: bool = False
    prior_sound: bool = False

    @property
    def slot(self):
        return self.address if self.witness_address is None else self.witness_address

    @property
    def live_relocations(self):
        return self.relocations - len(self.unpaired_highs)


HIST = "src/snes9x/historical_reference/"
PS2 = "src/ps2/reconstructed_reference/"
PRODUCERS = (
    Producer("historical-makepath", "msdos_makepath_ps2", HIST+"msdos_makepath_ps2.c",
             0x1059cc, 284, 384, 13, ((".text",1448),(".data",0),(".bss",8272),(".rodata",64)),
             ((".rodata",0x1b0f98),), "evidence",
             partition_sha256="a1ff7f953465273009e4bec6a9c1bf937896b585de9e4737b9983189ecabfc01",
             unpaired_highs=((620,("stage3p_historical-makepath_rodata",0x1b0f98)),),
             raw_listing="analysis/functions/path_config_00105750.asm",
             relocation_addends=((600,(0x38,0xff20)),)),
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
    # The original C4 body plus a local is_hex helper share one frozen slot.
    # This producer must not be counted as fully historical provenance.
    Producer("s9x-set-c4", "c4-lineage/frontend_c4set", PS2+"frontend_c4set.cpp",
             0x10d7dc, 2912, 0, 128, ((".text",2912),(".data",76),(".bss",0),(".rodata",552)),
             ((".rodata",0x1b192c),), "direct", archive_unit="c4emu.cpp", mixed=True),
    Producer("historical-dsp1-op02", "dsp1emu-ps2", HIST+"dsp1emu_ps2.c",
             0x12c558, 1664, 1532, 201, ((".text",9092),(".data",18368),(".rodata",2152),(".bss",0)),
             ((".data",0x33ce7c),(".rodata",0x1b18b8)), "v81",
             unpaired_highs=((1544,("CosTable2",0x33ce78)),(1552,("SinTable2",0x33ee78))),
             named_data_symbols=tuple("CXdistance CenterX CenterY CosTable2 NAasB NAzsB NumberOfSlope Op02AAS Op02AZS Op02CX Op02CXF Op02CY Op02CYF Op02FX Op02FY Op02FZ Op02LES Op02LESb Op02LFE Op02VOF Op02VVA ReversedLES ScrDispl ScreenX ScreenY ScreenZ SinTable2 TValDebug TValDebug2 ViewerX ViewerX1 ViewerXc ViewerY ViewerY1 ViewerYc ViewerZ ViewerZ1 ViewerZc".split()),
             named_data_targets=(("CosTable2",0x33ce78),("SinTable2",0x33ee78)), normalized=True),
    Producer("historical-dsp1-rxy", "dsp1emu-ps2", HIST+"dsp1emu_ps2.c",
             0x12cbd8, 576, 3196, 73, ((".text",9092),(".data",18368),(".rodata",2152),(".bss",0)),
             ((".data",0x33ce7c),(".rodata",0x1b18b8)), "v80",
             unpaired_highs=((3316,("RVPos",0x3414b0)),),
             named_data_symbols=tuple("NAas NAasB NAzs NAzsB Op02LES RHPos RVPos RXRes RYRes ViewerXc ViewerYc ViewerZc".split()),
             normalized=True),
    Producer("historical-dsp1-op06", "dsp1emu-ps2", HIST+"dsp1emu_ps2.c",
             0x12d05c, 728, 4352, 65, ((".text",9092),(".data",18368),(".rodata",2152),(".bss",0)),
             ((".data",0x33ce7c),(".rodata",0x1b18b8)), "v80",
             named_data_symbols=tuple("CosTable2 ObjPX ObjPX1 ObjPX2 ObjPY ObjPY1 ObjPY2 ObjPZ ObjPZ1 ObjPZ2 Op02AAS Op02AZS Op02FX Op02FY Op02FZ Op02LES Op02LFE Op06H Op06S Op06V Op06X Op06Y Op06Z SinTable2 tanval2".split()),
             named_data_targets=(("CosTable2",0x33ce78),("SinTable2",0x33ee78),("tanval2",0x3414fc)),
             normalized=True),
    Producer("historical-memory-init", "memory-init-src", HIST+"memory_init_ps2.cpp",
             0x151074, 700, 0, 28, ((".text",748),(".data",108),(".bss",0)), (), "v80"),
    Producer("historical-ips", "memory-ips-ps2", HIST+"memory_ips_ps2.cpp",
             0x1584d0, 1188, 0, 81, ((".text",1188),(".data",100),(".bss",0),(".rodata",16)),
             ((".rodata",0x1b6ee8),), "v80"),
    Producer("historical-snapshot-zsnes", "sound-snapshot-lineage/snapshot_zsnes", HIST+"snapshot_zsnes_ps2.cpp",
             0x1728d4, 4944, 0, 204, ((".text",5052),(".data",96),(".bss",0),(".rodata",32)),
             ((".rodata",0x1b8390),), "v81"),
    Producer("historical-mix-stereo", "sound-snapshot-lineage/soundux_mix", HIST+"soundux_mix_ps2.cpp",
             0x175300, 2484, 0, 47, ((".text",4728),(".data",164),(".bss",65536),(".rodata",80)),
             ((".rodata",0x1b83f0),(".bss",0x42ecc0)), "v81"),
    Producer("historical-mix-mono", "sound-snapshot-lineage/soundux_mix", HIST+"soundux_mix_ps2.cpp",
             0x175cb4, 2244, 2484, 35, ((".text",4728),(".data",164),(".bss",65536),(".rodata",80)),
             ((".rodata",0x1b83f0),(".bss",0x42ecc0)), "v81"),
    Producer("historical-sound-reset", "soundux-reset-archived", HIST+"SOUNDUX.CPP",
             0x177a84, 616, 14312, 31, ((".text",15960),(".data",264),(".bss",0),(".rodata",224)),
             ((".rodata",0x1b83d8),), "v80", group_target=True, prior_sound=True),
    Producer("historical-play-sample", "sound-snapshot-lineage/soundux_play", HIST+"soundux_play_ps2.cpp",
             0x177e6c, 656, 0, 17, ((".text",656),(".data",96),(".bss",0),(".rodata",36)),
             ((".rodata",0x1b8490),), "v81", 0x177e6c,
             "3eba0f2ddf8cd7963fa4aef15b0ccc5af323d91acc135b8a3f7722b8c241af89"),
    Producer("historical-spc700-prefix", "sound-snapshot-lineage/spc700_prefix", HIST+"SPC700.CPP",
             0x1780fc, 27432, 0, 2409, ((".text",35096),(".data",9432),(".bss",0),(".rodata",56)),
             ((".rodata",0x1b84b8),), "v81", 0x177e6c,
             "db45ae7f6efbc70ee25a2775560884c405d0f6d619a9a982c07866af2b72c7a5",
             tuple((offset, ("APURegisters", 0x3454d8)) for offset in
                   (14304,14444,14828,16012,16132,16340,16460)), "SPC700.CPP"),
    Producer("historical-spc7110-pack-init", "spc7110-pack", HIST+"spc7110_pack_cache_ps2.cpp",
             0x1806a4, 1244, 0, 85, ((".text",3404),(".data",65832),(".bss",16),(".rodata",240)),
             ((".rodata",0x1b84f0),(".data",0x4134e8),(".bss",0x43ecc0)), "v81",
             unpaired_highs=((676,("decompack",0x413504)),
                             (1132,("stage3p_historical-spc7110-pack-init_rodata",0x1b84f0)),
                             (1224,("s7r",0x413508))),
             named_data_symbols=("LoadUp7110","decompack","pfold","s7r")),
    Producer("historical-spc7110-pack-read", "spc7110-pack", HIST+"spc7110_pack_cache_ps2.cpp",
             0x180b80, 2160, 1244, 174, ((".text",3404),(".data",65832),(".bss",16),(".rodata",240)),
             ((".rodata",0x1b84f0),(".data",0x4134e8),(".bss",0x43ecc0)), "v81",
             named_data_symbols=("decompack","pfold","s7r")),
    Producer("historical-spc7110-cache", "spc7110-cache", HIST+"spc7110_pack_cache_ps2.cpp",
             0x182984, 2336, 0, 176, ((".text",2336),(".data",66096),(".bss",0),(".rodata",88)),
             ((".rodata",0x1b8818),(".data",0x4134e8),(".bss",0x43ecc0)), "v81",
             named_data_symbols=("CleanUp7110","Copy7110","cacheMegs","decompack")),

) + frontend_link_sources.producers(Producer)
DIRECT = {p.tag: p for p in PRODUCERS if p.group == "direct"}
EVIDENCE = tuple(p for p in PRODUCERS if p.group == "evidence")
GROUPS = {group: tuple(p for p in PRODUCERS if p.group == group) for group in ("v80","v81")}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def windows():
    return json.loads(WINDOWS.read_text())["result"]["selected_sources"]


def slot_members(producers):
    """Keep each frozen evidence slot intact, including multipart witnesses."""
    members = {}
    for producer in sorted(producers, key=lambda p: p.address):
        members.setdefault(producer.slot, []).append(producer)
    for address, parts in members.items():
        end = address
        for p in parts:
            if p.address != end:
                raise ValueError("historical producer partition gap or overlap")
            end += p.size
    return members


def contract():
    """Public metadata only; source and target witness pins, no ELF payload."""
    selected = {w["address"]: w for w in windows()}
    with LEDGER.open() as f:
        historical = {int(r["address"], 16): r for r in csv.DictReader(f, delimiter="\t")}
    with LOCAL_LEDGER.open() as f:
        local = {int(r["address"],16): r for r in csv.DictReader(f, delimiter="\t")}
    rows = []
    slots = slot_members(PRODUCERS)
    for p in PRODUCERS:
        w = selected[p.slot]
        extent = sum(part.size for part in slots[p.slot])
        if w["size"] != extent or w["new_bytes"] != extent or w["source_offset"] != 0 or w["relocations"] != (p.relocations if p.raw_listing else 0):
            raise ValueError("historical direct source witness drift: " + p.tag)
        source_hash = digest((ROOT/p.source).read_bytes())
        if p.local_kind:
            lineage = local[p.slot]
            proof = {"c-cpp":"linked-target","hybrid":"linked-target-hybrid",
                     "mnemonic":"linked-target-mnemonic-assembly"}[p.local_kind]
            if (p.slot in historical or lineage["source"] != p.source
                    or lineage["source_sha256"] != source_hash
                    or lineage["proof"] != proof
                    or lineage["raw_sha256"] != w["raw_sha256"]
                    or int(lineage["size"]) != extent
                    or int(lineage["relocations"]) != p.relocations):
                raise ValueError("local producer proof drift: " + p.tag)
            archived_source = archived_hash = None
        elif p.prior_sound:
            prior = historical_sound_reset_link.records()
            archived_source = historical_sound_reset_link.ARCHIVE
            archived_hash = digest(preserved_source("SOUNDUX.CPP"))
            if (digest(historical_dsp1.target_span(p.address,p.group)) != w["raw_sha256"]
                    or sum(int(row["size"]) for row in prior)!=extent
                    or sum(int(row["relocations"]) for row in prior)!=p.relocations):
                raise ValueError("prior historical sound proof drift")
            lineage = {"proof":"prior-provider-linked-target"}
        elif p.mixed:
            lineage = local[p.slot]
            archived_source = (CORE/p.archive_unit).relative_to(ROOT).as_posix()
            archived_hash = digest(preserved_source(p.archive_unit))
            if (p.slot in historical or lineage["source"] != p.source
                    or lineage["source_sha256"] != source_hash
                    or lineage["proof"] != "linked-target"
                    or lineage["raw_sha256"] != w["raw_sha256"]
                    or int(lineage["size"]) != extent
                    or int(lineage["relocations"]) != p.relocations):
                raise ValueError("mixed historical/local proof drift: " + p.tag)
        else:
            lineage = historical[p.slot]
            archived_source = lineage["source"]
            archived_hash = lineage["source_sha256"]
            if p.archive_unit is not None:
                # This part of the joint ledger is an unmodified second source.
                archived_source = (CORE/p.archive_unit).relative_to(ROOT).as_posix()
                archived_hash = digest(preserved_source(p.archive_unit))
                if archived_source not in lineage["witness"]:
                    raise ValueError("historical secondary source witness missing")
            elif lineage["implementation_sha256"] != source_hash:
                raise ValueError("historical implementation hash drift: " + p.tag)
            proof = "frozen-object" if p.raw_listing else "normalized-target" if p.normalized else "linked-target"
            if (lineage["proof"] != proof
                    or (not p.normalized and lineage["raw_sha256"] != w["raw_sha256"]) or int(lineage["size"]) != extent
                    or lineage["target_sha256"] != ("" if p.raw_listing else w["raw_sha256"])
                    or digest((ROOT/archived_source).read_bytes()) != archived_hash):
                raise ValueError("historical lineage/producer mismatch: " + p.tag)
        if p.raw_listing:
            raw, count = rebuild_listing_range((ROOT/p.raw_listing).read_text(), p.address, p.address+p.size)
            if count*4 != p.size or digest(raw) != p.partition_sha256:
                raise ValueError("historical listing target drift: " + p.tag)
        if len(slots[p.slot]) > 1 and not p.partition_sha256:
            raise ValueError("historical partition hash missing")
        rows.append({"tag": p.tag, "source": p.source, "source_sha256": source_hash,
                     "archived_source": archived_source, "archived_source_sha256": archived_hash,
                     "lineage": ("local-"+p.local_kind if p.local_kind else
                                 "mixed-historical-local" if p.mixed else "historical-verified"),
                     "address": f"0x{p.address:08x}", "size": p.size, "relocations": p.relocations,
                     "live_relocations": p.live_relocations, "fixed_hi16": {f"0x{off:x}": list(binding) for off,binding in p.unpaired_highs},
                     "source_offset": p.offset, "group": p.group, "raw_sha256": p.partition_sha256 or w["raw_sha256"],
                     "witness_address": f"0x{p.slot:08x}", "witness_sha256": w["raw_sha256"],
                     "object_layout": dict(p.layout), "providers": dict(p.rodata_providers),
                     "named_data_symbols": list(p.named_data_symbols),
                     "named_data_targets": dict(p.named_data_targets),
                     "lineage_proof": lineage["proof"],
                     "raw_listing": p.raw_listing,
                     "relocation_addends": {f"0x{off:x}": list(pair) for off,pair in p.relocation_addends},
                     "witness": w["name"]})
    return {"format": "snesstation-historical-link-producers-v3", "producers": rows,
            "bytes": sum(p.size for p in PRODUCERS),
            "historical_bytes": sum(p.size for p in PRODUCERS if not p.mixed and not p.local_kind),
            "local_bytes": sum(p.size for p in PRODUCERS if p.local_kind),
            "local_c_cpp_bytes": sum(p.size for p in PRODUCERS if p.local_kind in ("c-cpp", "hybrid")),
            "local_mnemonic_bytes": sum(p.size for p in PRODUCERS if p.local_kind == "mnemonic"),
            "mixed_bytes": sum(p.size for p in PRODUCERS if p.mixed),
            "relocations": sum(p.relocations for p in PRODUCERS),
            "live_relocations": sum(p.live_relocations for p in PRODUCERS),
            "fixed_hi16": sum(len(p.unpaired_highs) for p in PRODUCERS),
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
    normalize = historical_memory_init.normalized_target
    historical_memory_init.verify(snes, build, no_ledger, normalize)
    archived_ips.verify(snes, build, no_ledger, normalize)
    archived_spc7110.verify(snes, build, no_ledger, normalize)
    historical_dsp1.verify(snes, build, no_ledger, normalize)
    historical_sound_reset_link.verify(snes, build)
    frontend_link_sources.verify(snes, build)
    return build


def expected_bytes(p: Producer, prepared: Path):
    if p.raw_listing:
        raw, count = rebuild_listing_range((ROOT/p.raw_listing).read_text(), p.address, p.address+p.size)
        if count*4 != p.size:
            raise ValueError("historical listing extent drift")
    elif p.normalized or p.group_target:
        # The independent lineage or local reconstruction proof validates
        # the source object; use the frozen assembly span as the target
        # for the full placed-link comparison.
        raw = historical_dsp1.target_span(p.address, p.group)
    else:
        f = ELFFile(prepared/(p.stem+".elf"))
        sec = next(s for s in f.sections if s.name == ".text")
        start = sec.offset + p.address - sec.address
        raw = f.data[start:start+p.size]
    w = next(w for w in windows() if w["address"] == p.slot)
    if len(raw) != p.size or digest(raw) != (p.partition_sha256 or w["raw_sha256"]):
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
        named_data_symbols=frozenset(p.named_data_symbols), source_offset=p.offset,
        source_tail=layout[".text"]-p.offset-p.size, unpaired_highs=dict(p.unpaired_highs),
        named_data_targets=dict(p.named_data_targets),
        relocation_addends=dict(p.relocation_addends),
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
    slots = slot_members(batch)
    if not all((address,sum(p.size for p in parts)) in roster for address,parts in slots.items()):
        raise ValueError("historical group replacement missing audited range")
    old = ELFFile(output)
    old_sections = {s.name:s for s in old.sections}
    members = []
    names = []
    # Binutils 2.14 partial links can crash on mixed MIPS debug records.
    # These sections are discarded by the final link anyway.
    strip_debug = [item for name in (".mdebug", ".mdebug.eabi64", ".comment", ".pdr")
                   for item in ("--remove-section", name)]
    for address, parts in slots.items():
        name = prefix+f".{address:08x}"
        sec = old_sections[name]
        raw = b"".join(expected_bytes(p, prepared) for p in parts)
        witness = next(w for w in windows() if w["address"] == address)
        if (digest(raw) != witness["raw_sha256"]
                or old.data[sec.offset:sec.offset+sec.size] != raw):
            raise ValueError("historical source/old group bytes mismatch: "+name)
        for p in parts:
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
    for address, parts in slots.items():
        name = prefix+f".{address:08x}"
        if not any(s.name == ".rel"+name and s.size == 8*sum(p.live_relocations for p in parts) for s in final.sections):
            raise ValueError("historical group relocation count drift: "+name)
    for name,s in actual.items():
        if name not in names:
            old_sec=old_sections[name]
            if final.data[s.offset:s.offset+s.size] != old.data[old_sec.offset:old_sec.offset+old_sec.size]:
                raise ValueError("historical replacement changed an unrelated section")
    return combined


def replace_evidence(gate, output, ranges, prefix, prepared, build, cxx, objcopy, linker,
                     aliases, reference=None):
    """Replace the makepath subrange without changing the enclosing link slot.

    The surrounding words are from the independently checked old evidence
    object, not the target oracle. Only the chosen subrange is replaced by the
    compiler-produced code member; the remaining evidence is unchanged.
    """
    import struct
    if len(EVIDENCE) != 1:
        raise ValueError("unexpected historical evidence producer roster")
    p = EVIDENCE[0]
    matches = [(a,s) for a,s in ranges if a <= p.address and p.address+p.size <= a+s]
    if len(matches) != 1:
        raise ValueError("historical makepath missing enclosing evidence slot")
    address, size = matches[0]
    name = prefix+f".{address:08x}"
    old = ELFFile(output)
    sections = {s.name:s for s in old.sections}
    sec = sections[name]
    raw = old.data[sec.offset:sec.offset+sec.size]
    start = p.address-address
    end = start+p.size
    if sec.size != size or raw[start:end] != expected_bytes(p, prepared):
        raise ValueError("historical makepath enclosing evidence mismatch")
    strip = [item for n in (".mdebug", ".mdebug.eabi64", ".comment", ".pdr")
             for item in ("--remove-section", n)]
    remaining = build/"evidence-without-makepath-slot.o"
    gate.run([objcopy,*strip,"--remove-section",name,output,remaining])
    converted, placement = derive(gate,p,prepared,build,objcopy,aliases,reference)
    derived = build/"historical-makepath-evidence.o"
    gate.run([objcopy,*strip,"--rename-section",
              placement[0]+f".{p.address:08x}="+name,converted,derived])

    def fragment(stem, chunk):
        if not chunk:
            return []
        if len(chunk)%4:
            raise ValueError("unaligned historical evidence fragment")
        source = build/(stem+".S")
        source.write_text(f'    .section {name},"ax",@progbits\n    .balign 4\n'
                          + "".join(f"    .word 0x{word:08x}\n" for word, in struct.iter_unpack("<I",chunk)))
        obj = source.with_suffix(".o")
        gate.stage3o.stage3i.compile_one(cxx, ("-G0","-EL","-mno-abicalls","-march=r5900","-mtune=r5900"),
                                         source,obj)
        stripped = build/(stem+"-stripped.o")
        gate.run([objcopy,*strip,obj,stripped])
        return [stripped]

    before = fragment("historical-evidence-before",raw[:start])
    after = fragment("historical-evidence-after",raw[end:])
    combined = build/"evidence-historical-linked.o"
    gate.run([linker,"-EL","-r",remaining,*before,derived,*after,"-o",combined])
    final = ELFFile(combined)
    actual = {s.name:s for s in final.sections if s.name.startswith(prefix+".")}
    wanted = {prefix+f".{a:08x}":s for a,s in ranges}
    if {n:s.size for n,s in actual.items()} != wanted:
        raise ValueError("historical evidence slot extent drift")
    for n,s in actual.items():
        old_sec = sections[n]
        new_raw = final.data[s.offset:s.offset+s.size]
        old_raw = old.data[old_sec.offset:old_sec.offset+old_sec.size]
        if n != name and new_raw != old_raw:
            raise ValueError("historical unrelated evidence changed")
        if n == name and (new_raw[:start] != raw[:start] or new_raw[end:] != raw[end:]):
            raise ValueError("historical evidence fragment changed")
    if not any(s.name == ".rel"+name and s.size == 8*p.live_relocations for s in final.sections):
        raise ValueError("historical makepath relocation count drift")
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
    # Exercise both an exact enclosing slot and a slot with surrounding words
    # from the same public disassembly. The private replay uses its real roster.
    for ranges in ([(0x1059cc,284)], [(0x1059c8,292),(0x1057fc,4)]):
        prefix = ".text.stage3p.evidence"
        source = build/"makepath-public-evidence.S"
        lines = []
        expected = {}
        for a,size in ranges:
            raw,count = rebuild_listing_range((ROOT/EVIDENCE[0].raw_listing).read_text(),a,a+size)
            if count*4 != size:
                raise ValueError("makepath test witness incomplete")
            expected[a] = raw
            lines.append(f'    .section {prefix}.{a:08x},"ax",@progbits')
            lines.extend(f"    .word 0x{int.from_bytes(raw[i:i+4],'little'):08x}" for i in range(0,size,4))
        source.write_text("\n".join(lines)+"\n")
        old = source.with_suffix(".o")
        gate.stage3o.stage3i.compile_one(cxx, ("-G0","-EL","-mno-abicalls","-march=r5900","-mtune=r5900"),
                                         source,old)
        sections=[(prefix,a,size,None) for a,size in ranges]
        new=replace_evidence(gate,old,ranges,prefix,prepared,build,cxx,objcopy,linker,aliases)
        if link_sections(gate,linker,[new],sections,aliases,build,"makepath-evidence") != expected:
            raise ValueError("historical makepath enclosing link drift")
        if len(ranges) == 1:
            exact = build/"makepath-public-exact.o"
            shutil.copyfile(new, exact)
            all_objects.append(exact)
            all_sections.extend(sections)
            all_expected.update(expected)
    if link_sections(gate,linker,all_objects,all_sections,aliases,build,"all-producers") != all_expected:
        raise ValueError("merged historical link bytes drift")
    print(f"Verified final-link producers: {len(PRODUCERS)} / {contract()['bytes']} bytes / {contract()['live_relocations']} live relocations / {contract()['fixed_hi16']} fixed HI16; public old/new link identical")


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler",type=Path,default=ROOT/"build/toolchains/ee-gcc-3.2.2-cxx-stage1/prefix/bin/ee-g++")
    args=p.parse_args()
    public_proof(args.compiler.resolve())
