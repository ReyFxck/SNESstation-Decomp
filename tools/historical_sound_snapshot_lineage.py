"""Prove archived mixer, playback and snapshot bodies with explicit port deltas."""
import hashlib
import re
import subprocess

from compare_elf_functions import ELFFile
from build_source_tree import set_instruction_section_alignment
from preserved_snes9x import CORE, ROOT, preserved_source

def body(text, name):
    match = re.search(r'^(?:void|bool8) ' + name + r'\s*\([^\n]*\)\s*\{', text, re.M)
    end = re.search(r'^}', text[match.end():], re.M)
    return text[match.start():match.end() + end.end()]

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("historical patch context drift: " + old)
    return text.replace(old, new)

def regenerate(unit, local):
    source = "SNAPSHOT.CPP" if unit == "snapshot_zsnes" else "SOUNDUX.CPP"
    upstream = preserved_source(source).decode("latin-1")
    names = {"soundux_mix": ("MixStereo", "MixMono"),
             "soundux_play": ("S9xPlaySample",),
             "snapshot_zsnes": ("S9xUnfreezeZSNES",)}[unit]
    for name in names:
        original = body(upstream, name)
        patched = original
        if name == "MixStereo":
            patched = replace_once(patched, "    int wave[SOUND_BUFFER_SIZE];",
                                   "    static int wave[SOUND_BUFFER_SIZE];")
        if name in ("MixStereo", "MixMono"):
            patched = replace_once(patched, "(double) freq0 * 0.985",
                                   "(double) (float) freq0 * 0.985")
        if name == "S9xUnfreezeZSNES":
            for old, new in (
                ("FILE *fs;", "int fs;"),
                ('fopen (filename, "rb")', "fioOpen (filename, 1)"),
                ("fread (t, 64, 1, fs)", "fioRead (fs, t, 64)"),
            ):
                patched = replace_once(patched, old, new)
            patched, count = re.subn(r'fread\s*\(([^,\n]+),\s*1,\s*([^,\n]+),\s*fs\)',
                                     r'fioRead (fs, \1, \2)', patched)
            if count != 22 or patched.count("fseek (fs, 64 * 1024, SEEK_CUR)") != 2:
                raise ValueError("snapshot fileIO patch count drift")
            patched = patched.replace("fseek (fs, 64 * 1024, SEEK_CUR)",
                                      "fioLseek (fs, 64 * 1024, SEEK_CUR)")
        existing = body(local, name)
        if patched != existing:
            raise ValueError("historical body or comment drift: " + name)
        local = local.replace(existing, patched, 1)
    return local

def verify(snes, build, windows, add):
    build = build / "sound-snapshot-lineage"
    build.mkdir(parents=True, exist_ok=True)
    layout = snes.BUILD / "ps2-headers"
    includes = (snes.BUILD / "compat", snes.REF / "newlib-1.10.0-bac0006c-headers",
                layout, layout / "unzip", snes.REF / "snes9x-1.41-1-zlib")
    normal = [f for f in snes.FLAGS if f != "-fshort-double"]

    def compile_link(source, stem, flags):
        obj = build / (stem + ".o")
        subprocess.run([str(snes.CXX), *flags, "-DZLIB",
                        *("-I" + str(p) for p in includes), "-x", "c++",
                        "-c", str(source), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        set_instruction_section_alignment(obj, ".text", 4)
        linked = obj.with_suffix(".elf")
        subprocess.run([str(snes.CXX.with_name("ee-ld")), "-EL", "-T",
                        str(ROOT / ("tools/reconstructed_" + stem + ".ld")),
                        str(obj), "-o", str(linked)], check=True)
        return elf, ELFFile(linked)

    def window(address, raw):
        w = next(w for w in windows if w["address"] == address)
        digest = hashlib.sha256(raw).hexdigest()
        if w["source_offset"] or w["new_bytes"] != w["size"] or len(raw) != w["size"] or digest != w["raw_sha256"]:
            raise ValueError("historical linked window drift: " + hex(address))
        return "analysis/link_identity/code_windows.json#" + w["name"], digest

    for stem, upstream, flags, entries in (
        ("soundux_mix", "SOUNDUX.CPP", normal, (
            (0x175300, "_Z9MixStereoi", 2484, 47),
            (0x175cb4, "_Z7MixMonoi", 2244, 35))),
        ("snapshot_zsnes", "SNAPSHOT.CPP", snes.FLAGS, (
            (0x1728d4, "_Z16S9xUnfreezeZSNESPKc", 4944, 204),)),
        ("soundux_play", "SOUNDUX.CPP", normal, (
            (0x177e6c, "_Z13S9xPlaySamplei", 656, 17),)),
    ):
        local = ROOT / ("src/snes9x/historical_reference/" + stem + "_ps2.cpp")
        candidate = build / local.name
        candidate.write_text(regenerate(stem, local.read_text()))
        if candidate.read_bytes() != local.read_bytes():
            raise ValueError("historical partition differs from src: " + stem)
        elf, final = compile_link(candidate, stem, flags)
        for address, name, size, count in entries:
            sym = elf.find_symbol(name)
            fs = final.find_symbol(name)
            masks = elf.relocation_masks(sym, sym.size)
            if sym.size != size or fs.size != size or fs.value != address or len(masks) != count or not all(m.known for m in masks):
                raise ValueError("historical partition geometry drift: " + name)
            raw = final.symbol_bytes(fs, size)
            if stem == "soundux_play":
                # The frozen audit groups playback with a 27,432-byte SPC700
                # prefix. Regenerate the second source from the pinned archive.
                spc = build / "SPC700.CPP"
                spc.write_bytes(preserved_source("SPC700.CPP"))
                se, sf = compile_link(spc, "spc700_prefix", snes.FLAGS)
                first = se.find_symbol("_Z4STOPPc")
                extent = 27432
                if first.value != 0 or se.find_symbol("_Z5Apu9Fv").value + 16 != extent:
                    raise ValueError("SPC700 prefix boundary drift")
                relocations = [m for s in se.symbols if s.section_index == first.section_index
                               and s.size and 0 <= s.value < extent
                               for m in se.relocation_masks(s, min(s.size, extent - s.value))]
                section = next(s for s in sf.sections if s.name == ".text")
                if len(relocations) != 2411 or not all(m.known for m in relocations) or section.address != address + size or section.size < extent:
                    raise ValueError("SPC700 prefix link drift")
                raw += sf.data[section.offset:section.offset + extent]
                name += "+SPC700-prefix"
            witness, digest = window(address, raw)
            if stem == "soundux_play":
                witness += ";" + (CORE / "SPC700.CPP").relative_to(ROOT).as_posix()
            add(address, name, CORE / upstream, candidate, raw, "linked-target", witness, digest)
            print(f"Historical lineage: {name}: {len(raw)} linked bytes", flush=True)
