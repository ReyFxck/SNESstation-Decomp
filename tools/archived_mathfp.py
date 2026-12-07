"""Regenerate pinned Newlib mathfp PS2 adaptations; verify four full functions."""
from pathlib import Path
import csv
import hashlib
import re
import struct
import subprocess

from compare_elf_functions import ELFFile
from objdump_listing_to_binary import rebuild_listing_range

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "third_party/historical_refs"
ARCHIVE = REF / "newlib-1.10.0-bac0006c-mathfp"
CHECKED = ROOT / "src/ps2/historical_reference"
LISTING = ROOT / "analysis/functions/math_frontier_0019fddc.asm"
LISTING_SHA = "97ff4a34df3cc4fbf1dde4cca78f2ac148ad6d44a83280fa25615b0ff0ea365f"
FLAGS = ("-G0", "-O2", "-EL", "-pipe", "-w", "-fomit-frame-pointer",
         "-fstrict-aliasing", "-fno-common", "-ffreestanding", "-fno-builtin",
         "-mlong64", "-mhard-float", "-mno-abicalls", "-march=r5900",
         "-mtune=r5900", "-fno-align-jumps")
UNITS = {
    "mathfp_sine_ps2.c": ((0x19fddc, "cosf", 584, 25, "sine"),
                         (0x1a0024, "sinf", 560, 24, "sine")),
    "mathfp_tan_ps2.c": ((0x1a0254, "tanf", 520, 29, "tan"),),
    "mathfp_atan_ps2.c": ((0x1a045c, "atanf", 568, 26, "atangent"),),
}
# Keep the exact old mathfp constants and non-prototyped call boundary.
PREAMBLE = """/* PS2 mathfp ABI compatibility: archived constants and global errno.
 * Derived from pinned Newlib 1.10.0 mathfp sources.
 * See tools/archived_mathfp.py; not part of the canonical aggregate.
 */
#include <float.h>
#include <errno.h>
#undef errno
extern int errno;
#define NUM 3
#define NAN 2
#define INF 1
#define __PI 3.14159265358979323846
#define __PI_OVER_TWO 1.57079632679489661923132
typedef const union { long l; float f; } ufloat;
extern ufloat z_notanum_f;
extern float z_rooteps_f;
extern float frexpf(float, int *);
extern int target_numtest();
#define numtestf target_numtest
#define fabsf __builtin_fabsf
"""

def sha(data):
    return hashlib.sha256(data).hexdigest()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("mathfp archive adaptation context drift: " + old)
    return text.replace(old, new)


def body(name):
    # Preserve all original author/algorithm comments. Only the old K&R
    # declaration machinery and irrelevant double aliases are replaced.
    source = (ARCHIVE / ("sf_" + name + ".c")).read_text()
    source = source.split("#ifdef _DOUBLE_IS_32BITS")[0]
    for line in ('#include <float.h>\n', '#include "fdlibm.h"\n', '#include "zmath.h"\n'):
        source = source.replace(line, "")
    return source


def c_signatures(text):
    return re.sub(r"_DEFUN \((\w+), \([^\n]+\),\n\s*(.*?)\)\n\{",
                  lambda m: m[1]+"("+m[2].replace("_AND\n        ", ", ")+")\n{",
                  text, flags=re.S)


def sources():
    sine = replace_once(body("sine"), "float\n_DEFUN (sinef, (float, int),",
                         "static __inline__ __attribute__((always_inline)) float\n"
                         "_DEFUN (inline_sinef, (float, int),")
    sine = replace_once(sine, "sgn = 1;\n      y = fabsf (x) + HALF_PI;",
                         'y = fabsf (x) + HALF_PI;\n'
                         '      __asm__ __volatile__("" : "+f"(y));\n      sgn = 1;')
    sine = replace_once(sine, "  XN = (float) N;\n", "")
    sine = replace_once(sine, "    XN -= 0.5;",
                         "    XN = (float) N - 0.5;\n  else\n    XN = (float) N;")
    sine += (body("cos") + body("sin")).replace("sinef (", "inline_sinef (")
    atan = replace_once(body("atangent"),
                         "float\n_DEFUN (atangentf, (float, float, float, int),",
                         "static __inline__ __attribute__((always_inline)) float\n"
                         "_DEFUN (inline_atangentf, (float, float, float, int),")
    atan += replace_once(body("atan"), "atangentf (", "inline_atangentf (")
    return {name: PREAMBLE + c_signatures(s) for name, s in
            (("mathfp_sine_ps2.c", sine), ("mathfp_tan_ps2.c", body("tan")),
             ("mathfp_atan_ps2.c", atan))}


def verify(cc, build, add, normalized_target):
    target, _ = rebuild_listing_range(LISTING.read_text(), 0x19fddc, 0x1a0740)
    if sha(target) != LISTING_SHA:
        raise ValueError("mathfp full listing image hash drift")
    providers = {r["name"]: int(r["address"], 16) for r in
                 csv.DictReader((ROOT / "analysis/progress_targets.csv").open())
                 if r["name"] in {"fptodp", "dpadd", "dpsub", "dpmul", "dpdiv",
                                  "dpcmp", "litodp", "dptoli", "dptofp"}}
    providers["target_numtest"] = 0x1a06c0
    for name, source_text in sources().items():
        candidate = CHECKED / name
        if candidate.read_text() != source_text:
            raise ValueError("checked-in mathfp adaptation differs from archive recipe: " + name)
        obj = build / (name + ".o")
        subprocess.run([str(cc), *FLAGS,
                        "-I" + str(REF / "newlib-1.10.0-bac0006c-headers"),
                        "-c", str(candidate), "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        for addr, symbol, size, count, upstream in UNITS[name]:
            expected = target[addr - 0x19fddc:addr - 0x19fddc + size]
            sym = elf.find_symbol(symbol)
            masks = elf.relocation_masks(sym, size)
            if len(masks) != count:
                raise ValueError("mathfp relocation count drift: " + symbol)
            raw = normalized_target(elf, symbol, expected)
            # Verify the actual named call providers too, rather than
            # accepting any function with the same masked JAL opcodes.
            for section in elf.sections:
                if section.type != 9 or section.info != sym.section_index:
                    continue
                for off, info in struct.iter_unpack(elf.endian+"II",
                                                    elf.data[section.offset:section.offset+section.size]):
                    if not sym.value <= off < sym.value + size or info & 255 != 4:
                        continue
                    provider = elf.symbols[info >> 8].name
                    site = off - sym.value
                    word = struct.unpack_from("<I", expected, site)[0]
                    if (word & 0x03ffffff) * 4 != providers.get(provider):
                        raise ValueError("mathfp call provider drift: " + symbol + ":" + provider)
            add(addr, symbol, ARCHIVE / ("sf_"+upstream+".c"), candidate, raw,
                "normalized-target", LISTING.relative_to(ROOT).as_posix(), sha(expected))
