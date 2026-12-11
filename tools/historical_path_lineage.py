"""Derive PS2 path helpers from the contemporary Snes9x MS-DOS port.

The source is a 1.42 witness (December 2003), not a recovered Hiryu file.
Only the two helper bodies are credited; other local functions in the
makepath translation unit are retained for the frozen .rodata layout.
"""
import hashlib
from pathlib import Path
import subprocess

from historical_sdd1_lineage import once
from run_match_miner import COMMON_FLAGS, PROFILES, ROOT
from compare_elf_functions import ELFFile
from build_source_tree import set_instruction_section_alignment

UPSTREAM = ROOT / "third_party/historical_refs/snes9x-1.42-msdos/msdos.cpp"
MAKE_LOCAL = ROOT / "src/ps2/path_helpers_recovered.c"
SPLIT_LOCAL = ROOT / "src/ps2/reconstructed_reference/frontend_path_split.c"
MAKE_OUTPUT = ROOT / "src/snes9x/historical_reference/msdos_makepath_ps2.c"
SPLIT_OUTPUT = ROOT / "src/snes9x/historical_reference/msdos_splitpath_ps2.c"


def regenerate():
    archive = UPSTREAM.read_bytes()
    pin, name = (UPSTREAM.parent / "SOURCE.sha256").read_text().split()
    if name != UPSTREAM.name or hashlib.sha256(archive).hexdigest() != pin:
        raise ValueError("MS-DOS source pin drift")
    p = archive.decode("latin-1")
    notice = p[:p.index("#include")].rstrip() + "\n"
    body = p[p.index("void _makepath ("):p.index("extern volatile uint32 FrameTimer;")]
    m, s = body.split("void _splitpath (")
    m = once(m, "\t*path = *drive;\n\t*(path + 1) = ':';\n\t*(path + 2) = 0;",
             "\tint drive_len;\n\tstrcpy (path, drive);\n\tdrive_len = target_strlen_int (drive);\n"
             "\tpath[drive_len] = ':';\n\tpath[drive_len + 1] = 0;")
    m = once(m, "strlen (dir)", "target_strlen_int (dir)")
    m = once(m, "*dir != '\\\\'", "*dir != '/'")
    m = once(m, "SLASH_STR", '"/"')
    local = MAKE_LOCAL.read_text()
    i = local.index("void _makepath(")
    j = local.index("\n/*", i)
    make = notice + local[:i] + m.rstrip() + "\n" + local[j:]

    s = "void path_split (" + s.rstrip()
    s = once(s, "    if (*path && *(path + 1) == ':')\n    {\n\t*drive = toupper (*path);\n"
             "\tpath += 2;\n    }\n    else\n\t*drive = 0;",
             "    char scratch[1024];\n    char *colon, *tail, *slash, *dot;\n"
             "    strcpy(scratch,path);\n    colon=strchr(scratch,':');\n"
             "    if(colon) *colon=0;\n    strcpy(drive,scratch);\n    tail=colon+1;")
    s = once(s, "char *slash = strrchr (path, SLASH_CHAR);", "slash = strrchr (tail, '/');")
    s = once(s, "strrchr (path, '/')", "strrchr (tail, '/')")
    s = once(s, "char *dot = strrchr (path, '.');", "dot = strrchr (tail, '.');")
    s = once(s, "dot = NULL", "dot = 0")
    # Invert the branch orientation to match the PS2 compiler output.
    i = s.index("    if (!slash)\n    {")
    j = s.index("    else\n    {", i)
    a = s[i+len("    if (!slash)\n    {"):j].rstrip()
    if not a.endswith("}"):
        raise ValueError("MS-DOS branch boundary drift")
    a = a[:-1].rstrip()
    b = s[j+len("    else\n    {"):s.rindex("    }\n}")].rstrip()
    s = s[:i] + "    if (slash)\n    {" + b + "\n    }\n    else\n    {" + a + "\n    }\n}"
    # Substitute the device-relative path, slash spelling and empty stores.
    for old, new in ((" *path != '\\\\'", " *tail != '/'"),
                     ("strcat (dir, path)", "strcat (dir, tail)"),
                     ("slash - path", "slash - tail"),
                     ("strcpy (dir, path)", "strcpy (dir, tail)"),
                     ("strcpy (fname, path)", "strcpy (fname, tail)"),
                     ("dot - path", "dot - tail"),
                     ('strcpy (dir, "")', "*dir = 0"),
                     ('strcpy (ext, "")', "*ext = 0")):
        if old not in s:
            raise ValueError("MS-DOS path patch context drift: " + old)
        s = s.replace(old, new)
    local = SPLIT_LOCAL.read_text()
    asm = local[local.index("            register char"):local.index("            strcat(dir,tail);")].rstrip()
    pattern = 'strcpy (dir, "\\\\");'
    if s.count(pattern) != 2:
        raise ValueError("MS-DOS slash copy drift")
    s = s.replace(pattern, asm.strip(), 1).replace(pattern, "*(Slash *)dir=slash_text;", 1)
    split = notice + local[:local.index("void path_split(")] + s + "\n"
    return {MAKE_OUTPUT: make, SPLIT_OUTPUT: split}


def verify(cc, build, windows, add):
    for path, text in regenerate().items():
        if path.read_text() != text:
            raise ValueError("MS-DOS-derived source drift: " + path.name)
    for addr, symbol, path, extent, nr, linked_target in (
        (0x1059cc, "_makepath", MAKE_OUTPUT, 284, 13, False),
        (0x105ae8, "path_split", SPLIT_OUTPUT, 464, 15, True),
    ):
        obj = build / (path.stem + ".o")
        subprocess.run([str(cc), *COMMON_FLAGS, *PROFILES["os"], "-c", str(path),
                        "-o", str(obj)], check=True)
        elf = ELFFile(obj)
        sym = elf.find_symbol(symbol)
        masks = elf.relocation_masks(sym, sym.size)
        if sym.size != extent or len(masks) != nr or not all(m.known for m in masks):
            raise ValueError("MS-DOS path helper object extent drift")
        if linked_target:
            set_instruction_section_alignment(obj, ".text", 4)
            exe = obj.with_suffix(".elf")
            subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                            str(ROOT / "tools/reconstructed_frontend_path_split.ld"),
                            str(obj), "-o", str(exe)], check=True)
            elf = ELFFile(exe)
            sym = elf.find_symbol(symbol)
            if sym.value != addr:
                raise ValueError("MS-DOS path helper address drift")
        raw = elf.symbol_bytes(sym, sym.size)
        digest = hashlib.sha256(raw).hexdigest()
        w = next(w for w in windows if w["address"] == addr)
        if w["source_offset"] or w["new_bytes"] != w["size"] or len(raw) != w["size"] or digest != w["raw_sha256"]:
            raise ValueError("MS-DOS path helper frozen bytes drift")
        add(addr, symbol, UPSTREAM, path, raw, "linked-target" if linked_target else "frozen-object",
            "analysis/link_identity/code_windows.json#" + w["name"], digest if linked_target else "")
        print(f"MS-DOS path lineage: {symbol}, {extent} bytes, {nr} relocations", flush=True)
