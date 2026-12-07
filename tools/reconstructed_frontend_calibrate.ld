driver = 0x1bb2c0;
font = 0x1bb748;
config = 0x1ebd40;
released = 0x1bb2cc;
text = 0x1b0db0;
clear_panel = 0x101b04;
padGetState = 0x1a88a8;
padRead = 0x1a8864;
save_config = 0x1064c0;
_ZN6Driver4lineEiiiiii = 0x19a748;
_ZN6Driver8positionEii = 0x199070;
_ZN6Driver4syncEv = 0x1998f8;
_ZN6Driver4swapEv = 0x1991b0;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
SECTIONS {
 .text 0x103dd4 : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
