"""Final-link inputs for verified local PS2 frontend reconstructions.

These are not recovered author files. The existing independent frontier
ledger determines their exact extent, source hash, and evidence class.
"""
from pathlib import Path
import subprocess
import struct

from compare_elf_functions import ELFFile
import reconstructed_frontier

ROOT = Path(__file__).resolve().parents[1]
PS2 = "src/ps2/reconstructed_reference/"

# stem, suffix, address, bytes, relocations, data bytes, rodata provider
FRONTEND = (
    ("gfx", "c", 0x100114, 632, 64, 0, ()),
    ("frame", "cpp", 0x1005ec, 752, 64, 140, ()),
    ("textures", "cpp", 0x1019a8, 348, 39, 64, ()),
    ("panel", "cpp", 0x101b64, 808, 40, 88, ()),
    ("message", "cpp", 0x103b34, 328, 24, 92, ()),
    ("calibrate", "cpp", 0x103dd4, 1004, 58, 64, ()),
    ("load_config", "cpp", 0x1060dc, 996, 91, 88, ()),
    ("save_config", "c", 0x1064c0, 868, 92, 0, ()),
    ("mc", "cpp", 0x10689c, 816, 55, 64, ()),
    ("icon", "c", 0x107358, 544, 35, 0, ()),
    ("calibrate_game", "cpp", 0x1008dc, 1436, 90, 84, ()),
    ("game_menu", "cpp", 0x100e78, 2460, 192, 104, (56,0x1b0a10)),
    ("intro", "cpp", 0x101ef0, 2772, 145, 96, ()),
    ("gui", "cpp", 0x102ab0, 2148, 180, 104, (16,0x1b0ba0)),
    ("options", "cpp", 0x103314, 2080, 149, 96, (88,0x1b0d20)),
    ("ini", "c", 0x104418, 1408, 93, 0, ()),
    ("main", "cpp", 0x104f18, 1944, 220, 92, ()),
    ("mc_browser", "cpp", 0x106ca0, 1720, 75, 92, (16,0x1b1468)),
)

# The compiler emitted distinct .text.NAME sections. The destructor is
# intentionally present in two different original target slots.
FILE_SYNC = (
    ("file-load", 0x104234, 292, 11, ("load_file","destroy")),
    ("file-delete", 0x104358, 192, 9, ("destroy","destroy_delete","format")),
    ("controller-init", 0x104a54, 360, 27, ("controller_init",)),
    ("read-joypad", 0x104bbc, 652, 17, ("read_joypad",)),
    ("sync-speed", 0x105898, 308, 36, ("sync_speed",)),
)


def producers(Producer):
    result = []
    for index, (stem,suffix,address,size,relocations,data,rodata) in enumerate(FRONTEND):
        layout=((".text",size),(".data",data),(".bss",0))
        providers=()
        if rodata:
            layout+=((".rodata",rodata[0]),)
            providers=((".rodata",rodata[1]),)
        stem_object="save-config" if stem=="save_config" else stem
        result.append(Producer(
            "local-"+stem.replace("_","-"), "local-reconstructions/frontend-"+stem_object,
            PS2+"frontend_"+stem+"."+suffix, address,size,0,relocations,layout,providers,
            "v80" if index<10 else "v81", local_kind="hybrid" if stem in ("gui","main") else "c-cpp",
        ))
    for stem,address,size,relocations,parts in FILE_SYNC:
        providers=((".rodata",0x1b0e20),) if stem=="read-joypad" else ()
        layout=((".text",size),(".data",0),(".bss",0)) + (((".rodata",20),) if providers else ())
        result.append(Producer(
            "local-"+stem, "frontend-projections/"+stem, PS2+"frontend_file_sync.c",
            address,size,0,relocations,layout,providers,"v80",
            local_kind="c-cpp", group_target=True,
        ))
    for stem,address,size,relocations,data,group in (
        ("frontend_display",0x10038c,548,47,100,"v80"),
        ("soundux_samples",0x176594,5360,216,96,"v81"),
    ):
        result.append(Producer(
            "mnemonic-"+stem.replace("_","-"), "local-reconstructions/"+stem+"-mnemonic",
            PS2+"assembly/"+stem+"_exact.s", address,size,0,relocations,
            ((".text",size),(".data",data),(".bss",0)),(),group,local_kind="mnemonic",
        ))
    return tuple(result)


def verify(snes, build):
    """Rebuild the existing verified source objects and file-sync projections."""
    cc=snes.CXX.with_name("ee-gcc")
    reconstructed_frontier.verify(cc,snes,build,True)
    work=build/"frontend-projections"
    work.mkdir(parents=True,exist_ok=True)
    original=build/"local-reconstructions/frontend-file-sync.o"
    elf=ELFFile(original)
    for name,address,size,relocations,parts in FILE_SYNC:
        # No selected function may call another selected-but-discarded text
        # section. In particular, the duplicate destructor is independent.
        for member in parts:
            section=next(s for s in elf.sections if s.name==".text."+member)
            rel=next(s for s in elf.sections if s.name==".rel"+section.name)
            for _,info in struct.iter_unpack("<II",elf.data[rel.offset:rel.offset+rel.size]):
                symbol=elf.symbols[info>>8]
                if (symbol.section_index < len(elf.sections)
                        and elf.sections[symbol.section_index].name.startswith(".text")):
                    raise ValueError("unexpected projected local text reference")
        input_obj=original
        if name!="read-joypad":
            input_obj=work/(name+"-no-table.o")
            subprocess.run([str(cc.with_name("ee-objcopy")),"--remove-section",".rodata",
                            str(original),str(input_obj)],check=True)
        script=work/(name+".ld")
        keep=" ".join(f"*(.text.{part})" for part in parts)
        script.write_text(f"SECTIONS {{ .text : {{ {keep} }} .rodata : {{ *(.rodata) }} "
                          "/DISCARD/ : { *(.text*) *(.mdebug*) *(.comment) *(.pdr) } }\n")
        output=work/(name+".o")
        subprocess.run([str(cc.with_name("ee-ld")),"-EL","-r","-T",str(script),
                        str(input_obj),"-o",str(output)],check=True)
        result=ELFFile(output)
        sections={s.name:s for s in result.sections}
        if sections[".text"].size!=size or sections[".rel.text"].size!=8*relocations:
            raise ValueError("projected file-sync object extent drift: "+name)
