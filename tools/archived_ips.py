"""Recover the PS2 buffered-I/O adaptation of Snes9x CheckForIPSPatch."""
from pathlib import Path
import hashlib
import re
import struct
import subprocess

from compare_elf_functions import ELFFile
from source_provenance import read

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "third_party/historical_refs/snes9x-1.41-1-core/MEMMAP.CPP"
CHECKED = ROOT / "src/snes9x/historical_reference/memory_ips_ps2.cpp"
LEDGER = "analysis/matching/hunt1041-v80-validated-quickwins-23.tsv"
ASSEMBLY = ROOT / "matching/candidates/hunt1041_v80_quickwins_exact.S"
ADDRESS = 0x1584d0
SIZE = 1188
SYMBOL = "_ZN7CMemory16CheckForIPSPatchEPKchRi"
PROVIDERS = {
    "_Z10_splitpathPKcPcS1_S1_S1_": 0x105ae8,
    "_Z9_makepathPcPKcS1_S1_S1_": 0x1059cc,
    "fioOpen": 0x19cfc0, "fioLseek": 0x19d360, "fioRead": 0x19d120,
    "fioClose": 0x19d090, "malloc": 0x19e4b4, "free": 0x19e784,
    "memcmp": 0x19c458, "ips_buffer": 0x42e87c, "ips_pos": 0x42e880,
    "ips_size": 0x42e884,
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def adapted_source():
    s = SOURCE.read_text(encoding="latin1")
    license_header = s[:s.index("#include <string.h>")]
    start = s.index("// Read variable size MSB int from a file")
    end = s.index("int is_bsx(unsigned char *p)", start)
    body = s[start:end]
    for old, new in (
        ("static long ReadInt (FILE *f, unsigned nbytes)", "static inline long ReadInt (unsigned nbytes)"),
        ("int c = fgetc(f);", "int c = ips_buffer[ips_pos++];"),
        ("if (c == EOF)", "if (ips_pos > ips_size)"),
        ("FILE  *patch_file  = NULL;", "int patch_file;"),
        ("    _splitpath", "    ips_pos = 0;\n    _splitpath"),
    ):
        if body.count(old) != 1:
            raise ValueError("IPS archive context drift: " + old)
        body = body.replace(old, new)
    start = body.index("    if (!(patch_file = fopen")
    end = body.index("    int32 ofs;", start)
    body = body[:start] + """    if ((patch_file = fioOpen (fname, 1)) < 0)
        return;
    ips_size = fioLseek(patch_file, 0, SEEK_END);
    fioLseek(patch_file, 0, SEEK_SET);
    ips_buffer = (unsigned char *) malloc(ips_size);
    fioRead(patch_file, ips_buffer, ips_size);
    fioClose(patch_file);
    if (strncmp ((const char *) ips_buffer, "PATCH", 5) != 0)
    {
        free(ips_buffer);
        return;
    }
    ips_pos += 5;
    
""" + body[end:]
    for old, new, count in (
        ("ReadInt (patch_file, ", "ReadInt (", 4),
        ("fgetc (patch_file)", "ReadInt (1)", 2),
        ("fclose (patch_file)", "free(ips_buffer)", 2),
        ("if (patch_file)", "if (ips_buffer)", 1),
    ):
        if body.count(old) != count:
            raise ValueError("IPS remaining adaptation context drift: " + old)
        body = body.replace(old, new)
    return license_header + """
/* PS2 file-I/O adaptation, verified by tools/archived_ips.py.
 * The three buffer variables link to their original data providers.
 * The historical bounds-check order is retained; this is not a modernized
 * or hardened IPS parser. */
#include "snes9x.h"
#include "MEMMAP.H"
extern "C" {
int fioOpen(const char *, int);
int fioLseek(int, int, int);
int fioRead(int, void *, int);
int fioClose(int);
extern unsigned char *ips_buffer;
extern int ips_pos, ips_size;
}
""" + body


def verify(snes, build, add, normalized_target):
    if CHECKED.read_text() != adapted_source():
        raise ValueError("checked-in IPS adaptation differs from original archive recipe")
    old = next(r for r in read(ROOT/LEDGER) if int(r["address"], 16) == ADDRESS)
    label = "v80_001584d0"
    asm = ASSEMBLY.read_text().split(label+":", 1)[1].split(".size "+label+",", 1)[0]
    expected = b"".join(struct.pack("<I", int(w, 16)) for w in
                        re.findall(r"\.word\s+(0x[0-9a-fA-F]+)", asm))
    if (len(expected) != SIZE or sha(expected) != old["target_span_sha256"]
            or old["result"] != "MATCH" or old["raw_equal"] != "True"
            or old["differing_bytes"] != "0"):
        raise ValueError("IPS target witness drift")
    dest = build / "memory-ips-ps2.o"
    inc = [snes.BUILD/"compat", snes.REF/"newlib-1.10.0-bac0006c-headers",
           snes.BUILD/"ps2-headers", snes.REF/"snes9x-1.41-1-zlib"]
    subprocess.run([str(snes.CXX), *snes.FLAGS, "-DZLIB", *("-I"+str(i) for i in inc),
                    "-c", str(CHECKED), "-o", str(dest)], check=True)
    elf = ELFFile(dest)
    sym = elf.find_symbol(SYMBOL)
    if len(elf.relocation_masks(sym, SIZE)) != 81:
        raise ValueError("IPS relocation count drift")
    normalized_target(elf, SYMBOL, expected)
    rodata = next(s for s in elf.sections if s.name == ".rodata")
    if elf.data[rodata.offset:rodata.offset+rodata.size] != b"ips\0\0\0\0\0PATCH\0\0\0":
        raise ValueError("IPS string data provider drift")
    script = build / "memory-ips-ps2.ld"
    script.write_text("".join(f"PROVIDE({n} = {v:#x});\n" for n, v in PROVIDERS.items())+
        "SECTIONS { .text 0x1584d0 : { *(.text) } .rodata 0x1b6ee8 : { *(.rodata) } "
        "/DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) "
        "*(.note*) *(.eh_frame*) } }\n")
    linked = build / "memory-ips-ps2.elf"
    subprocess.run([str(snes.CXX.with_name("ee-ld")), "-EL", "-T", str(script),
                    str(dest), "-o", str(linked)], check=True)
    final = ELFFile(linked)
    fs = final.find_symbol(SYMBOL)
    raw = final.symbol_bytes(fs, fs.size)
    if fs.value != ADDRESS or fs.size != SIZE or raw != expected:
        raise ValueError("IPS complete provider-linked comparison failed")
    add(ADDRESS, SYMBOL, SOURCE, CHECKED, raw, "linked-target", LEDGER, sha(expected))
