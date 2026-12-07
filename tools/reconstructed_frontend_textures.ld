pipe = 0x1bb2c0;
font = 0x1bb748;
bg = 0x1bb310;
tex1 = 0x1bb314;
tex2 = 0x1bb318;
font_img = 0x1bb31c;
_ZN6Driver8get_vramEv = 0x199198;
_ZN6Driver6uploadEjiiiiPvii = 0x199f88;
_ZN6Driver5flushEv = 0x19a500;
_ZN6Driver9sync_pipeEv = 0x1998f8;
_ZN4Font11upload_fontEP5Imagejiii = 0x19b7f0;
SECTIONS {
 .text 0x1019a8 : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
