"""Preserve the archived SPC7110 pack/cache code with the PS2 file API delta.

Compile two disjoint projections of the original translation unit, keeping its
data declarations and original compiler ABI. Verify the full three ledger
partitions after linking all actual target provider addresses.
"""
from pathlib import Path
import hashlib
import re
import subprocess

from compare_elf_functions import ELFFile
from source_provenance import read

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "third_party/historical_refs/snes9x-1.41-1-core/spc7110.cpp"
CHECKED = ROOT / "src/snes9x/historical_reference/spc7110_pack_cache_ps2.cpp"
LEDGER = "analysis/matching/hunt1041-v81-validated-final20.tsv"
ASSEMBLY = ROOT / "matching/candidates/hunt1041_v81_final20_exact.S"
FIO = """extern "C" int fioOpen(const char *,int);
extern "C" int fioClose(int);
extern "C" int fioLseek(int,int,int);
extern "C" int fioRead(int,void *,int);

"""
PROVIDERS = {
    "Memory": 0x34e2b0, "Settings": 0x3454e0, "ROM": 0x34e29c,
    "memcmp": 0x19c458, "memset": 0x19c39c, "memcpy": 0x19c364,
    "printf": 0x19e388, "strcpy": 0x19c528, "strcat": 0x19c3d4,
    "sprintf": 0x19e3d0, "S9xGetSnapshotDirectory": 0x105718,
    "fioOpen": 0x19cfc0, "fioClose": 0x19d090, "fioRead": 0x19d120,
    "fioLseek": 0x19d360, "_Z10_splitpathPKcPcS1_S1_S1_": 0x105ae8,
    "_Z9_makepathPcPKcS1_S1_S1_": 0x1059cc,
    "_Znwj": 0x1a9e88, "_Znaj": 0x1a9f68, "_ZdlPv": 0x1a90f8, "_ZdaPv": 0x1a9118,
    "_Z13Do7110Loggingv": 0x18339c, "__gxx_personality_v0": 0,
}
PACK = (
    (0x1806a4, "_Z14S9xSpc7110Initv", 672, 58),
    (0x180944, "_Z12MovePackDatav", 572, 27),
    (0x180b80, "_Z12ReadPackDatav", 1432, 142),
    (0x181118, "_Z11GetPackDatav", 728, 32),
)
CACHE = (
    (0x182984, "_Z13Load7110IndexPc", 356, 7),
    (0x182ae8, "_Z11SPC7110LoadPc", 476, 40),
    (0x182cc4, "_Z11SPC7110OpenPc", 280, 27),
    (0x182ddc, "_Z11SPC7110GrabPc", 560, 44),
    (0x18300c, "_Z10Del7110Gfxv", 208, 19),
    (0x1830dc, "_Z12Close7110Gfxv", 208, 19),
    (0x1831ac, "_Z11Drop7110Gfxv", 248, 20),
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def replace(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError("SPC7110 archive context drift: " + old)
    return s.replace(old, new)

def load_body(name):
    # The PS2 does not change working directories; construct a device-aware
    # GfxPacks path and use a file descriptor for size/read operations.
    # The unused temp_path arrays are retained for the historical stack layout.
    open_method, grab = name == "Open", name == "Grab"
    text = "// PS2 adaptation of the archived cache " + name.lower() + " function\n"
    text += "void SPC7110" + name + "(char* dirname)\n{\n"
    if name != "Load":
        text += "\tchar temp_path[PATH_MAX];\n"
    text += """\tchar filename[PATH_MAX + 1];
\tchar drive[_MAX_DRIVE + 1];
\tchar dir[_MAX_DIR + 1];
\tchar fname[_MAX_FNAME + 1];
\tchar ext[_MAX_EXT + 1];
\tchar packdir[_MAX_DIR + 1];
"""
    if not open_method:
        text += "\tchar packpath[PATH_MAX + 1];\n"
    text += "\tint i=0;\n\tdecompack=new Pack7110;\n"
    if grab:
        text += "\tint32 buffer_size=1024*1024*cacheMegs;\n"
    text += "\tZeroMemory(decompack, sizeof(Pack7110));\n\tsplitpath (Memory.ROMFilename, drive, dir, fname, ext);\n"
    text += '\tsprintf(packdir,"' + ("GfxPacks/%s" if open_method else "/GfxPacks/%s") + '",dirname);\n\t_makepath(filename,drive,packdir,"index","bin");\n'
    if not open_method:
        text += '\tsprintf(packpath,"%s:/GfxPacks/%s/",drive,dirname);\n'
    text += "\tLoad7110Index(filename);\n"
    if open_method:
        text += "\tfor(i=0;i<MAX_TABLES;i++) decompack->binfiles[i]=NULL;\n\tReadPackData();\n"
    else:
        text += """\tfor(i=0;i<MAX_TABLES;i++)
\t{
\t\tif(decompack->tableEnts[i].table!=0)
\t\t{
\t\t\tchar binname[PATH_MAX];
\t\t\tsprintf(binname,"%s%06X.bin",packpath,decompack->tableEnts[i].table);
\t\t\tint fp=fioOpen(binname,1);
\t\t\tif(fp>=0)
\t\t\t{
\t\t\t\tint size=fioLseek(fp,0,2);
\t\t\t\tfioLseek(fp,0,0);
"""
        alloc = """\t\t\t\tdecompack->binfiles[i]=new uint8[size];
\t\t\t\tfioRead(fp,decompack->binfiles[i],size);
\t\t\t\tfioClose(fp);
"""
        if grab:
            text += "\t\t\t\tif(size<buffer_size)\n\t\t\t\t{\n"
            text += "".join("\t" + line for line in alloc.splitlines(keepends=True))
            text += """\t\t\t\t\tbuffer_size-=size;
\t\t\t\t\tdecompack->tableEnts[i].is_file=false;
\t\t\t\t}
\t\t\t\telse
\t\t\t\t{
\t\t\t\t\tdecompack->binfiles[i]=(uint8*)fp;
\t\t\t\t\tdecompack->tableEnts[i].is_file=true;
\t\t\t\t}
"""
        else:
            text += alloc
        text += "\t\t\t}\n\t\t}\n\t}\n"
    text += "\tCopy7110=&" + {"Load": "MovePackData", "Open": "ReadPackData", "Grab": "GetPackData"}[name] + ";\n"
    text += "\tCleanUp7110=&" + {"Load": "Del7110Gfx", "Open": "Close7110Gfx", "Grab": "Drop7110Gfx"}[name] + ";\n}\n\n"
    return text

def adapted_source():
    original = SOURCE.read_text(encoding="latin1")
    pre = original[:original.index("//Emulate power on state")]
    pack = original[original.index("//Emulate power on state"):original.index('extern "C"{', original.index("void GetPackData()"))]
    # Restore the upstream alternative game-name initialization block; the
    # archived version had switched to osd_GetPackDir().
    start = pack.index("\t/*\n\tif(!strncmp")
    end = pack.index("\n\tif(Settings.SPC7110RTC)", start)
    pack = pack[:start] + pack[start+4:pack.index("\n\t*/", start)] + pack[end:]
    start = pack.index("#ifdef _XBOX", pack.index("if(i==MAX_TABLES)"))
    end = pack.index("\n\t\t\treturn;", start)
    pack = pack[:start] + 'printf("Table Entry %06X:%02X not found\\n", table, s7r.reg4804);' + pack[end:]
    pack = replace(pack, 'FILE* fp=fopen("sp7err.out","a");\n\t\t\tfprintf(fp, "Table Entry %06X:%02X not found\\n", table, s7r.reg4804);\n\t\t\tfclose(fp);',
                   'printf("Table Entry %06X:%02X not found\\n", table, s7r.reg4804);', 2)
    pack = replace(pack, 'fclose((FILE*)(decompack->binfiles[table_age_5]));', 'fioClose((int)(decompack->binfiles[table_age_5]));')
    pack = replace(pack, '(uint8*)fopen(name, "rb")', '(uint8*)fioOpen(name, 1)')
    pack = replace(pack, 'fseek((FILE*)', 'fioLseek((int)', 2)
    pattern = r'fread\(s7r.bank50,1, \(decompack->tableEnts\[decompack->idx\].location\[s7r.reg4804\].size\), \(FILE\*\)(\(?decompack->binfiles\[decompack->idx\]\)?)\);'
    pack, count = re.subn(pattern, r'fioRead((int)\1, s7r.bank50, decompack->tableEnts[decompack->idx].location[s7r.reg4804].size);', pack)
    if count != 2:
        raise ValueError("SPC7110 fread context drift")
    index = original[original.index("bool Load7110Index(char* filename)"):original.index("//Cache 1 load function")]
    for old, new in (("FILE* fp;", "int fp;"), ('fp=fopen(filename, "rb");', "fp=fioOpen(filename, 1);"),
                     ("if(NULL==fp)", "if(fp<0)"), ("fread(buffer, 1, 12,fp);", "if(fioRead(fp, buffer, 12)<12) break;"),
                     ("while(!feof(fp));", "while(1);"), ("fclose(fp);", "fioClose(fp);")):
        index = replace(index, old, new)
    cleanup = original[original.index("//Cache 1 clean up function"):original.index("//emulate a reset.")]
    cleanup = replace(cleanup, "fclose((FILE*)decompack->binfiles[i]);", "fioClose((int)decompack->binfiles[i]);", 2)
    header = """/* PS2 port adaptation from pinned Snes9x 1.41-1 spc7110.cpp.
 * The split profiles preserve the original data layout while isolating the
 * three fully linked target partitions. Do not link both projections together.
 * The original upstream source, including all platform branches, is archived.
 */
"""
    return header + pre + FIO + """#if defined(SPC7110_PROOF_CACHE)
void MovePackData();
void ReadPackData();
void GetPackData();
""" + index + "".join(load_body(n) for n in ("Load", "Open", "Grab")) + cleanup + """
#else
""" + pack + """
#endif
"""

def expected_span(address, size):
    old = next(r for r in read(ROOT / LEDGER) if int(r["address"],16) == address)
    label = f"v81_{address:08x}"
    asm = ASSEMBLY.read_text().split(label + ":",1)[1].split(".size " + label + ",",1)[0]
    raw = b"".join(int(w,16).to_bytes(4,"little") for w in re.findall(r"\.word\s+(0x[0-9a-fA-F]+)",asm))
    if (len(raw) != size or sha(raw) != old["target_span_sha256"] or old["result"] != "MATCH"
            or old["raw_equal"] != "True" or old["differing_bytes"] != "0"):
        raise ValueError("SPC7110 frozen target witness drift")
    return raw

def verify(snes, build, add, normalized_target):
    if CHECKED.read_text() != adapted_source():
        raise ValueError("checked-in SPC7110 adaptation differs from pinned archive recipe")
    inc = [snes.BUILD/"compat", snes.REF/"newlib-1.10.0-bac0006c-headers",
           snes.BUILD/"ps2-headers", snes.REF/"snes9x-1.41-1-zlib"]
    for mode, units, rodata, groups, extra in (
        ("pack", PACK, 0x1b84f0, ((0,2),(2,4)), {"_Z11SPC7110LoadPc":0x182ae8}),
        ("cache", CACHE, 0x1b8818, ((0,7),), {sym:addr for addr,sym,_,_ in PACK}),
    ):
        dest = build / ("spc7110-"+mode+".o")
        defines = ["-DSPC7110_PROOF_CACHE"] if mode == "cache" else []
        subprocess.run([str(snes.CXX), *snes.FLAGS, "-DZLIB", *defines,
                        *("-I"+str(i) for i in inc), "-c", str(CHECKED), "-o", str(dest)], check=True)
        elf = ELFFile(dest)
        for begin,end in groups:
            address = units[begin][0]
            raw = expected_span(address, sum(u[2] for u in units[begin:end]))
            pos = 0
            for addr,sym,size,relocs in units[begin:end]:
                if len(elf.relocation_masks(elf.find_symbol(sym),size)) != relocs:
                    raise ValueError("SPC7110 relocation count drift: "+sym)
                normalized_target(elf, sym, raw[pos:pos+size])
                pos += size
        script = build / ("spc7110-"+mode+".ld")
        script.write_text(
            "".join(f"{sym} = {addr:#x};\n" for sym,addr in (PROVIDERS|extra).items()) +
            f"SECTIONS {{ .text {units[0][0]:#x} : {{ *(.text) }} .rodata {rodata:#x} : {{ *(.rodata) }} "
            ".data 0x4134e8 : { *(.data) } .bss 0x43ecc0 : { *(.bss) *(COMMON) } "
            "/DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame) } }\n")
        linked = build / ("spc7110-"+mode+".elf")
        subprocess.run([str(snes.CXX.with_name("ee-ld")), "-EL", "-T", str(script),
                        str(dest), "-o", str(linked)], check=True)
        final = ELFFile(linked)
        for begin,end in groups:
            group = units[begin:end]
            chunks = []
            for addr,sym,size,_ in group:
                fs = final.find_symbol(sym)
                if fs.value != addr or fs.size != size:
                    raise ValueError("SPC7110 linked extent drift: "+sym)
                chunks.append(final.symbol_bytes(fs,size))
            raw = b"".join(chunks)
            address = group[0][0]
            expected = expected_span(address,len(raw))
            if raw != expected:
                raise ValueError("SPC7110 full linked partition drift: "+hex(address))
            add(address, "+".join(u[1] for u in group), SOURCE, CHECKED, raw,
                "linked-target", LEDGER, sha(expected))
