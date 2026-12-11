#!/usr/bin/env python3
"""Verify remaining named partitions and inline implementations against frozen evidence.

This gate uses independent pinned source builds and previously recorded complete
object/target hashes. A partition is not claimed to be an independent function.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path
from compare_elf_functions import ELFFile, Symbol
from source_provenance import verify_archives, read

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/"third_party/historical_refs"
OUT=ROOT/"analysis/functions/archived_final_frontier_audit.tsv"
BUILD=ROOT/"build/archived-final-frontier"
FIELDS=("address","symbol","size","source","source_sha256","implementation_sha256","proof","raw_sha256","target_sha256","witness")

def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"tools"/(name+".py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");args=p.parse_args()
    verify_archives()
    BUILD.mkdir(parents=True,exist_ok=True)
    snes=load("run-archived-snes9x-proof")
    snes.prepare()
    import hunt1041_v52_closure as v52
    import hunt1041_v72_promote_v53 as v72
    variant=snes.BUILD/"ps2-variant"
    if variant.exists():shutil.rmtree(variant)
    shutil.copytree(snes.BUILD/"ps2-headers",variant);v52.patch_sources(variant)
    windows=json.loads((ROOT/"analysis/link_identity/code_windows.json").read_text())["result"]["selected_sources"]
    rows=[];objects={}
    def obj(unit,heads="pristine",profile="short-zlib"):
        key=(unit,heads,profile)
        if key not in objects:
            _,path=snes.compile_one(key)
            if path is None:raise SystemExit("compile failed: "+str(key))
            objects[key]=ELFFile(path)
        return objects[key]
    def add(a,name,source,candidate,raw,proof,witness,target=""):
        rows.append(dict(address=f"0x{a:08x}",symbol=name,size=str(len(raw)),source=source.relative_to(ROOT).as_posix(),
            source_sha256=sha(source.read_bytes()),implementation_sha256=sha(candidate.read_bytes()),proof=proof,
            raw_sha256=sha(raw),target_sha256=target,witness=witness))
    def section_proof(elf,window):
        sec=next(s for s in elf.sections if s.name==window["section"])
        raw=elf.data[sec.offset:sec.offset+sec.size]
        masks=elf.relocation_masks(Symbol("",0,sec.size,sec.index,2),sec.size)
        if len(raw)!=window["size"] or sha(raw)!=window["raw_sha256"] or len(masks)!=window["relocations"] or not all(m.known for m in masks):
            raise SystemExit("complete section proof drift: "+window["name"])
        return raw
    def partition(elf,wname,unit,heads,entries):
        w=next(w for w in windows if w["name"]==wname)
        full=section_proof(elf,w)
        source=snes.CORE/unit;candidate=snes.BUILD/heads/unit
        for address,name,size in entries:
            off=address-w["address"]
            if off<0 or off+size>len(full):raise SystemExit("partition escapes full section")
            add(address,name,source,candidate,full[off:off+size],"frozen-object","analysis/link_identity/code_windows.json#"+wname)
    partition(obj("CPUOPS.CPP"),"cpuops","CPUOPS.CPP","pristine",[(0x11c050,"_Z6OpD6M0v+176",60)])
    partition(obj("fxinst.cpp"),"fxinst","fxinst.cpp","pristine",[(0x13e014,"_Z10fx_from_r6v+24",16),(0x13e024,"_Z10fx_from_r6v+40",112),(0x13e3a8,"_Z11fx_from_r12v+28",124),(0x13fc10,"_Z9fx_xor_i4v+72",16),(0x140040,"_Z10fx_xor_i14v+24",88),(0x140c30,"_Z9fx_iwt_r0v+80",36)])
    partition(obj("GFX.CPP","ps2-variant"),"gfx","GFX.CPP","ps2-variant",[(0x1434ac,"S9xEndScreenRefresh+S9xSetInfoString",480),(0x143780,"_Z11S9xSetupOBJv+244",88),(0x145240,"_Z19DrawBackgroundMode5jjhh+1896",112)])
    partition(obj("DMA.CPP","ps2-headers"),"dma","DMA.CPP","ps2-headers",[(0x12a400,"S9xDoDMA+2316",4072)])
    # A slice of a symbol, previously recorded with exact raw bytes.
    w=next(w for w in windows if w["address"]==0x17ec24 and w["symbol"]=="_Z5Apu9Fv")
    elf=obj("SPC700.CPP");sym=elf.find_symbol(w["symbol"]);off=w["source_offset"]
    raw=elf.symbol_bytes(sym,sym.size)[off:off+w["size"]]
    if sha(raw)!=w["raw_sha256"]:raise SystemExit("SPC700 slice drift")
    add(w["address"],sym.name+"+16",snes.CORE/"SPC700.CPP",snes.CORE/"SPC700.CPP",raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # Inline functions have a single original implementation header but may
    # appear in multiple translation units. Match their full frozen hashes.
    for address,unit,heads,header,ledger in (
        (0x1291e4,"CPUOPS.CPP","pristine","cpuexec.h","native_cpu_opcodes_exact_77476.tsv"),
        (0x12ba5c,"DMA.CPP","ps2-headers","ppu.h","native_dma_exact_7668.tsv"),
        (0x12bd48,"DMA.CPP","ps2-headers","ppu.h","native_dma_exact_7668.tsv"),
        (0x15d3ec,"ppu.cpp","ps2-headers","ppu.h","native_ppu_registers_exact_13580.tsv"),
        (0x15d6d8,"ppu.cpp","ps2-headers","ppu.h","native_ppu_registers_exact_13580.tsv"),
        (0x16f0a0,"SA1CPU.CPP","pristine","sa1.h","native_sa1_opcodes_exact_67008.tsv"),
        (0x16fcd4,"seta010.cpp","pristine","seta010.cpp","seta_helpers_exact_440.tsv"),
    ):
        old=next(r for r in read(ROOT/"analysis/functions"/ledger) if int(r["address"],16)==address)
        elf=obj(unit,heads);sym=elf.find_symbol(old["symbol"]);raw=elf.symbol_bytes(sym,sym.size)
        masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=int(old["size"]) or sha(raw)!=old["historical_raw_sha256"] or not all(m.known for m in masks):
            raise SystemExit(f"inline hash drift {address:#x}")
        if old.get("relocations") and len(masks)!=int(old["relocations"]):raise SystemExit("inline relocation drift")
        add(address,sym.name,snes.CORE/header,snes.BUILD/heads/header,raw,"frozen-object","analysis/functions/"+ledger)
    # V72's archived source recipe generates original OBC1 and ZIP inputs.
    layout=v72.BUILD/"historical/snes9x-target-layout";compat=v72.BUILD/"compat"
    if layout.exists():shutil.rmtree(layout)
    shutil.copytree(snes.CORE,layout);v72.patch_base_layout(layout);v72.patch_v53_sources(layout)
    compat.mkdir(parents=True,exist_ok=True);v72.write_compat_headers(compat)
    for unit,wname in (("LOADZIP.CPP","loadzip"),("obc1.cpp","obc1")):
        flags=[*v72.v47.COMMON_FLAGS,"-Os",*v72.v47.SNES_DEFINES,"-DZLIB"]
        dest=BUILD/(unit+".o")
        subprocess.run([str(snes.CXX),*flags,*("-I"+str(i) for i in (compat,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")),"-x","c++","-c",str((layout/unit).relative_to(ROOT)),"-o",str(dest)],check=True,cwd=ROOT)
        elf=ELFFile(dest);w=next(w for w in windows if w["name"]==wname);full=section_proof(elf,w)
        if wname=="loadzip":
            add(0x15068c,"_Z7LoadZipPKcPiS1_",snes.CORE/unit,layout/unit,full,"frozen-object","analysis/link_identity/code_windows.json#"+wname)
        else:
            for old in read(ROOT/"analysis/functions/otherchips_exact_1616.tsv"):
                a=int(old["address"],16)
                if not 0x158b5c<=a<0x159000:continue
                sym=elf.find_symbol(old["symbol"]);raw=elf.symbol_bytes(sym,sym.size)
                if sha(raw)!=old["raw_sha256"] or sym.size!=int(old["size"]):raise SystemExit("OBC1 symbol drift")
                add(a,sym.name,snes.CORE/unit,layout/unit,raw,"frozen-object","analysis/functions/otherchips_exact_1616.tsv")
    # Direct, provider-linked decoder bytes independently checked by its gate.
    zlib=load("run-zlib-decoder-source-recovery");zlib.main()
    raw=(zlib.BUILD/"decoder.text.bin").read_bytes()
    for address,size in ((0x195b3c,4),(0x195b40,0x440)):
        part=raw[address-zlib.BASE:address-zlib.BASE+size]
        src=zlib.SRC/"inffast.c"
        add(address,"inflate_fast",src,src,part,"linked-target","analysis/matching/hunt1041-v48-validated-25.tsv",sha(part))
    # Pinned original multitap module entire text (recompiled by preceding gate).
    mtap=load("run-archived-libc-mtap-proof")
    subprocess.run([sys.executable,str(ROOT/"tools/run-archived-libc-mtap-proof.py"),"--check"],check=True)
    elf=ELFFile(mtap.BUILD/"libmtap.o");w=next(w for w in windows if w["name"]=="libmtap")
    text=section_proof(elf,w)
    sym=next(s for s in elf.symbols if s.info&15==2 and s.value==0 and s.size)
    src=mtap.SDK/"ee/rpc/multitap/src/libmtap.c"
    add(0x108a9c,sym.name,src,src,text[:sym.size],"frozen-object","analysis/link_identity/code_windows.json#libmtap")
    # Original libgs implementation from the pinned PS2DEV commit.
    from hunt1000plus_v46_closure import COMMON_FLAGS, PS2_DEFINES
    sdk=REF/"ps2dev-bac0006c-abi/ps2sdk"
    src=sdk/"ee/libgs/src/libgs.c";dest=BUILD/"libgs.o"
    subprocess.run([str(mtap.CC),*COMMON_FLAGS,*PS2_DEFINES,"-I"+str(sdk/"ee/libgs/include"),"-O2","-c",str(src),"-o",str(dest)],check=True)
    elf=ELFFile(dest);w=next(w for w in windows if w["address"]==0x1056c0 and w["symbol"]=="GsDrawSync")
    sym=elf.find_symbol(w["symbol"]);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
    if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
        raise SystemExit("GsDrawSync object proof drift")
    add(w["address"],sym.name,src,src,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # Original libgcc source is validated against the pinned bootstrap input.
    gcc=load("run-archived-gcc-runtime-proof")
    wanted={"gcc-unwind-dw2-fde.o"}
    for src,path,profile in gcc.objects():
        if path.name not in wanted:continue
        elf=ELFFile(path);w=next(w for w in windows if w["address"]==0x1a6240 and w["symbol"]=="get_cie_encoding")
        sym=elf.find_symbol(w["symbol"]);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
            raise SystemExit("libgcc object proof drift")
        add(w["address"],sym.name,src,src,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
        wanted.remove(path.name)
    if wanted:raise SystemExit("missing pinned GCC member")
    # The previous runtime gate materializes the hash-pinned include closure.
    import runtime_members as rm
    runtime=ROOT/"build/runtime-archived-proof"
    if not (runtime/"inputs").is_dir():
        subprocess.run([sys.executable,str(ROOT/"tools/run-archived-runtime-proof.py"),"--check"],check=True)
    inc=[f"-I{runtime}/inputs/{rev}/{rel}" for rev,rel in rm.INCLUDE_DIRS]
    inc+=["-I"+subprocess.check_output([mtap.CC,"-print-file-name=include"],text=True).strip()]
    src=REF/"ps2sdk-a80df908-runtime/ee/kernel/src/loadfile.c"
    for addr,name in ((0x19f7e8,"_SifLoadModule"),(0x19f8f4,"_SifLoadModuleBuffer")):
        dest=BUILD/(name+".o")
        subprocess.run([str(mtap.CC),*rm.FLAGS,*inc,"-DF_"+name,"-c",str(src),"-o",str(dest)],check=True)
        elf=ELFFile(dest);w=next(w for w in windows if w["address"]==addr and w["symbol"]==name)
        sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
            raise SystemExit("loadfile object proof drift")
        add(addr,name,src,src,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # V48's packed unaligned memory access is a real implementation variant
    # in getset.h, not an unchanged original function.
    layout=BUILD/"v48";compat=BUILD/"v48compat"
    if layout.exists():shutil.rmtree(layout)
    shutil.copytree(snes.BUILD/"ps2-headers",layout)
    shutil.copyfile(snes.CORE/"snes9x.h",layout/"snes9x.h")
    compat.mkdir(exist_ok=True);(compat/"memory.h").write_text("#include <string.h>\n")
    dest=BUILD/"v48-memmap.o"
    subprocess.run([str(snes.CXX),*v72.v47.COMMON_FLAGS,"-Os",*v72.v47.SNES_DEFINES,"-DFAST_LSB_WORD_ACCESS",*("-I"+str(i) for i in (compat,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")),"-x","c++","-c",str(layout/"MEMMAP.CPP"),"-o",str(dest)],check=True)
    elf=ELFFile(dest);w=next(w for w in windows if w["address"]==0x1abc28 and w["symbol"]=="_Z10S9xGetWordj")
    sym=elf.find_symbol(w["symbol"]);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
    if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
        raise SystemExit("V48 getset object proof drift")
    add(w["address"],sym.name,snes.CORE/"getset.h",layout/"getset.h",raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # Apply the two documented port deltas directly to the pristine PGEN
    # translation unit, rather than compiling the earlier isolated model.
    rpc=load("run-archived-rpc-frontier-proof")
    if not (rpc.BUILD/"compat").is_dir():
        subprocess.run([sys.executable,str(ROOT/"tools/run-archived-rpc-frontier-proof.py"),"--check"],check=True)
    src=REF/"pgen-403f1710-build-runtime/lib/amigamod_rpc.c"
    text=src.read_text(encoding="latin-1")
    for old,new in (("memcpy((char *)sbuff, hi, 16);","*(u128 *)sbuff = *(u128 *)hi;"),
                    ("    if (SifInitIopHeap() != 0)\n        return -1;\n","")):
        if text.count(old)!=1:raise SystemExit("amiga RPC patch context drift")
        text=text.replace(old,new)
    candidate=BUILD/"amigamod_rpc.c";candidate.write_text(text,encoding="latin-1")
    dest=BUILD/"amigamod_rpc.o"
    subprocess.run([str(mtap.CC),*COMMON_FLAGS,"-Os",*PS2_DEFINES,*("-I"+str(i) for i in (rpc.BUILD/"compat",src.parent,ROOT/"include",ROOT/"include/ee_stage1_compat")),"-c",str(candidate),"-o",str(dest)],check=True)
    elf=ELFFile(dest)
    for addr,name in ((0x107b7c,"amigaModInit"),(0x107c64,"amigaModLoad")):
        w=next(w for w in windows if w["address"]==addr and w["symbol"]==name)
        sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
            raise SystemExit("amiga RPC object proof drift")
        add(addr,name,src,candidate,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # V73 file I/O adaptation and V78 C4 wave profile are generated directly
    # from the original upstream sources, not from isolated native models.
    import hunt1041_v73_historical_io as v73
    import hunt1041_v77_c4draw as v77
    import hunt1041_v78_c4bit as v78
    from build_ee_gcc_regalloc_profile import build_profile
    for address,unit,ledger,normal in ((0x114544,"cheats2.cpp","cheats2_exact_1768.tsv",False),
                    (0x10d2a8,"c4emu.cpp","native_c4_wave_exact_584.tsv",True)):
        base=BUILD/unit.replace(".cpp","");base.mkdir(exist_ok=True)
        layout=base/"snes9x"
        if layout.exists():shutil.rmtree(layout)
        shutil.copytree(snes.CORE,layout)
        if normal:
            v77.patch_memmap(layout/"MEMMAP.H");v77.patch_c4emu(layout/unit);v78.patch_c4bit(layout/unit)
            (base/"memory.h").write_text(v77.COMPAT_MEMORY)
            extra=["-B"+str(build_profile(snes.CXX))+"/","-fno-builtin"]
        else:
            v73.patch_cheats2(layout/unit)
            (base/"memory.h").write_text("#include <string.h>\n")
            extra=[]
        flags=[f for f in v72.v47.COMMON_FLAGS if not normal or f!="-fshort-double"]+["-Os",*v72.v47.SNES_DEFINES]
        dest=base/"source.o"
        subprocess.run([str(snes.CXX),*extra,*flags,*("-I"+str(i) for i in (base,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")),"-x","c++","-c",str(layout/unit),"-o",str(dest)],check=True)
        elf=ELFFile(dest);old=next(r for r in read(ROOT/"analysis/functions"/ledger) if int(r["address"],16)==address)
        sym=elf.find_symbol(old["symbol"]);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=int(old["size"]) or sha(raw)!=(old.get("historical_raw_sha256") or old["raw_sha256"]) or len(masks)!=int(old["relocations"]) or not all(m.known for m in masks):
            raise SystemExit("historical variant symbol drift")
        add(address,sym.name,snes.CORE/unit,layout/unit,raw,"frozen-object","analysis/functions/"+ledger)
    # S-DD1 file I/O adaptation. Save uses a distinct 32-bit-long -Os profile.
    base=BUILD/"sdd1";base.mkdir(exist_ok=True);layout=base/"snes9x"
    if layout.exists():shutil.rmtree(layout)
    shutil.copytree(snes.CORE,layout);(base/"memory.h").write_text("#include <string.h>\n")
    src=snes.CORE/"SDD1.CPP";candidate=layout/"SDD1.CPP"
    text=src.read_text(encoding="latin-1")
    changes=(("void S9xSDD1SaveLoggedData ()",
              'extern "C" int fioOpen(const char *, int);\nextern "C" int fioClose(int);\nextern "C" int fioRead(int, void *, int);\nextern "C" int fioWrite(int, const void *, int);\nvoid S9xSDD1SaveLoggedData ()',1),
             ('FILE *fs = fopen (S9xGetFilename (".dat"), "wb");','int fs = fioOpen (S9xGetFilename (".dat"), 0x202);',1),
             ('FILE *fs = fopen (S9xGetFilename (".dat"), "rb");','int fs = fioOpen (S9xGetFilename (".dat"), 1);',1),
             ("if (fs)","if (fs >= 0)",2),
             ("fwrite (Memory.SDD1LoggedData, 8,\n\t\t    Memory.SDD1LoggedDataCount, fs);","fioWrite (fs, Memory.SDD1LoggedData, Memory.SDD1LoggedDataCount << 3);",1),
             ("fread (Memory.SDD1LoggedData, 8, \n\t\t       MEMMAP_MAX_SDD1_LOGGED_ENTRIES, fs);","fioRead (fs, Memory.SDD1LoggedData, 0x10000);",1),
             ("fclose (fs);","fioClose (fs);",2))
    for old,new,count in changes:
        if text.count(old)!=count:raise SystemExit("SDD1 FIO patch context drift")
        text=text.replace(old,new)
    candidate.write_text(text,encoding="latin-1");dest=base/"load.o"
    subprocess.run([str(snes.CXX),*v72.v47.COMMON_FLAGS,"-O2",*v72.v47.SNES_DEFINES,*("-I"+str(i) for i in (base,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")),"-x","c++","-c",str(candidate),"-o",str(dest)],check=True)
    old=next(r for r in read(ROOT/"analysis/functions/sdd1_logs_exact_324.tsv") if r["address"]=="0x0016fbb4")
    elf=ELFFile(dest);sym=elf.find_symbol(old["symbol"]);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
    if sym.size!=int(old["size"]) or sha(raw)!=old["raw_sha256"] or len(masks)!=int(old["relocations"]) or not all(m.known for m in masks):
        raise SystemExit("SDD1 load proof drift")
    add(0x16fbb4,sym.name,src,candidate,raw,"frozen-object","analysis/functions/sdd1_logs_exact_324.tsv")
    # The same pinned adaptation now reproduces the save routine, using -Os
    # and the historical compiler's default 32-bit long.
    dest=base/"save.o"
    subprocess.run([str(snes.CXX),*[f for f in v72.v47.COMMON_FLAGS if f!="-mlong64"],"-Os",*v72.v47.SNES_DEFINES, *("-I"+str(i) for i in (base,REF/"newlib-1.10.0-bac0006c-headers",layout,REF/"snes9x-1.41-1-unzip",REF/"snes9x-1.41-1-zlib")),"-x","c++","-c",str(candidate),"-o",str(dest)],check=True)
    def normalized_target(elf, name, target):
        sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size)
        masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=len(target) or not all(m.known for m in masks):
            raise SystemExit("extent/relocation drift: "+name)
        ignore=bytearray(len(target))
        for mask in masks:
            for i,v in enumerate(mask.mask_bytes):ignore[mask.start+i]|=v
        if any((a^b)&(255^m) for a,b,m in zip(raw,target,ignore)):
            raise SystemExit("target instruction drift: "+name)
        return raw
    addr,size,name=0x16fb04,176,"_Z21S9xSDD1SaveLoggedDatav"
    gcc.BASE,gcc.END=addr,addr+size
    words=gcc.target_map()
    target=b"".join(words[a] for a in range(addr,addr+size,4))
    raw=normalized_target(ELFFile(dest),name,target)
    add(addr,name,src,candidate,raw,"normalized-target","analysis/functions/progress12_targets.asm",sha(target))
    # Snes9x 1.42's ZIP mirror contains byte-identical implementation and
    # header files to the preserved 1.41-1 source. The divergent routines
    # require the default 32-bit long profile, not the -mlong64 profile.
    unzip=load("run-pgen-unzip-source-recovery")
    gcc.BASE,gcc.END=0x18c124,0x18ea58
    words=gcc.target_map()
    source_dir=REF/"snes9x-1.41-1-unzip"
    for stem,targets in (("explode",((0x18c1f8,"explode_lit8",1596),(0x18c834,"explode_lit4",1596),
                      (0x18ce70,"explode_nolit8",1364),(0x18d3c4,"explode_nolit4",1364))),
                      ("unreduce",((0x18e4c0,"unReduce",1132),))):
        src=source_dir/(stem+".c");dest=BUILD/(stem+"-long32.o")
        flags=[f for f in unzip.FLAGS if f!="-mlong64"]
        subprocess.run([str(mtap.CC),*flags,"-I",str(unzip.ABI),"-I",str(source_dir),"-I",str(unzip.GZIO),"-c",str(src),"-o",str(dest)],check=True)
        elf=ELFFile(dest)
        for addr,name,size in targets:
            sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
            if sym.size!=size or not all(m.known for m in masks):raise SystemExit("ZIP long32 extent/relocation drift")
            target=b"".join(words[a] for a in range(addr,addr+size,4))
            ignore=bytearray(size)
            for m in masks:
                for i,v in enumerate(m.mask_bytes):ignore[m.start+i]|=v
            if any((a^b)&(255^m) for a,b,m in zip(raw,target,ignore)):raise SystemExit("ZIP long32 instruction drift")
            add(addr,name,src,src,raw,"normalized-target","public-listings+hash-pinned-residuals",sha(target))
    # GFX: the pristine implementation reproduces the symbol in the full
    # frozen PS2 variant text section, with identical relocation masks.
    w=next(w for w in windows if w["name"]=="gfx")
    port=obj("GFX.CPP","ps2-variant");full=section_proof(port,w)
    name="S9xStartScreenRefresh";ps=port.find_symbol(name)
    addr=0x14311c
    if ps.value!=addr-w["address"] or ps.size!=628:
        raise SystemExit("screen refresh symbol boundary drift")
    pristine=obj("GFX.CPP","pristine","normal-stdio");sym=pristine.find_symbol(name)
    raw=pristine.symbol_bytes(sym,sym.size)
    masks=pristine.relocation_masks(sym,sym.size)
    if raw!=full[ps.value:ps.value+ps.size] or masks!=port.relocation_masks(ps,ps.size) or not all(m.known for m in masks):
        raise SystemExit("screen refresh pristine/port object drift")
    add(addr,name,snes.CORE/"GFX.CPP",snes.BUILD/"pristine/GFX.CPP",raw,"frozen-object","analysis/link_identity/code_windows.json#gfx")
    # FreezeBlock: compare the unmodified original implementation against all
    # thirty instructions in the public target listing, not an inferred name.
    addr,size,name=0x172174,120,"_Z11FreezeBlockPvPcPhi"
    elf=obj("SNAPSHOT.CPP","pristine","normal-zlib")
    sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size)
    masks=elf.relocation_masks(sym,sym.size)
    gcc.BASE,gcc.END=addr,addr+size
    words=gcc.target_map()
    target=b"".join(words[a] for a in range(addr,addr+size,4))
    if sym.size!=size or not all(m.known for m in masks):
        raise SystemExit("FreezeBlock extent/relocation drift")
    ignore=bytearray(size)
    for mask in masks:
        for i,v in enumerate(mask.mask_bytes):ignore[mask.start+i]|=v
    if any((a^b)&(255^m) for a,b,m in zip(raw,target,ignore)):
        raise SystemExit("FreezeBlock target instruction drift")
    add(addr,name,snes.CORE/"SNAPSHOT.CPP",snes.BUILD/"pristine/SNAPSHOT.CPP",raw,"normalized-target","analysis/functions/progress12_targets.asm",sha(target))
    # The final libgcc division helper has a four-byte zero alignment gap.
    # The pinned bootstrap archive regenerates the member from libgcc2.c.
    addr,size,name=0x1a7788,1700,"__udivmoddi4"
    src=gcc.SRC/"gcc/libgcc2.c"
    member=gcc.BUILD/"gcc-_moddi3.o"
    elf=ELFFile(member);sym=elf.find_symbol(name)
    raw=elf.symbol_bytes(sym,sym.size)
    masks=elf.relocation_masks(sym,sym.size)
    gcc.BASE,gcc.END=0x1a7630,addr+size+4
    words=gcc.target_map()
    target=b"".join(words[a] for a in range(addr,addr+size+4,4))
    if sym.size!=size or len(masks)!=6 or not all(m.known for m in masks) or target[size:]!=bytes(4):
        raise SystemExit("division helper extent/zero alignment drift")
    ignore=bytearray(size)
    for mask in masks:
        for i,v in enumerate(mask.mask_bytes):ignore[mask.start+i]|=v
    if any((a^b)&(255^m) for a,b,m in zip(raw,target[:size],ignore)):
        raise SystemExit("division helper instruction drift")
    add(addr,name,src,src,raw+bytes(4),"normalized-target","analysis/link_identity/code_windows.json#stage3p_tail_gap_001a7630",sha(target))
    # Unchanged PGEN CDVD source: long32 restores the file-search code.
    from objdump_listing_to_binary import rebuild_listing_range
    src=REF/"pgen-f7226813/cdvd_rpc.c";dest=BUILD/"cdvd-long32.o"
    flags=("-G0","-EL","-pipe","-w","-fomit-frame-pointer","-fstrict-aliasing","-fno-common","-fshort-double","-mhard-float","-mno-abicalls","-march=r5900","-mtune=r5900","-Os","-DPS2_EE","-D_EE","-DLSB_FIRST","-DALIGN_DWORD","-DCODE_PLATFORM=3")
    subprocess.run([str(mtap.CC),*flags,*("-I"+str(i) for i in (rpc.BUILD/"compat",ROOT/"include",ROOT/"include/ee_stage1_compat")),"-c",str(src),"-o",str(dest)],check=True)
    addr,size,name=0x19bf70,352,"CDVD_FindFile"
    listing=ROOT/"analysis/functions/cdvd_rpc_0019be70.asm"
    target,_=rebuild_listing_range(listing.read_text(),addr,addr+size)
    if sha(target)!="6bfaacdc3e6cfd6ac6d1e3abe2c4c0dd1c5180e3fefccf4ab3e736d391d37c1e":
        raise SystemExit("CDVD target listing drift")
    raw=normalized_target(ELFFile(dest),name,target)
    add(addr,name,src,src,raw,"normalized-target",listing.relative_to(ROOT).as_posix(),sha(target))
    # The original Snes9x clip and memory functions use the same long32 profile.
    layout=snes.BUILD/"pristine"
    flags=[f for f in snes.FLAGS if f!="-mlong64"]+["-DZLIB"]
    inc=["-I"+str(i) for i in (snes.BUILD/"compat",REF/"newlib-1.10.0-bac0006c-headers",layout,layout/"unzip",REF/"snes9x-1.41-1-zlib")]
    for unit,name,addr,size,count in (("CLIP.CPP","_Z18ComputeClipWindowsv",0x114818,4572,39),
                                      ("MEMMAP.CPP","_ZN7CMemory4SafeEPKc",0x150f54,288,21)):
        src=snes.CORE/unit;dest=BUILD/(unit+"-long32.o")
        subprocess.run([str(snes.CXX),*flags,*inc,"-x","c++","-c",str(layout/unit),"-o",str(dest)],check=True)
        elf=ELFFile(dest);sym=elf.find_symbol(name);raw=elf.symbol_bytes(sym,sym.size)
        masks=elf.relocation_masks(sym,sym.size)
        if sym.size!=size or len(masks)!=count or not all(m.known for m in masks):
            raise SystemExit("long32 Snes9x extent/relocation drift")
        if unit=="CLIP.CPP":
            ledger="analysis/functions/native_clip_exact_4652.tsv"
            old=next(r for r in read(ROOT/ledger) if int(r["address"],16)==addr)
            if snes.normalize(elf,sym,raw)!=old["normalized_sha256"] or int(old["size"])!=size or old["proof_level"]!="complete-frozen-linked-target":
                raise SystemExit("clip linked witness drift")
            add(addr,name,src,src,raw,"prior-linked-proof",ledger,old["linked_sha256"])
        else:
            from build_source_tree import SOURCE_FIXED_FLAGS
            oldsrc="src/snes9x/native_memory_safe.cpp";oldobj=BUILD/"memory-safe-witness.o"
            subprocess.run([str(snes.CXX),*SOURCE_FIXED_FLAGS[oldsrc],"-c",str(ROOT/oldsrc),"-o",str(oldobj)],check=True)
            oldelf=ELFFile(oldobj);oldsym=oldelf.find_symbol(name)
            oldraw=oldelf.symbol_bytes(oldsym,oldsym.size)
            w=next(w for w in windows if w["address"]==addr and w["symbol"]==name)
            if oldsym.size!=size or sha(oldraw)!=w["raw_sha256"] or oldelf.relocation_masks(oldsym,size)!=masks or snes.normalize(elf,sym,raw)!=snes.normalize(oldelf,oldsym,oldraw):
                raise SystemExit("memory safe frozen witness drift")
            add(addr,name,src,src,raw,"prior-linked-proof","analysis/link_identity/code_windows.json#"+w["name"],w["raw_sha256"])
    # The original Newlib LCG arithmetic matches, with reentrant state replaced
    # by the port's single global state. Record the adaptation separately.
    src=REF/"newlib-1.10.0-bac0006c-stdlib/rand.c"
    text=src.read_text()
    for old,new,count in (("#include <reent.h>","extern unsigned long long state;",1),
                          ("_REENT->_new._reent._rand_next","state",4)):
        if text.count(old)!=count:raise SystemExit("rand patch context drift")
        text=text.replace(old,new)
    candidate=BUILD/"rand-global.c";candidate.write_text(text);dest=BUILD/"rand-global.o"
    subprocess.run([str(mtap.CC),"-G0","-EL","-fomit-frame-pointer","-mno-abicalls","-march=r5900","-mtune=r5900","-mhard-float","-Os","-I"+str(REF/"newlib-1.10.0-bac0006c-headers"),"-c",str(candidate),"-o",str(dest)],check=True)
    elf=ELFFile(dest);sym=elf.find_symbol("rand");raw=elf.symbol_bytes(sym,sym.size)
    masks=elf.relocation_masks(sym,sym.size)
    addr=0x108a34
    w=next(w for w in windows if w["address"]==addr)
    if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=w["relocations"] or not all(m.known for m in masks):
        raise SystemExit("rand frozen object drift")
    add(addr,sym.name,src,candidate,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # Rebuild the actual matching producer that now uses the shared src
    # implementation instead of a duplicate hand-transcribed LCG.
    dest=BUILD/"rand-src-producer.o"
    subprocess.run([str(mtap.CC),*COMMON_FLAGS,"-Os","-c",str(ROOT/"matching/candidates/hunt1000plus_v47.c"),"-o",str(dest)],check=True)
    producer=ELFFile(dest);ps=producer.find_symbol("v47_snes_rand")
    if producer.symbol_bytes(ps,ps.size)!=raw or producer.relocation_masks(ps,ps.size)!=masks:
        raise SystemExit("src rand matching producer drift")
    # The old clear-IRQ label is misleading: the provider is gzclose.
    # Extract the identical upstream frontend wrapper, not a new model.
    # The actual PS2 translation unit remains unknown.
    import re
    import struct
    from code_windows import CLEAN_SOURCE_PROVIDER_TARGETS
    src=snes.CORE/"Win32.cpp"
    matches=re.findall(r"void S9xCloseSnapshotFile\( STREAM file\)\s*\{\s*CLOSE_STREAM \(file\);\s*\}",src.read_text(encoding="latin-1"))
    if len(matches)!=1:raise SystemExit("snapshot wrapper extraction drift")
    candidate=BUILD/"snapshot-close-wrapper.cpp"
    candidate.write_text('#include "snes9x.h"\n'+matches[0]+"\n")
    dest=BUILD/"snapshot-close-wrapper.o"
    subprocess.run([str(snes.CXX),*snes.FLAGS,"-DZLIB",*inc,"-c",str(candidate),"-o",str(dest)],check=True)
    elf=ELFFile(dest);sym=elf.find_symbol("_Z20S9xCloseSnapshotFilePv")
    raw=elf.symbol_bytes(sym,sym.size);masks=elf.relocation_masks(sym,sym.size)
    addr=0x1018e0;w=next(w for w in windows if w["address"]==addr)
    rels=[(off,typ&255,elf.symbols[typ>>8].name) for sec in elf.sections
          if sec.type==9 and sec.info==sym.section_index
          for off,typ in struct.iter_unpack(elf.endian+"II",elf.data[sec.offset:sec.offset+sec.size])
          if sym.value<=off<sym.value+sym.size]
    targets={int(r["address"],16):r["name"] for r in csv.DictReader((ROOT/"analysis/progress_targets.csv").open())}
    if sym.size!=w["size"] or sha(raw)!=w["raw_sha256"] or len(masks)!=1 or not masks[0].known or rels!=[(sym.value+8,4,"gzclose")] or targets[CLEAN_SOURCE_PROVIDER_TARGETS["frontend_irq_helper_00194498"]]!="gzclose":
        raise SystemExit("snapshot-close call provider proof drift")
    add(addr,sym.name,src,candidate,raw,"frozen-object","analysis/link_identity/code_windows.json#"+w["name"])
    # The canonical frontend wrapper consumes precisely that same provider.
    from build_source_tree import SOURCE_FIXED_FLAGS
    local="src/ps2/native_frontend_leaves.c";dest=BUILD/"snapshot-close-src.o"
    subprocess.run([str(mtap.CC),*SOURCE_FIXED_FLAGS[local],"-c",str(ROOT/local),"-o",str(dest)],check=True)
    producer=ELFFile(dest);ps=producer.find_symbol("frontend_clear_irq_001018e0")
    if producer.symbol_bytes(ps,ps.size)!=raw or producer.relocation_masks(ps,ps.size)!=masks:
        raise SystemExit("src snapshot close producer drift")
    # Recover both memory initialization methods from the pinned archive.
    # All eleven allocations are guarded in the PS2 port; Deinit retains
    # only the unchanged two-call tail. The real C++ bodies are in src/.
    src=snes.CORE/"MEMMAP.CPP"
    original=src.read_text(encoding="latin-1")
    init=original[original.index("bool8 CMemory::Init ()"):original.index("void CMemory::Deinit ()")]
    init,guarded=re.subn(r"^([ \t]*)([^\n=]+?)\s*=\s*\(uint8 \*\) malloc",
        lambda m:m[1]+"if (!"+m[2].strip()+")\n"+m[1]+"    "+m[2].strip()+" = (uint8 *) malloc",init,flags=re.M)
    canonical=ROOT/"src/snes9x/historical_reference/memory_init_ps2.cpp"
    source_text=canonical.read_text()
    deinit=original[original.index("void CMemory::Deinit ()"):original.index("void CMemory::FreeSDD1Data ()")]
    tail=deinit[deinit.index("    FreeSDD1Data ();"):].strip()
    if guarded!=11 or init.strip() not in source_text or "void CMemory::Deinit ()\n{\n    "+tail not in source_text:
        # Only indentation in the copied Deinit tail may differ.
        def compact(text):return "".join(text.split())
        if guarded!=11 or compact(init) not in compact(source_text) or compact("void CMemory::Deinit(){"+tail) not in compact(source_text):
            raise SystemExit("historical Init/Deinit adaptation drift")
    dest=BUILD/"memory-init-src.o"
    subprocess.run([str(snes.CXX),*[f for f in snes.FLAGS if f!="-mlong64"],"-DZLIB",*inc,"-c",str(canonical),"-o",str(dest)],check=True)
    elf=ELFFile(dest)
    # Providers reconstructed from the complete target listing; the two
    # functions reside contiguously, and the Deinit call is resolved locally.
    providers={"IPPU":0x35c268,"Memory":0x34e2b0,"SuperFX":0x35b770,
               "ROM":0x34e29c,"RegRAM":0x34e2a0,"SRAM":0x34e298,
               "memset":0x19c39c,"malloc":0x19e4b4,
               "_ZN7CMemory12FreeSDD1DataEv":0x151360,"_ZN7CMemory4SafeEPKc":0x150f54}
    script=BUILD/"memory-init-src.ld"
    script.write_text("".join(f"PROVIDE({n} = {v:#x});\n" for n,v in providers.items())+
        "SECTIONS { .text 0x151074 : { *(.text) } /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) *(.eh_frame*) } }\n")
    linked=BUILD/"memory-init-src.elf"
    subprocess.run([str(snes.CXX.with_name("ee-ld")),"-EL","-T",str(script),str(dest),"-o",str(linked)],check=True)
    final=ELFFile(linked)
    listing=ROOT/"analysis/functions/memory_init_00151074.asm"
    for addr,name,size,count in ((0x151074,"_ZN7CMemory4InitEv",700,28),(0x151330,"_ZN7CMemory6DeinitEv",48,2)):
        target,words=rebuild_listing_range(listing.read_text(),addr,addr+size)
        if words!=size//4:raise SystemExit("memory init incomplete target listing")
        sym=elf.find_symbol(name);masks=elf.relocation_masks(sym,sym.size)
        normalized_target(elf,name,target)
        fs=final.find_symbol(name);raw=final.symbol_bytes(fs,fs.size)
        if fs.value!=addr or fs.size!=size or raw!=target or len(masks)!=count:
            raise SystemExit("memory init/deinit complete linked target mismatch")
        add(addr,name,src,canonical,raw,"linked-target",listing.relative_to(ROOT).as_posix(),sha(target))
    # Rebuild the actual archived DSP1 translation unit with the PS2's
    # float storage and float math calls, leaving normal literals intact.
    src=snes.CORE/"DSP1EMU.C"
    candidate=ROOT/"src/snes9x/historical_reference/dsp1emu_ps2.c"
    adapted=re.sub(r"\bdouble\b","float",src.read_text(encoding="latin-1"))
    adapted=re.sub(r"\b(sin|cos|tan|atan|sqrt|fabs)\s*\(",lambda m:m[1]+"f(",adapted)
    if candidate.read_text().split("*/\n",1)[1]!=adapted:
        raise SystemExit("DSP1 archived adaptation drift")
    dest=BUILD/"dsp1emu-ps2.o"
    subprocess.run([str(mtap.CC),*[f for f in snes.FLAGS if f!="-fshort-double"],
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
        assembly=ROOT/f"matching/candidates/hunt1041_v{version}_{tag}_exact.S"
        label=f"v{version}_{addr:08x}"
        body=assembly.read_text().split(label+":",1)[1].split(".size "+label+",",1)[0]
        target=b"".join(struct.pack("<I",int(w,16)) for w in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",body))
        sym=elf.find_symbol(name)
        if len(target)!=size or sha(target)!=old["target_span_sha256"] or old["result"]!="MATCH" or old["raw_equal"]!="True" or old["differing_bytes"]!="0" or len(elf.relocation_masks(sym,size))!=count:
            raise SystemExit("DSP1 frozen target extent drift: "+name)
        raw=normalized_target(elf,name,target)
        add(addr,name,src,candidate,raw,"normalized-target",ledger,sha(target))
    # The PS2 fioGets newline behavior differs from the SDK by the exact
    # position of the increment, not by an unrelated reimplementation.
    runtime_inc=["-I"+str(ROOT/"include"),*(f"-I{runtime}/inputs/{rev}/{rel}" for rev,rel in rm.INCLUDE_DIRS),
        "-I"+subprocess.check_output([mtap.CC,"-print-file-name=include"],text=True).strip()]
    src=REF/"ps2sdk-a80df908-runtime/ee/kernel/src/fileio.c"
    text=src.read_text()
    old="fioLseek(fd, (i + 1) - read, SEEK_CUR);\n\t\t\tbuff[i]=0;\t// terminate after newline"
    new="fioLseek(fd, i-read, SEEK_CUR);\n\t\t\ti++;\n\t\t\tbuff[i]=0;\t// terminate after newline"
    if text.count(old)!=1:raise SystemExit("fioGets archived patch context drift")
    candidate=BUILD/"fileio-gets-adapted.c";candidate.write_text(text.replace(old,new))
    from code_windows import XPRINTF_PUTS_FLAGS
    # Compare the actual src producer as well as the archived variant, then
    # link against target providers and check the complete target bytes.
    def runtime_variant(addr,name,localname,size,count,source,cand,local,flags,providers,target,witness):
        objs=[]
        for i,path in enumerate((cand,local)):
            dest=BUILD/(name+f"-{i}.o")
            subprocess.run([str(mtap.CC),*flags,*runtime_inc,"-c",str(path),"-o",str(dest)],check=True)
            objs.append(dest)
        e,le=map(ELFFile,objs);s=e.find_symbol(name);ls=le.find_symbol(localname)
        raw=e.symbol_bytes(s,s.size);masks=e.relocation_masks(s,s.size)
        if s.size!=size or ls.size!=size or raw!=le.symbol_bytes(ls,ls.size) or masks!=le.relocation_masks(ls,ls.size) or len(masks)!=count or not all(m.known for m in masks):
            raise SystemExit("runtime src producer drift: "+name)
        script=BUILD/(name+"-variant.ld")
        script.write_text("".join(f"PROVIDE({n} = {v:#x});\n" for n,v in providers.items())+
            f"SECTIONS {{ .text {addr:#x} : {{ *(.text) }} /DISCARD/ : {{ *(.data*) *(.bss*) *(.rodata*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) *(.eh_frame*) }} }}\n")
        linked=BUILD/(name+"-variant.elf")
        subprocess.run([str(mtap.CC.with_name("ee-ld")),"-EL","-T",str(script),str(objs[0]),"-o",str(linked)],check=True)
        final=ELFFile(linked);fs=final.find_symbol(name);raw=final.symbol_bytes(fs,fs.size)
        if fs.value!=addr or fs.size!=size or sha(raw)!=target:
            raise SystemExit("runtime provider-linked target drift: "+name)
        add(addr,name,source,cand,raw,"linked-target",witness,target)
    listing=ROOT/"analysis/functions/fileio_0019cfc0.asm"
    target,words=rebuild_listing_range(listing.read_text(),0x19d558,0x19d600)
    if words!=42:raise SystemExit("fioGets incomplete listing")
    runtime_variant(0x19d558,"fioGets","fioGets",168,3,src,candidate,ROOT/"src/ps2/fileio.c",
        (*rm.FLAGS,"-DF_fio_gets"),{"fioRead":0x19d120,"fioLseek":0x19d360},sha(target),listing.relative_to(ROOT).as_posix())
    # The target puts override scans the string locally and writes it
    # without adding a newline. Preserve the SDK origin and the port delta.
    src=REF/"ps2sdk-694100b7-runtime/ee/libc/src/xprintf.c"
    text=src.read_text(encoding="latin-1")
    start=text.index("#ifdef F_puts\n");end=text.index("#endif",start)
    body=text[start:end]
    for old,new in (("int len = strlen(str);","const char *cursor = str;\n\tint len = 0;\n\twhile (*cursor++)\n\t\tlen++;"),
                    ("\tputchar('\\n');\n\treturn len + 1;","\treturn len;")):
        if body.count(old)!=1:raise SystemExit("puts archived patch context drift")
        body=body.replace(old,new)
    candidate=BUILD/"xprintf-puts-adapted.c";candidate.write_text(text[:start]+body+text[end:])
    ledger="analysis/link_identity/runtime_overrides.tsv"
    old=next(r for r in read(ROOT/ledger) if r["symbol"]=="puts")
    if old["status"]!="TARGET_OVERRIDE_EXACT" or old["linked_sha256"]!=old["target_sha256"]:
        raise SystemExit("puts linked witness drift")
    runtime_variant(0x19e414,"puts","puts_like_recovered",96,1,src,candidate,ROOT/"src/ps2/xprintf.c",
        (*XPRINTF_PUTS_FLAGS,"-DF_puts"),{"fioWrite":0x19d244},old["target_sha256"],ledger)
    import archived_mathfp
    archived_mathfp.verify(mtap.CC, BUILD, add, normalized_target)
    import archived_ips
    archived_ips.verify(snes, BUILD, add, normalized_target)
    import archived_spc7110
    archived_spc7110.verify(snes, BUILD, add, normalized_target)
    import historical_c4_lineage
    historical_c4_lineage.verify(snes.CXX, BUILD, windows, add)
    import historical_sound_snapshot_lineage
    historical_sound_snapshot_lineage.verify(snes, BUILD, windows, add)
    import historical_sdd1_lineage
    historical_sdd1_lineage.verify(mtap.CC, BUILD, windows, add)
    import historical_path_lineage
    historical_path_lineage.verify(mtap.CC, BUILD, windows, add)
    import reconstructed_frontier
    reconstructed_frontier.verify(mtap.CC, snes, BUILD, args.check)
    import frontend_display_candidate
    frontend_display_candidate.verify(mtap.CC, snes.CXX, BUILD)
    import frontend_gui_candidate
    frontend_gui_candidate.verify(mtap.CC, snes.CXX, BUILD)
    import soundux_samples_candidate
    soundux_samples_candidate.verify(mtap.CC, snes, BUILD)
    import frontend_main_candidate
    frontend_main_candidate.verify(mtap.CC, snes.CXX, BUILD)
    stream=io.StringIO(newline="");writer=csv.DictWriter(stream,fieldnames=FIELDS,delimiter="\t",lineterminator="\n");writer.writeheader();writer.writerows(sorted(rows,key=lambda r:r["address"]))
    if args.check:
        if OUT.read_text()!=stream.getvalue():raise SystemExit("final frontier ledger drift")
    else:OUT.write_text(stream.getvalue())
    print(f"Final frontier: {len(rows)} source proofs")

if __name__=="__main__":main()
