driver = 0x1baf08;
font = 0x1baf20;
config = 0x1ebd40;
mode_value = 0x427000;
width_value = 0x427004;
height_value = 0x427008;
released = 0x1bb2cc;
text = 0x1b0890;
padGetState = 0x1a88a8;
padRead = 0x1a8864;
save_config = 0x1064c0;
_ZN6Driver4lineEiiiiii = 0x19a748;
_ZN6Driver4rectEiiiiii = 0x19adf8;
_ZN6Driver5alphaEi = 0x199aa8;
_ZN6Driver8positionEii = 0x199070;
_ZN6Driver4syncEv = 0x1998f8;
_ZN6Driver4swapEv = 0x1991b0;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
SECTIONS {
 .text 0x1008dc : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
