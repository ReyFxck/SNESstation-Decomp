"""Preserve and compile the archived CMemory Init/Deinit PS2 adaptation."""
import hashlib
import re
import subprocess

from compare_elf_functions import ELFFile
from objdump_listing_to_binary import rebuild_listing_range
from preserved_snes9x import CORE, ROOT, preserved_source


def verify(snes, build, add, normalized_target):
    preserved_source("MEMMAP.CPP")
    layout = snes.BUILD / "ps2-headers"
    inc = ["-I" + str(i) for i in (snes.BUILD / "compat",
           snes.REF / "newlib-1.10.0-bac0006c-headers", layout,
           layout / "unzip", snes.REF / "snes9x-1.41-1-zlib")]
    # Recover both memory initialization methods from the pinned archive.
    # All eleven allocations are guarded in the PS2 port; Deinit retains
    # only the unchanged two-call tail. The real C++ bodies are in src/.
    src=CORE/"MEMMAP.CPP"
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
    dest=build/"memory-init-src.o"
    subprocess.run([str(snes.CXX),*[f for f in snes.FLAGS if f!="-mlong64"],"-DZLIB",*inc,"-c",str(canonical),"-o",str(dest)],check=True)
    elf=ELFFile(dest)
    # Providers reconstructed from the complete target listing; the two
    # functions reside contiguously, and the Deinit call is resolved locally.
    providers={"IPPU":0x35c268,"Memory":0x34e2b0,"SuperFX":0x35b770,
               "ROM":0x34e29c,"RegRAM":0x34e2a0,"SRAM":0x34e298,
               "memset":0x19c39c,"malloc":0x19e4b4,
               "_ZN7CMemory12FreeSDD1DataEv":0x151360,"_ZN7CMemory4SafeEPKc":0x150f54}
    script=build/"memory-init-src.ld"
    script.write_text("".join(f"PROVIDE({n} = {v:#x});\n" for n,v in providers.items())+
        "SECTIONS { .text 0x151074 : { *(.text) } /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) *(.eh_frame*) } }\n")
    linked=build/"memory-init-src.elf"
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
        add(addr,name,src,canonical,raw,"linked-target",listing.relative_to(ROOT).as_posix(),hashlib.sha256(target).hexdigest())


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
