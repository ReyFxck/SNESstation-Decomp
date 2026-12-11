"""Contemporary Snes9x peer-port controller callbacks, not PS2 provenance.

Verify the two exact disabled-input bodies independently, then check that
the canonical source retains the archived spelling and the full target
object is unchanged after the C-linkage adaptation.
"""
import hashlib
import json
import re
import shlex
import subprocess
from pathlib import Path

from build_source_tree import compile_one, read_manifest, DEFAULT_CFLAGS, SOURCE_FIXED_FLAGS
from compare_elf_functions import ELFFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "third_party/historical_refs/snes9x-1.42-unix"
ARCHIVES = (ROOT / "third_party/historical_refs/snes9x-1.41-1-unix", ARCHIVE)
CANONICAL = "src/snes9x/native_controllers.cpp"
OBJECT_SHA256 = "693d09d1c5c38c121ff04b7c1f72d4852a4ff2f81c70558eb7785ce35f9f2d48"
CALLBACKS = ((0x104e48, "S9xReadSuperScopePosition"), (0x104e50, "S9xReadMousePosition"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def body(path, name):
    pattern = r"bool8 " + name + r"\s*\([^{}]*\)\s*\{[^{}]*\}"
    hits = re.findall(pattern, path.read_bytes().decode("latin-1"))
    if len(hits) != 1:
        raise ValueError("peer callback source context drift: " + name)
    return hits[0]


def verify_source():
    for archive in ARCHIVES:
        for _, name in CALLBACKS:
            archived = body(archive / "svga.cpp", name)
            if 'extern "C" ' + archived not in (ROOT / CANONICAL).read_text():
                raise ValueError("canonical peer callback spelling drift: " + name)
            # Independent XFree86 port has named parameters but the same return.
            for file in ("svga.cpp", "xf86.cpp"):
                statement = body(archive / file, name).split("{")[1].split("}")[0]
                if statement.strip() != "return (FALSE);":
                    raise ValueError("peer disabled-input body drift: " + name)


def verify(cxx, build):
    verify_source()
    build = build / "controller-peer-sources"
    build.mkdir(parents=True, exist_ok=True)
    windows = json.loads((ROOT / "analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    for archive in ARCHIVES:
        for file in ("svga.cpp", "xf86.cpp"):
            candidate = build / archive.name / file
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.write_text("typedef unsigned char bool8;\ntypedef unsigned int uint32;\n#define FALSE 0\n"
                                 + "\n".join('extern "C" ' + body(archive / file, name) for _, name in CALLBACKS))
            obj = candidate.with_suffix(".o")
            subprocess.run([str(cxx), *SOURCE_FIXED_FLAGS[CANONICAL], "-c", str(candidate), "-o", str(obj)], check=True)
            elf = ELFFile(obj)
            for address, name in CALLBACKS:
                w = next(w for w in windows if w["address"] == address and w["symbol"] == name)
                sym = elf.find_symbol(name)
                raw = elf.symbol_bytes(sym, sym.size)
                if (sym.size != 8 or digest(raw) != w["raw_sha256"]
                        or elf.relocation_masks(sym, sym.size) or w["relocations"]):
                    raise ValueError("peer callback object mismatch: " + name)
    unit = next(u for u in read_manifest(ROOT / "analysis/source_tree/translation_units.tsv") if u.source == CANONICAL)
    _, obj = compile_one(cxx.with_name("ee-gcc"), cxx, shlex.split(DEFAULT_CFLAGS), unit, build / "canonical")
    if digest(obj.read_bytes()) != OBJECT_SHA256:
        raise ValueError("complete canonical controller object drift")
    print("Controller peer sources: 2 callbacks, two ports in two contemporary revisions, 16 exact bytes; entire canonical object unchanged")
