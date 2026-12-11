#!/usr/bin/env python3
"""Test the original Linux EE GCC 3.2-ee-030926 without altering source inputs.

Optional historical research probe. Requires a user-provided qemu-i386,
32-bit glibc directory, and the ordinary repository stage-one C compiler
bootstrap. The pinned original compiler archive is already in the repository.
The proof uses only the public frozen target listings.
"""
import argparse
import hashlib
import importlib.util
import json
import shlex
import subprocess
import tarfile
import tempfile
from pathlib import Path

from build_source_tree import set_instruction_section_alignment
from compare_elf_functions import ELFFile
from historical_dsp1 import target_span
from run_match_miner import COMMON_FLAGS, PROFILES
import soundux_samples_candidate as sound
import frontend_display_candidate as display
import frontend_gui_candidate as gui
import frontend_main_candidate as main

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "third_party/toolchain/archive/ee-gcc3.2-030926.tar.gz"
ARCHIVE_SHA = "6b92b61e40f80835b165d14fadd57d4046dbee82195599f791626180fe79b8e9"
GCC = ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix"
REPORT = ROOT / "analysis/matching/archived-ee-030926-probe.json"
CANDIDATES = (
    ("mixer", sound, "S9xMixSamplesO", "v81", "reconstructed_soundux_samples_candidate.ld"),
    ("display", display, "init_display", "v80", "reconstructed_frontend_display_candidate.ld"),
    ("gui", gui, "top_level_gui", "v81", "reconstructed_frontend_gui_candidate.ld"),
    ("main", main, "main_candidate", "v81", "reconstructed_frontend_main_candidate.ld"),
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def wrapper(path, args):
    path.write_text("#!/bin/sh\nexec " + shlex.join(map(str,args)) + ' "$@"\n')
    path.chmod(0o755)


def host_compiler(build, qemu, libc):
    if digest(ARCHIVE.read_bytes()) != ARCHIVE_SHA:
        raise ValueError("archived EE compiler hash drift")
    # Extract only the pinned archive and only into a fresh scratch subdir.
    base = Path(tempfile.mkdtemp(prefix="compiler-",dir=build))
    with tarfile.open(ARCHIVE) as tar:
        tar.extractall(base, filter="data")
    compiler = base / "bin/ee-gcc"
    tools = base / "lib/gcc-lib/ee/3.2-ee-030926"
    assembler = base / "ee/bin"
    for path in (compiler, assembler/"as", *(tools/x for x in ("cc1","cc1plus","cpp0","tradcpp0","collect2"))):
        real = path.with_name(path.name+".i386")
        path.rename(real)
        wrapper(path, (qemu, libc/"ld-linux.so.2", "--library-path", libc, real))
    cxx = base / "bin/ee-g++"
    wrapper(cxx, (compiler, "-B"+str(tools)+"/", "-B"+str(assembler)+"/", "-x", "c++"))
    version = subprocess.check_output([str(compiler),"--version"],text=True).splitlines()[0]
    if "3.2-ee-030926" not in version:
        raise ValueError("unexpected archived compiler: "+version)
    return cxx, version


def main_probe():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qemu",type=Path,required=True)
    p.add_argument("--libc32",type=Path,required=True)
    p.add_argument("--build",type=Path,default=ROOT/"build/archived-ee-030926-probe")
    p.add_argument("--check",action="store_true",help="compare with the committed hash-only report")
    args=p.parse_args()
    build=args.build.resolve()
    build.mkdir(parents=True,exist_ok=True)
    cxx,version=host_compiler(build,args.qemu.resolve(),args.libc32.resolve())
    spec=importlib.util.spec_from_file_location("archived_snes9x_probe",ROOT/"tools/run-archived-snes9x-proof.py")
    snes=importlib.util.module_from_spec(spec);spec.loader.exec_module(snes)
    snes.BUILD=build/"headers";snes.prepare()
    layout=snes.BUILD/"ps2-headers"
    inc=(snes.BUILD/"compat",snes.REF/"newlib-1.10.0-bac0006c-headers",layout,layout/"unzip",snes.REF/"snes9x-1.41-1-zlib")
    internal=GCC/"lib/gcc-lib/ee/3.2.2/include"
    linker=GCC/"bin/ee-ld"
    rows=[]
    for name,mod,symbol,group,ld in CANDIDATES:
        if name=="mixer":
            flags=[f for f in snes.FLAGS if f not in ("-O2","-Os","-fshort-double")]+["-Os","-DZLIB",*("-I"+str(x) for x in inc)]
        else:
            flags=list(COMMON_FLAGS)+list(PROFILES["os"])
            if name=="gui":
                flags.append("-fno-short-double")
        # The archived port is little-endian/non-PIC by default and its
        # cc1plus rejects the later explicit options. The archive does not
        # ship internal headers or a linker; borrow the pinned GCC 3.2.2
        # headers and independent native binutils 2.14 linker.
        flags=[f for f in flags if f not in ("-EL","-mno-abicalls")]+["-I"+str(internal)]
        obj=build/(name+".o");exe=obj.with_suffix(".elf")
        src=ROOT/mod.SOURCE
        subprocess.run([str(cxx),*flags,"-c",str(src),"-o",str(obj)],check=True,cwd=ROOT)
        set_instruction_section_alignment(obj,".text",4)
        subprocess.run([str(linker),"-EL","-T",str(ROOT/"tools"/ld),str(obj),"-o",str(exe)],check=True)
        elf=ELFFile(exe);sym=elf.find_symbol(symbol)
        if sym.value != mod.BASE:
            raise ValueError("linked candidate address drift")
        raw=elf.symbol_bytes(sym,sym.size);target=target_span(mod.BASE,group)
        row={"name":name,"address":f"0x{mod.BASE:08x}","source_sha256":digest(src.read_bytes()),
             "candidate_bytes":len(raw),"target_bytes":len(target),"candidate_sha256":digest(raw),
             "target_sha256":digest(target),"exact":raw==target}
        rows.append(row);print(name, len(raw), "/", len(target), "exact:", raw==target)
    report={"version":version,"archive_sha256":ARCHIVE_SHA,"results":rows}
    (build/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    if args.check and json.loads(REPORT.read_text()) != report:
        raise ValueError("archived compiler probe report drift")


if __name__=="__main__":
    main_probe()
