"""Verify local reconstructed source independently of historical provenance."""
from pathlib import Path
import csv
import hashlib
import io
import json
import re
import shlex
import subprocess

from build_source_tree import compile_one, read_manifest, DEFAULT_CFLAGS, set_instruction_section_alignment
from compare_elf_functions import ELFFile
from objdump_listing_to_binary import rebuild_listing_range
import archived_mathfp
from run_match_miner import COMMON_FLAGS as MINER_FLAGS, PROFILES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/functions/reconstructed_frontier_audit.tsv"
FIELDS = ("address", "symbol", "source", "source_sha256", "size",
          "relocations", "proof", "raw_sha256", "witness")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verify(cc, snes, build, check):
    build = build / "local-reconstructions"
    build.mkdir(parents=True, exist_ok=True)
    rows = []
    units = read_manifest(ROOT / "analysis/source_tree/translation_units.tsv")
    windows_path = "analysis/link_identity/code_windows.json"
    windows = json.loads((ROOT/windows_path).read_text())["result"]["selected_sources"]
    def add(addr, name, src, raw, nr, proof, witness):
        rows.append(dict(address=f"0x{addr:08x}", symbol=name, source=src,
                         source_sha256=sha((ROOT/src).read_bytes()), size=str(len(raw)),
                         relocations=str(nr), proof=proof, raw_sha256=sha(raw), witness=witness))
    def canonical(src):
        unit = next(u for u in units if u.source == src)
        _, path = compile_one(cc, snes.CXX, shlex.split(DEFAULT_CFLAGS), unit, build)
        return path
    # Already-preserved frontend C/C++ implementations lacked inventory
    # entries despite having complete, independent frozen source-object proofs.
    frontend_leaves = "src/ps2/native_frontend_leaves.c"
    controllers = "src/snes9x/native_controllers.cpp"
    for address, src, symbol in (
        (0x1029c4, "src/ps2/native_frontend_wait.c", "snes_p28_001029c4"),
        (0x1057fc, "src/ps2/path_helpers_recovered.c", "build_state_path_001057fc"),
        (0x101858, frontend_leaves, "snes_leaf_00101858"),
        (0x101860, frontend_leaves, "snes_leaf_00101860"),
        (0x101878, frontend_leaves, "snes_leaf_00101878"),
        (0x1018fc, frontend_leaves, "snes_leaf_001018fc"),
        (0x101904, frontend_leaves, "snes_leaf_00101904"),
        (0x10190c, frontend_leaves, "snes_leaf_0010190c"),
        (0x101914, frontend_leaves, "snes_leaf_00101914"),
        (0x10191c, frontend_leaves, "snes_leaf_0010191c"),
        (0x1019a0, frontend_leaves, "snes_leaf_001019a0"),
        (0x1056b0, frontend_leaves, "snes_leaf_001056b0"),
        (0x1056b8, frontend_leaves, "snes_leaf_001056b8"),
        (0x10e33c, frontend_leaves, "snes_leaf_0010e33c"),
        (0x10e348, frontend_leaves, "snes_leaf_0010e348"),
        (0x10e354, frontend_leaves, "snes_leaf_0010e354"),
        (0x10421c, frontend_leaves, "frontend_object_init_0010421c"),
        (0x101880, controllers, "_Z18JustifierOffscreenv"),
        (0x101888, controllers, "_Z16JustifierButtonsRj"),
        (0x104e48, controllers, "S9xReadSuperScopePosition"),
        (0x104e50, controllers, "S9xReadMousePosition"),
    ):
        elf = ELFFile(canonical(src)); sym = elf.find_symbol(symbol)
        raw = elf.symbol_bytes(sym,sym.size); masks = elf.relocation_masks(sym,sym.size)
        w = next(x for x in windows if x["address"] == address and x["symbol"] == symbol)
        if (w["source_offset"] != 0 or w["new_bytes"] != w["size"] or sym.size != w["size"]
                or sha(raw) != w["raw_sha256"] or len(masks) != w["relocations"]
                or not all(m.known for m in masks)):
            raise ValueError("local frontend frozen object drift: "+symbol)
        add(address,symbol,src,raw,len(masks),"frozen-object",windows_path)

    # Direct-ABI candidates promoted into src/, plus earlier C models with
    # complete matching windows. Keep the exact historical compiler profiles.
    v47 = "src/ps2/reconstructed_reference/frontend_v47.c"
    v48 = "src/ps2/reconstructed_reference/frontend_v48.c"
    v47_flags = ("-G0", "-EL", "-pipe", "-w", "-fomit-frame-pointer",
                 "-fstrict-aliasing", "-fno-common", "-fshort-double",
                 "-mlong64", "-mhard-float", "-mno-abicalls", "-march=r5900",
                 "-mtune=r5900", "-Os")
    compiled = {}
    for address, src, symbol, profile in (
        (0x1005b0, v48, "v48_001005b0", "o2"),
        (0x101814, v47, "v47_leaf_control", "v47"),
        (0x101890, "src/ps2/small_dispatch_recovered.c", "snes_dispatch_00101890", "o2"),
        (0x101924, v48, "v48_00101924", "o2"),
        (0x101b04, v47, "v47_gs_clear", "v47"),
        (0x101e8c, "src/ps2/progress11_frontend_recovered.c", "snes_p20_00101e8c", "os"),
        (0x103c7c, v47, "v47_cdvd_getdir", "v47"),
        (0x103cb0, v47, "v47_record_is_file", "v47"),
        (0x103cd4, "src/ps2/progress21_small_helpers_recovered.c", "snes_p21_00103cd4", "os"),
        (0x103d90, v47, "v47_cdfs_path", "v47"),
        (0x1041c0, v47, "v47_leaf_control", "v47"),
        (0x104998, v47, "v47_pad_wait", "v47"),
        (0x1049f0, v47, "v47_pad_open", "v47"),
        (0x105718, v47, "v47_snapshot_path", "v47"),
        (0x105750, "src/ps2/path_helpers_recovered.c", "build_sram_path_00105750", "os"),
        (0x1059cc, "src/ps2/path_helpers_recovered.c", "_makepath", "os"),
        (0x105cb8, v48, "v48_00105cb8", "os"),
        (0x105d30, v47, "v47_save_sram", "v47"),
        (0x105d78, v48, "v48_00105d78", "os"),
        (0x105e04, v47, "v47_audio_shutdown", "v47"),
        (0x106054, v48, "v48_00106054", "os"),
        (0x106824, v47, "v47_mc_probe", "v47"),
        (0x106bcc, "src/ps2/audio_rpc_recovered.c", "is_sram_extension_00106bcc", "os"),
        (0x106c08, "src/ps2/progress21_small_helpers_recovered.c", "snes_p21_00106c08", "o2"),
    ):
        key = (src, profile)
        if key not in compiled:
            obj = build / (Path(src).stem + "-" + profile + ".o")
            flags = v47_flags if profile == "v47" else (*MINER_FLAGS, *PROFILES[profile])
            subprocess.run([str(cc), *flags, "-c", str(ROOT/src), "-o", str(obj)], check=True)
            compiled[key] = ELFFile(obj)
        elf = compiled[key]; sym = elf.find_symbol(symbol)
        raw = elf.symbol_bytes(sym, sym.size)
        masks = elf.relocation_masks(sym, sym.size)
        w = next(x for x in windows if x["address"] == address and x["symbol"] == symbol)
        if (w["source_offset"] != 0 or w["new_bytes"] != w["size"]
                or sym.size != w["size"] or sha(raw) != w["raw_sha256"]
                or len(masks) != w["relocations"] or not all(m.known for m in masks)):
            raise ValueError("direct ABI frontend object drift: " + symbol)
        add(address, symbol, src, raw, len(masks), "frozen-object", windows_path)

    # Reconstruct the complete frontend partitions, not just the first
    # function named in the old progress manifest. Resolve every provider
    # and the joypad jump table at their recorded target addresses.
    src = "src/ps2/reconstructed_reference/frontend_file_sync.c"
    obj = build / "frontend-file-sync.o"
    subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"], "-ffunction-sections",
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    script = ROOT / "tools/reconstructed_frontend_file_sync.ld"
    linked = build / "frontend-file-sync.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T", str(script),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    for address, members in (
        (0x104234, ((0x104234, "load_file", 232), (0x10431c, "destroy", 60))),
        (0x104358, ((0x104358, "destroy", 60), (0x104394, "destroy_delete", 80),
                    (0x1043e4, "format", 52))),
        (0x104a54, ((0x104a54, "controller_init", 360),)),
        (0x104bbc, ((0x104bbc, "read_joypad", 652),)),
        (0x105898, ((0x105898, "sync_speed", 308),)),
    ):
        chunks = []
        count = 0
        for addr, name, size in members:
            sym = elf.find_symbol(name)
            fs = final.find_symbol(name)
            masks = elf.relocation_masks(sym, size)
            # Two adjacent destructor bodies are byte-identical and use
            # the same absolute providers; neither has a PC-relative call.
            shared = name == "destroy" and addr == 0x104358
            if (sym.size != size or fs.size != size
                    or fs.value != (0x10431c if shared else addr)
                    or not all(m.known for m in masks)):
                raise ValueError("file/sync frontend symbol drift: " + name)
            chunks.append(final.symbol_bytes(fs, size))
            count += len(masks)
        raw = b"".join(chunks)
        w = next(w for w in windows if w["address"] == address)
        if w["source_offset"] or w["new_bytes"] != w["size"] or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]:
            raise ValueError(f"file/sync frontend linked target drift: {address:#x}")
        add(address, "+".join(m[1] for m in members), src, raw, count,
            "linked-target", windows_path + "#" + w["name"])
    # Absolute switch dispatch entries, independently checked against the
    # target data at 0x1b0e20. No table bytes are injected into the object.
    table = next(s for s in final.sections if s.name == ".rodata")
    if table.address != 0x1b0e20 or final.data[table.offset:table.offset+20] != bytes.fromhex(
            "f84b1000f84b1000984d1000d04d1000084e1000"):
        raise ValueError("joypad switch table drift")

    # More complete provider-linked frontend routines: graphics uploads,
    # C++ message allocation/unwind, and the PS2 adaptation of the archived
    # S-DD1 pack loader. Validate the entire instruction window in each case.
    for stem, suffix, compiler, name, address, size, relocations in (
        ("textures", "cpp", snes.CXX, "load_textures", 0x1019a8, 348, 39),
        ("message", "cpp", snes.CXX, "slide", 0x103b34, 328, 24),
        ("sdd1", "c", cc, "load_sdd1", 0x105e48, 524, 43),
        ("load_config", "cpp", snes.CXX, "load_config", 0x1060dc, 996, 91),
        ("icon", "c", cc, "make_icon", 0x107358, 544, 35),
        ("panel", "cpp", snes.CXX, "draw_panel", 0x101b64, 808, 40),
        ("intro", "cpp", snes.CXX, "intro", 0x101ef0, 2772, 145),
        ("options", "cpp", snes.CXX, "options", 0x103314, 2080, 149),
        ("game_menu", "cpp", snes.CXX, "game_menu", 0x100e78, 2460, 192),
        ("mc_browser", "cpp", snes.CXX, "browse_card", 0x106ca0, 1720, 75),
        ("gui", "cpp", snes.CXX, "top_level_gui", 0x102ab0, 2148, 180),
        ("main", "cpp", snes.CXX, "main_candidate", 0x104f18, 1944, 220),
        ("calibrate", "cpp", snes.CXX, "calibrate", 0x103dd4, 1004, 58),
    ):
        src = f"src/ps2/reconstructed_reference/frontend_{stem}.{suffix}"
        obj = build / f"frontend-{stem}.o"
        extra = ("-fno-short-double",) if stem in ("mc_browser", "gui") else ()
        subprocess.run([str(compiler), *MINER_FLAGS, *PROFILES["os"], *extra,
                        "-c", str(ROOT/src), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        sym = elf.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != size or len(masks) != relocations or not all(m.known for m in masks):
            raise ValueError("frontend extent drift: " + name)
        linked = build / f"frontend-{stem}.elf"
        script = ROOT / f"tools/reconstructed_frontend_{stem}.ld"
        subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                        str(script), str(obj), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        fs = final.find_symbol(name)
        raw = final.symbol_bytes(fs, fs.size)
        w = next(w for w in windows if w["address"] == address)
        if (fs.value != address or w["source_offset"] or w["new_bytes"] != w["size"]
                or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
            raise ValueError("frontend linked target drift: " + name)
        if stem == "gui":
            table = next(s for s in final.sections if s.name == ".rodata")
            if (table.address != 0x1b0ba0 or table.size != 16
                    or final.data[table.offset:table.offset+16] != bytes.fromhex(
                        "333333333333c33f333333333333c33f")):
                raise ValueError("GUI double constants drift")
        if stem == "mc_browser":
            table = next(s for s in final.sections if s.name == ".rodata")
            if (table.address != 0x1b1468 or table.size != 16
                    or final.data[table.offset:table.offset+16] != bytes.fromhex(
                        "333333333333c33f333333333333c33f")):
                raise ValueError("memory card browser double constants drift")
        if stem == "game_menu":
            table = next(s for s in final.sections if s.name == ".rodata")
            if (table.address != 0x1b0a10 or table.size != 56
                    or final.data[table.offset:table.offset+56] != bytes.fromhex(
                        "6812100050111000a8121000901310009414100084151000fc171000"
                        "041610007c161000bc161000fc16100054171000ac171000d4171000")):
                raise ValueError("game menu switch table drift")
        if stem == "options":
            table = next(s for s in final.sections if s.name == ".rodata")
            if (table.address != 0x1b0d20 or table.size != 88
                    or final.data[table.offset:table.offset+88] != bytes.fromhex(
                        "ec331000f03410007435100048361000983610001c371000d43710000038100028381000a838100028391000"
                        "043a1000203a1000403a1000703a1000903a1000b03a1000e03a1000f03a1000003b1000003b1000203b1000")):
                raise ValueError("options switch table drift")
        proof = "linked-target-hybrid" if stem in ("gui", "main") else "linked-target"
        add(address, name, src, raw, len(masks), proof, windows_path + "#" + w["name"])

    # Compile complete frontend source partitions and link all their
    # providers. The INI entry comprises three independent functions.
    for stem, suffix, compiler, address, members in (
        ("gfx", "c", cc, 0x100114, ((0x100114, "init_gfx", 632, 64),)),
        ("calibrate_game", "cpp", snes.CXX, 0x1008dc,
         ((0x1008dc, "calibrate_game", 1436, 90),)),
        ("ini", "c", cc, 0x104418,
         ((0x104418, "ini_get", 572, 36),
          (0x104654, "ini_section", 316, 22),
          (0x104790, "ini_key", 520, 35))),
        ("mc", "cpp", snes.CXX, 0x10689c, ((0x10689c, "check_card", 816, 55),)),
        ("c4conv", "cpp", snes.CXX, 0x10c340, ((0x10c340, "C4ConvOAM", 952, 9),)),
        ("c4scale", "cpp", snes.CXX, 0x10c6f8, ((0x10c6f8, "C4DoScaleRotate", 1208, 29),)),
        ("c4transform", "cpp", snes.CXX, 0x10cfa4, ((0x10cfa4, "C4TransformLines", 772, 46),)),
        ("c4set", "cpp", snes.CXX, 0x10d7dc,
         ((0x10d7dc, "S9xSetC4", 2828, 128), (0x10e2e8, "is_hex", 84, 0))),
    ):
        src = f"src/ps2/reconstructed_reference/frontend_{stem}.{suffix}"
        obj = build / f"frontend-{stem}.o"
        extra = ("-fbuiltin",) if stem == "c4set" else ()
        subprocess.run([str(compiler), *MINER_FLAGS, *PROFILES["os"], *extra,
                        "-c", str(ROOT/src), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        set_instruction_section_alignment(obj, ".text", 4)
        linked = build / f"frontend-{stem}.elf"
        subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                        str(ROOT/f"tools/reconstructed_frontend_{stem}.ld"),
                        str(obj), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        chunks = []
        for addr, name, size, relocations in members:
            sym = elf.find_symbol(name)
            fs = final.find_symbol(name)
            masks = elf.relocation_masks(sym, sym.size)
            if (sym.size != size or fs.size != size or fs.value != addr
                    or len(masks) != relocations or not all(m.known for m in masks)):
                raise ValueError("frontend partition extent drift: " + name)
            chunks.append(final.symbol_bytes(fs, size))
        raw = b"".join(chunks)
        w = next(w for w in windows if w["address"] == address)
        if (w["source_offset"] or w["new_bytes"] != w["size"]
                or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
            raise ValueError(f"frontend partition linked target drift: {address:#x}")
        add(address, "+".join(m[1] for m in members), src, raw,
            sum(m[3] for m in members), "linked-target", windows_path + "#" + w["name"])

    # PS2 mixer variants: preserve the original algorithm with the
    # unaligned read ABI, static stereo modulation buffer, and normal double.
    src = "src/snes9x/historical_reference/soundux_mix_ps2.cpp"
    obj = build / "soundux-mix.o"
    layout = snes.BUILD / "ps2-headers"
    includes = (snes.BUILD / "compat", snes.REF / "newlib-1.10.0-bac0006c-headers",
                layout, layout / "unzip", snes.REF / "snes9x-1.41-1-zlib")
    flags = [f for f in snes.FLAGS if f != "-fshort-double"]
    subprocess.run([str(snes.CXX), *flags, "-DZLIB", *("-I"+str(p) for p in includes),
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    set_instruction_section_alignment(obj, ".text", 4)
    linked = build / "soundux-mix.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_soundux_mix.ld"),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    for address, name, size, relocations in (
        (0x175300, "_Z9MixStereoi", 2484, 47),
        (0x175cb4, "_Z7MixMonoi", 2244, 35),
    ):
        sym = elf.find_symbol(name)
        fs = final.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        raw = final.symbol_bytes(fs, size)
        w = next(w for w in windows if w["address"] == address)
        if (sym.size != size or fs.size != size or fs.value != address
                or len(masks) != relocations or not all(m.known for m in masks)
                or w["source_offset"] or w["new_bytes"] != w["size"]
                or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
            raise ValueError("sound mixer linked target drift: " + name)
        add(address, name, src, raw, relocations, "linked-target", windows_path+"#"+w["name"])

    # ZSNES snapshot importer: PS2 fileIO and unaligned read variant.
    src = "src/snes9x/historical_reference/snapshot_zsnes_ps2.cpp"
    obj = build / "snapshot-zsnes.o"
    subprocess.run([str(snes.CXX), *snes.FLAGS, "-DZLIB", *("-I"+str(p) for p in includes),
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    set_instruction_section_alignment(obj, ".text", 4)
    linked = build / "snapshot-zsnes.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_snapshot_zsnes.ld"),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    address, name, size, relocations = 0x1728d4, "_Z16S9xUnfreezeZSNESPKc", 4944, 204
    sym = elf.find_symbol(name)
    fs = final.find_symbol(name)
    masks = elf.relocation_masks(sym, sym.size)
    raw = final.symbol_bytes(fs, size)
    w = next(w for w in windows if w["address"] == address)
    if (sym.size != size or fs.size != size or fs.value != address
            or len(masks) != relocations or not all(m.known for m in masks)
            or w["source_offset"] or w["new_bytes"] != w["size"]
            or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
        raise ValueError("ZSNES snapshot linked target drift")
    add(address, name, src, raw, relocations, "linked-target", windows_path+"#"+w["name"])

    # The inventory extent crosses translation units and ends 16 bytes
    # into Apu9F. It is a partition, not one independent source function.
    src = "src/snes9x/historical_reference/soundux_play_ps2.cpp"
    spc_src = "third_party/historical_refs/snes9x-1.41-1-core/SPC700.CPP"
    chunks = []
    total_relocations = 0
    for source, stem, address, size, cflags, count in (
        (src, "soundux_play", 0x177e6c, 656, flags, 17),
        (spc_src, "spc700_prefix", 0x1780fc, 27432, snes.FLAGS, 2411),
    ):
        obj = build / (stem + ".o")
        subprocess.run([str(snes.CXX), *cflags, "-DZLIB", *("-I"+str(p) for p in includes),
                        "-x", "c++", "-c", str(ROOT/source), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        first = elf.find_symbol("_Z13S9xPlaySamplei" if source == src else "_Z4STOPPc")
        if first.value != 0 or (source == src and first.size != size) or (
                source == spc_src and elf.find_symbol("_Z5Apu9Fv").value + 16 != size):
            raise ValueError("SPC700 aggregate extent drift")
        syms = [s for s in elf.symbols if s.section_index == first.section_index
                and s.size and 0 <= s.value < size]
        masks = [m for s in syms for m in elf.relocation_masks(s, min(s.size, size-s.value))]
        if len(masks) != count or not all(m.known for m in masks):
            raise ValueError("SPC700 aggregate relocation drift")
        total_relocations += count
        set_instruction_section_alignment(obj, ".text", 4)
        linked = build / (stem + ".elf")
        subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                        str(ROOT/("tools/reconstructed_"+stem+".ld")),
                        str(obj), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        section = next(s for s in final.sections if s.name == ".text")
        if section.address != address or section.size < size:
            raise ValueError("SPC700 aggregate linked extent drift")
        chunks.append(final.data[section.offset:section.offset+size])
    address = 0x177e6c
    raw = b"".join(chunks)
    w = next(w for w in windows if w["address"] == address)
    if (w["source_offset"] or w["new_bytes"] != w["size"]
            or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
        raise ValueError("SPC700 aggregate linked target drift")
    add(address, "_Z13S9xPlaySamplei+SPC700-prefix", src, raw, total_relocations,
        "linked-target", windows_path+"#"+w["name"]+";"+spc_src)

    # A target-derived C path splitter, with a four-instruction inline EE
    # byte copy for the historical allocation/scheduling. Check full linkage.
    src = "src/ps2/reconstructed_reference/frontend_path_split.c"
    obj = build / "frontend-path-split.o"
    subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"],
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol("path_split")
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != 464 or len(masks) != 15 or not all(m.known for m in masks):
        raise ValueError("path splitter extent drift")
    set_instruction_section_alignment(obj, ".text", 4)
    linked = build / "frontend-path-split.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_path_split.ld"),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    fs = final.find_symbol("path_split")
    raw = final.symbol_bytes(fs, fs.size)
    w = next(w for w in windows if w["address"] == 0x105ae8)
    if (fs.value != 0x105ae8 or w["source_offset"] or w["new_bytes"] != w["size"]
            or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
        raise ValueError("path splitter linked target drift")
    add(0x105ae8, "path_split", src, raw, len(masks), "linked-target",
        windows_path + "#" + w["name"])

    # The emulation frame and adjacent VBlank callback form one partition.
    # The callback uses the actual EE interrupt-enable instruction.
    src = "src/ps2/reconstructed_reference/frontend_frame.cpp"
    obj = build / "frontend-frame.o"
    subprocess.run([str(snes.CXX), *MINER_FLAGS, *PROFILES["os"],
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    linked = build / "frontend-frame.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_frame.ld"),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    chunks = []
    for address, name, size, relocations in (
        (0x1005ec, "frame", 644, 51),
        (0x100870, "handler", 108, 13),
    ):
        sym = elf.find_symbol(name)
        fs = final.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        if (sym.size != size or fs.size != size or fs.value != address
                or len(masks) != relocations or not all(m.known for m in masks)):
            raise ValueError("frame presentation extent drift: " + name)
        chunks.append(final.symbol_bytes(fs, size))
    raw = b"".join(chunks)
    w = next(w for w in windows if w["address"] == 0x1005ec)
    if (w["source_offset"] or w["new_bytes"] != w["size"]
            or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]):
        raise ValueError("frame presentation linked target drift")
    add(0x1005ec, "frame+handler", src, raw, 64, "linked-target", windows_path + "#" + w["name"])

    # The INI save routine and adjacent independent clock getter share one
    # frozen progress partition. Both bodies must be compiled and linked.
    src = "src/ps2/reconstructed_reference/frontend_save_config.c"
    obj = build / "frontend-save-config.o"
    subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"],
                    "-c", str(ROOT/src), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    linked = build / "frontend-save-config.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT/"tools/reconstructed_frontend_save_config.ld"),
                    str(obj), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    chunks = []
    for address, name, size, relocations in (
        (0x1064c0, "save_config", 836, 92),
        (0x106804, "get_clock", 32, 0),
    ):
        sym = elf.find_symbol(name)
        fs = final.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        if (sym.size != size or fs.size != size or fs.value != address
                or len(masks) != relocations or not all(m.known for m in masks)):
            raise ValueError("save configuration partition extent drift: " + name)
        chunks.append(final.symbol_bytes(fs, size))
    raw = b"".join(chunks)
    w = next(w for w in windows if w["address"] == 0x1064c0)
    if w["source_offset"] or w["new_bytes"] != w["size"] or len(raw) != w["size"] or sha(raw) != w["raw_sha256"]:
        raise ValueError("save configuration partition linked target drift")
    add(0x1064c0, "save_config+get_clock", src, raw, 92, "linked-target", windows_path + "#" + w["name"])

    # Rebuild the actual module loader C, link all five named SDK call
    # providers, and compare against the complete frozen bridge partition.
    src = "src/ps2/load_module_buffer.c"
    obj = canonical(src); elf = ELFFile(obj)
    sym = elf.find_symbol("loadModuleBuffer")
    masks = elf.relocation_masks(sym,sym.size)
    if sym.size != 156 or len(masks) != 5 or not all(m.known for m in masks):
        raise ValueError("module loader extent drift")
    asm = "matching/candidates/stage3p_code_residual_exact.S"
    label = "stage3p_frontend_module_bridge_00104e48"
    s = (ROOT/asm).read_text().split(label+":",1)[1].split(".size "+label+",",1)[0]
    bridge = b"".join(int(w,16).to_bytes(4,"little") for w in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",s))
    w = next(x for x in windows if x["name"] == label)
    if len(bridge) != w["size"] or sha(bridge) != w["raw_sha256"]:
        raise ValueError("module loader bridge witness drift")
    expected = bridge[0x104e7c-0x104e48:]
    script = build/"module-loader.ld"
    script.write_text("""SifAllocIopHeap = 0x19d63c;
SifSetDma = 0x19cee0;
SifDmaStat = 0x19ced0;
SifLoadModuleBuffer = 0x19d620;
SifFreeIopHeap = 0x19d6b8;
SECTIONS { .text 0x104e7c : { *(.text) } /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }
""")
    linked = build/"module-loader.elf"
    set_instruction_section_alignment(obj, ".text", 4)
    subprocess.run([str(cc.with_name("ee-ld")),"-EL","-T",str(script),str(obj),"-o",str(linked)],check=True)
    final = ELFFile(linked); fs = final.find_symbol(sym.name)
    raw = final.symbol_bytes(fs,fs.size)
    if fs.value != 0x104e7c or raw != expected:
        raise ValueError("module loader linked target drift")
    add(0x104e7c,sym.name,src,raw,len(masks),"linked-target",windows_path+";"+asm)

    # The shutdown path is exactly 36 bytes (the next word belongs to
    # loadModuleBuffer), with all five relocation fields resolved.
    src = "src/ps2/libmtap_recovered.c"
    obj = build / "frontend-shutdown.o"
    subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"], "-c", str(ROOT/src), "-o", str(obj)], check=True)
    e = ELFFile(obj); sym = e.find_symbol("frontend_shutdown_00104e58")
    masks = e.relocation_masks(sym, sym.size)
    if sym.size != 36 or len(masks) != 5 or not all(m.known for m in masks):
        raise ValueError("shutdown extent drift")
    script = build / "frontend-shutdown.ld"
    script.write_text(f"""g_p12_memory = 0x34e2b0;
per_rom_cleanup_00151330 = 0x151330;
apu_buffer_cleanup_0010a8bc = 0x10a8bc;
exit_wrapper_0019c5cc = 0x19c5cc;
SECTIONS {{ .text {0x104e58-sym.value:#x} : {{ *(.text) }} /DISCARD/ : {{ *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }} }}
""")
    set_instruction_section_alignment(obj, ".text", 4)
    linked = build / "frontend-shutdown.elf"
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T", str(script), str(obj), "-o", str(linked)], check=True)
    e = ELFFile(linked); sym = e.find_symbol(sym.name)
    raw = e.symbol_bytes(sym, sym.size)
    if sym.value != 0x104e58 or raw != bridge[0x10:0x34]:
        raise ValueError("shutdown linked target drift")
    add(0x104e58, sym.name, src, raw, len(masks), "linked-target", windows_path+";"+asm)

    src = "src/ps2/libc_misc_recovered.c"
    obj = build / "fatal-spin.o"
    subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"], "-c", str(ROOT/src), "-o", str(obj)], check=True)
    e = ELFFile(obj); sym = e.find_symbol("snes_fatal_spin_00107578")
    raw = e.symbol_bytes(sym, sym.size)
    label = "stage3p_sjpcm_puts_bridge_00107578"
    s = (ROOT/asm).read_text().split(label+":",1)[1].split(".size "+label+",",1)[0]
    full = b"".join(int(word,16).to_bytes(4,"little") for word in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",s))
    w = next(x for x in windows if x["name"] == label)
    if (len(full) != w["size"] or sha(full) != w["raw_sha256"] or sym.size != 8
            or e.relocation_masks(sym, sym.size) or raw != full[:8]):
        raise ValueError("fatal spin target drift")
    add(0x107578, sym.name, src, raw, 0, "raw-target", windows_path+";"+asm)

    # The hardware wrappers differ from the archived Newlib software
    # implementations. Prove them as reconstructions, not upstream files.
    listing = archived_mathfp.LISTING
    target,_ = rebuild_listing_range(listing.read_text(),0x19fddc,0x1a0740)
    if sha(target) != archived_mathfp.LISTING_SHA:
        raise ValueError("mathfp witness drift")
    src = "src/ps2/historical_reference/ee_math_leaves.c"
    obj = build/"ee-math-leaves.o"
    subprocess.run([str(cc),*archived_mathfp.FLAGS,"-c",str(ROOT/src),"-o",str(obj)],check=True)
    for address, name, path, source, size in (
        (0x1a06a0,"sqrtf_candidate",obj,src,8),
        (0x1a06b0,"fabsf_candidate",obj,src,8),
        (0x1a06c0,"numtestf_001a06c0",canonical("src/ps2/numtestf.S"),"src/ps2/numtestf.S",128),
    ):
        elf = ELFFile(path); sym = elf.find_symbol(name); raw = elf.symbol_bytes(sym,sym.size)
        if sym.size != size or elf.relocation_masks(sym,size) or raw != target[address-0x19fddc:address-0x19fddc+size]:
            raise ValueError("mathfp reconstructed leaf drift: "+name)
        add(address,name,source,raw,0,"raw-target",listing.relative_to(ROOT).as_posix())

    # Logging is intentionally disabled in the PS2 port. Verify the no-op
    # separately; replacing the entire historical algorithm is not provenance.
    src = "src/snes9x/historical_reference/spc7110_logging_ps2.cpp"
    obj = build/"spc7110-logging.o"
    subprocess.run([str(snes.CXX),*snes.FLAGS,"-c",str(ROOT/src),"-o",str(obj)],check=True)
    elf = ELFFile(obj); sym = elf.find_symbol("_Z13Do7110Loggingv")
    listing = "analysis/functions/tile_init_and_helpers_00183000.asm"
    target, count = rebuild_listing_range((ROOT/listing).read_text(),0x18339c,0x1833a4)
    raw = elf.symbol_bytes(sym,sym.size)
    if count != 2 or sym.size != 8 or elf.relocation_masks(sym,8) or raw != target:
        raise ValueError("SPC7110 disabled logging leaf drift")
    add(0x18339c,sym.name,src,raw,0,"raw-target",listing)

    # Preserve the two remaining compiler-scheduling mismatches as readable
    # assembly source, separately from C/C++ and historical implementation
    # evidence. Assemble the mnemonic source directly; do not rewrite the
    # compiled object, inject a target word stream, or change canonical owners.
    for stem, address, name, size, relocations, script in (
        ("frontend_display", 0x10038c, "init_display", 548, 47,
         "reconstructed_frontend_display_candidate.ld"),
        ("soundux_samples", 0x176594, "S9xMixSamplesO", 5360, 216,
         "reconstructed_soundux_samples_candidate.ld"),
    ):
        src = f"src/ps2/reconstructed_reference/assembly/{stem}_exact.s"
        obj = build / f"{stem}-mnemonic.o"
        linked = build / f"{stem}-mnemonic.elf"
        if re.search(r"(?m)^\s*\.(?:word|4byte|incbin)\s+", (ROOT/src).read_text().split(".end\t"+name, 1)[0]):
            raise ValueError("raw instruction/data directive in mnemonic body: " + name)
        subprocess.run([str(cc), *MINER_FLAGS, *PROFILES["os"], "-c",
                        str(ROOT/src), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        sym = elf.find_symbol(name)
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != size or len(masks) != relocations or not all(m.known for m in masks):
            raise ValueError("mnemonic source object drift: " + name)
        set_instruction_section_alignment(obj, ".text", 4)
        subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                        str(ROOT/"tools"/script), str(obj), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        fs = final.find_symbol(name)
        raw = final.symbol_bytes(fs, fs.size)
        w = next(w for w in windows if w["address"] == address)
        if (fs.value != address or fs.size != size or w["source_offset"]
                or w["new_bytes"] != w["size"] or len(raw) != w["size"]
                or sha(raw) != w["raw_sha256"]):
            raise ValueError("mnemonic source linked target drift: " + name)
        add(address, name, src, raw, len(masks), "linked-target-mnemonic-assembly",
            windows_path + "#" + w["name"])

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n")
    writer.writeheader(); writer.writerows(sorted(rows,key=lambda r:r["address"]))
    if check:
        if OUT.read_text() != stream.getvalue():
            raise ValueError("reconstructed frontier ledger drift")
    else:
        OUT.write_text(stream.getvalue())
    print(f"Reconstructed frontier: {len(rows)} verified local entries (not historical provenance)")
