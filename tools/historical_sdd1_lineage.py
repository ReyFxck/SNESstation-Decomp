"""Regenerate the PS2 S-DD1 pack loader from the pinned Win32 implementation."""
import hashlib
import re
import subprocess

from build_source_tree import set_instruction_section_alignment
from compare_elf_functions import ELFFile
from preserved_snes9x import CORE, ROOT
from run_match_miner import COMMON_FLAGS, PROFILES

UPSTREAM = CORE / "Win32.cpp"
LOCAL = ROOT / "src/ps2/reconstructed_reference/frontend_sdd1.c"
OUTPUT = ROOT / "src/snes9x/historical_reference/sdd1_loader_ps2.c"

def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("S-DD1 historical patch context drift: " + old)
    return text.replace(old, new)

def regenerate():
    archive = UPSTREAM.read_bytes()
    pins = dict((name, digest) for digest, name in
                (line.split(maxsplit=1) for line in (CORE / "SOURCE.sha256").read_text().splitlines()))
    if hashlib.sha256(archive).hexdigest() != pins[UPSTREAM.name]:
        raise ValueError("Win32 source pin drift")
    text = archive.decode("latin-1")
    body = text[text.index("void S9xLoadSDD1Data ()\n"):text.index("\nbool JustifierOffscreen()")]
    body = body.rstrip() + "\n"
    # Declare PS2 buffers with the proved stack geometry. Remove Windows GUI
    # directory overrides and the region-specific pack-selection branches.
    body = once(body, "void S9xLoadSDD1Data ()", "void load_sdd1(void)")
    body = once(body, "    char filename [_MAX_PATH + 1];\n    char index [_MAX_PATH + 1];\n    char data [_MAX_PATH + 1];",
                "    char filename[1025], index[1025], data[1025];\n    char dir[1025], drive[4], name[1025], ext[1025];")
    body = once(body, "Memory.FreeSDD1Data ();", "free_sdd(&Memory);")
    start = body.index("\tif(strlen(GUI.FreezeFileDir)!=0)")
    end = body.index("    strcpy (index, filename);", start)
    body = body[:start] + """    path_split(Memory.ROMFilename,drive,dir,name,ext);
    path_make(filename,drive,dir,0,0);

    if (strncmp (Memory.ROMName, star, 10) == 0)
        strcat (filename, soc);
    else
        strcat (filename, sfa);

""" + body[end:]
    body = once(body, r'"\\SDD1GFX.IDX"', "idx")
    body = once(body, r'"\\SDD1GFX.DAT"', "dat")
    body = once(body, 'FILE *fs = fopen (index, "rb");', "int fs = fioOpen (index, 1);")
    body = once(body, 'fopen (data, "rb")', "fioOpen (data, 1)")
    body, count = re.subn(r'fseek \(fs, 0, SEEK_END\);\s*len = ftell \(fs\);\s*rewind \(fs\);',
                         'len = fioLseek (fs, 0, 2); fioLseek (fs, 0, 0);', body)
    if count != 2:
        raise ValueError("S-DD1 seek count drift")
    body, count = re.subn(r'fread \((Memory\.SDD1(?:Index|Data)), 1, len, fs\);',
                         r'fioRead (fs, \1, len);', body)
    if count != 2 or body.count("fclose (fs);") != 2 or body.count("(uint8 *) malloc") != 2:
        raise ValueError("S-DD1 fileIO read/close/allocation count drift")
    body = body.replace("fclose (fs);", "fioClose (fs);").replace("(uint8 *) malloc", "malloc")
    body = once(body, "free ((char *) Memory.SDD1Index);", "free (Memory.SDD1Index);")
    body = once(body, "Memory.SDD1Index = NULL;", "Memory.SDD1Index = 0;")
    body = once(body, "S9xCompareSDD1IndexEntries);", "compare);")
    # The local ABI scaffold supplies the known CMemory layout and providers.
    preamble = LOCAL.read_text().split("void load_sdd1(void)", 1)[0]
    notice = text[:text.index("#include")].rstrip() + "\n"
    return notice + preamble + body

def verify(cc, build, windows, add):
    expected = regenerate()
    if OUTPUT.read_text() != expected:
        raise ValueError("preserved S-DD1 port differs from historical derivation")
    obj = build / "sdd1-lineage.o"
    linked = obj.with_suffix(".elf")
    subprocess.run([str(cc), *COMMON_FLAGS, *PROFILES["os"],
                    "-c", str(OUTPUT), "-o", str(obj)], check=True)
    elf = ELFFile(obj)
    sym = elf.find_symbol("load_sdd1")
    masks = elf.relocation_masks(sym, sym.size)
    if sym.size != 524 or len(masks) != 43 or not all(m.known for m in masks):
        raise ValueError("S-DD1 historical candidate object drift")
    set_instruction_section_alignment(obj, ".text", 4)
    subprocess.run([str(cc.with_name("ee-ld")), "-EL", "-T",
                    str(ROOT / "tools/reconstructed_frontend_sdd1.ld"),
                    str(obj), "-o", str(linked)], check=True)
    elf = ELFFile(linked)
    sym = elf.find_symbol("load_sdd1")
    raw = elf.symbol_bytes(sym, sym.size)
    w = next(w for w in windows if w["address"] == 0x105e48)
    digest = hashlib.sha256(raw).hexdigest()
    if sym.value != 0x105e48 or len(raw) != w["size"] or w["source_offset"] or w["new_bytes"] != w["size"] or digest != w["raw_sha256"]:
        raise ValueError("S-DD1 historical candidate linked target drift")
    add(0x105e48, "load_sdd1", UPSTREAM, OUTPUT, raw, "linked-target",
        "analysis/link_identity/code_windows.json#" + w["name"], digest)
    print("S-DD1 original loader: 524 linked bytes, 43 relocations", flush=True)
