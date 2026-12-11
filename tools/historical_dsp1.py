"""Build the archived DSP1 float-storage/math variant and check public targets."""
import hashlib
import re
import struct
import subprocess

from compare_elf_functions import ELFFile
from source_provenance import read
from preserved_snes9x import ROOT, CORE, preserved_source

REF = CORE.parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def target_span(address, group):
    tag = {"v80": "quickwins", "v81": "final20"}[group]
    path = ROOT / f"matching/candidates/hunt1041_{group}_{tag}_exact.S"
    label = f"{group}_{address:08x}"
    body = path.read_text().split(label+":",1)[1].split(".size "+label+",",1)[0]
    return b"".join(struct.pack("<I",int(w,16)) for w in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",body))


def verify(snes, build, add, normalized_target, cc=None):
    preserved_source("DSP1EMU.C")
    cc = cc or snes.CXX.with_name("ee-gcc")
    # Rebuild the actual archived DSP1 translation unit with the PS2's
    # float storage and float math calls, leaving normal literals intact.
    src=snes.CORE/"DSP1EMU.C"
    candidate=ROOT/"src/snes9x/historical_reference/dsp1emu_ps2.c"
    adapted=re.sub(r"\bdouble\b","float",src.read_text(encoding="latin-1"))
    adapted=re.sub(r"\b(sin|cos|tan|atan|sqrt|fabs)\s*\(",lambda m:m[1]+"f(",adapted)
    if candidate.read_text().split("*/\n",1)[1]!=adapted:
        raise SystemExit("DSP1 archived adaptation drift")
    dest=build/"dsp1emu-ps2.o"
    subprocess.run([str(cc),*[f for f in snes.FLAGS if f!="-fshort-double"],
        "-I"+str(REF/"newlib-1.10.0-bac0006c-headers"),"-c",str(candidate),"-o",str(dest)],check=True)
    elf=ELFFile(dest)
    for addr,name,size,count,ledger,key,level in (
        (0x12bf5c,"Atan",208,14,"analysis/functions/native_dsp_profiles_exact_308.tsv","linked_sha256","complete-frozen-linked-target"),
        (0x12c02c,"InitDSP",272,20,"analysis/functions/dsp_table_init_exact_272.tsv","target_sha256","provider-linked-target"),
    ):
        old=next(r for r in read(ROOT/ledger) if int(r["address"],16)==addr)
        sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size)
        if sym.size!=size or len(elf.relocation_masks(sym,size))!=count or old["proof_level"]!=level or snes.normalize(elf,sym,raw)!=old["normalized_sha256"]:
            raise SystemExit("DSP1 previously linked witness drift: "+name)
        add(addr,name,src,candidate,raw,"prior-linked-proof",ledger,old[key])
    for addr,name,size,count,version,tag in (
        (0x12c558,"DSPOp02",1664,201,81,"final20"),
        (0x12cbd8,"GetRXYPos",576,73,80,"quickwins"),
        (0x12d05c,"DSPOp06",728,65,80,"quickwins"),
    ):
        suffix="final20" if version==81 else "quickwins-23"
        ledger=f"analysis/matching/hunt1041-v{version}-validated-{suffix}.tsv"
        old=next(r for r in read(ROOT/ledger) if int(r["address"],16)==addr)
        target=target_span(addr,f"v{version}")
        sym=elf.find_symbol(name)
        if len(target)!=size or sha(target)!=old["target_span_sha256"] or old["result"]!="MATCH" or old["raw_equal"]!="True" or old["differing_bytes"]!="0" or len(elf.relocation_masks(sym,size))!=count:
            raise SystemExit("DSP1 frozen target extent drift: "+name)
        raw=normalized_target(elf,name,target)
        add(addr,name,src,candidate,raw,"normalized-target",ledger,sha(target))
