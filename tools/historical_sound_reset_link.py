"""Recompile the archived sound reset/playback partition without local shims."""
import csv
import hashlib
import subprocess

from compare_elf_functions import ELFFile
from historical_dsp1 import target_span
from preserved_snes9x import ROOT, preserved_source

LEDGER = ROOT/"analysis/functions/native_sound_reset_exact_844.tsv"
SOURCE = "src/snes9x/historical_reference/SOUNDUX.CPP"
ARCHIVE = "third_party/historical_refs/snes9x-1.41-1-core/SOUNDUX.CPP"
ADDRESS = 0x177a84
SIZE = 616


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def records():
    with LEDGER.open() as stream:
        rows = [r for r in csv.DictReader(stream,delimiter="\t")
                if r["address"] in ("0x00177a84","0x00177c38")]
    if (len(rows)!=2 or [int(r["size"]) for r in rows]!=[436,180]
            or [int(r["relocations"]) for r in rows]!=[17,14]
            or any(r["proof_level"]!="provider-linked-target" for r in rows)):
        raise ValueError("historical sound composite ledger drift")
    target=target_span(ADDRESS,"v80")
    start=0
    for row in rows:
        size=int(row["size"])
        if sha(target[start:start+size])!=row["target_sha256"]:
            raise ValueError("historical sound target partition drift")
        start+=size
    if len(target)!=SIZE:
        raise ValueError("historical sound frozen extent drift")
    preserved_source("SOUNDUX.CPP")
    return rows


def verify(snes,build):
    rows=records()
    src=preserved_source("SOUNDUX.CPP")
    marker=b"(1.0 / (double) so.playback_rate)"
    if src.count(marker)!=1:
        raise ValueError("historical playback float context drift")
    candidate=build/"soundux-reset-archived.cpp"
    candidate.write_bytes(src.replace(marker,b"(1.0 / (double)(float) so.playback_rate)"))
    obj=candidate.with_suffix(".o")
    layout=snes.BUILD/"ps2-headers"
    includes=(snes.BUILD/"compat",snes.REF/"newlib-1.10.0-bac0006c-headers",
              layout,layout/"unzip",snes.REF/"snes9x-1.41-1-zlib")
    subprocess.run([str(snes.CXX),*[f for f in snes.FLAGS if f!="-fshort-double"],"-DZLIB",
                    *("-I"+str(p) for p in includes),"-c",str(candidate),"-o",str(obj)],check=True)
    elf=ELFFile(obj)
    offset=14312
    for row in rows:
        sym=elf.find_symbol(row["historical_symbol"])
        raw=elf.symbol_bytes(sym,sym.size)
        masks=elf.relocation_masks(sym,sym.size)
        if (sym.value!=offset or sym.size!=int(row["size"])
                or sha(raw)!=row["historical_raw_sha256"]
                or len(masks)!=int(row["relocations"]) or not all(m.known for m in masks)):
            raise ValueError("historical reset/playback source-object drift")
        offset+=sym.size
