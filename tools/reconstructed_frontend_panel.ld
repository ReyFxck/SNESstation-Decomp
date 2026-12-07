driver = 0x1bb2c0;
clear_panel = 0x101b04;
_ZN6Driver4vramEv = 0x199198;
_ZN6Driver7textureEjiiiiiiii = 0x19a588;
_ZN6Driver12draw_textureEiiiiiiiiij = 0x19b028;
_ZN6Driver4rectEiiiiii = 0x19adf8;
SECTIONS {
 .text 0x101b64 : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
