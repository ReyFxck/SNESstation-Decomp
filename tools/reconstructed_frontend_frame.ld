driver = 0x1baf08;
font = 0x1baf20;
settings = 0x3454e0;
gfx = 0x35d480;
ippu = 0x35c268;
memory = 0x34e2b0;
fmt = 0x1b0880;
latch = 0x1baf18;
period_value = 0x1bbd54;
period_counter = 0x1bbd48;
sprintf = 0x19e3d0;
_ZN6Driver4syncEv = 0x1998f8;
_ZN6Driver5alphaEi = 0x199aa8;
_ZN6Driver4rectEiiiiii = 0x19adf8;
_ZN6Driver4vramEv = 0x199198;
_ZN6Driver6uploadEjiiiiPvii = 0x199f88;
_ZN6Driver7textureEjiiiiiiii = 0x19a588;
_ZN6Driver12draw_textureEiiiiiiiiij = 0x19b028;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
_ZN6Driver4swapEv = 0x199268;
_ZN6Driver6vblankEv = 0x1991e8;
_ZN6Driver4doneEv = 0x199208;
_ZN6Driver6activeEv = 0x1991f8;
_ZN6Driver4flipEv = 0x199290;
SECTIONS {
 .text 0x1005ec : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
