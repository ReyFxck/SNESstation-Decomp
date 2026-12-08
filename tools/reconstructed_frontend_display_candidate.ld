/* Original provider addresses for the non-byte-identical display candidate. */
state = 0x1baf08;
mode_value = 0x427000;
width_value = 0x427004;
height_value = 0x427008;
_ZN6Driver5setupEv = 0x1990f8;
_ZN6Driver5clearEi = 0x19a580;
_ZN6Driver5alphaEi = 0x199aa8;
_ZN6Driver5ztestEi = 0x199b80;
font_img = 0x1bb31c;
font = 0x1baf20;
_ZN4Font6uploadEP5Imagejiii = 0x19b7f0;
_ZN6Driver4syncEv = 0x1998f8;
config = 0x1ebd40;
_ZN6Driver4modeEiiiiiiiiii = 0x198d78;
_Znwj = 0x1a9e88;
_ZN6DriverC1Ev = 0x198cc8;
_ZdlPv = 0x1a90f8;
_Unwind_Resume = 0x1a5ac0;
SECTIONS {
 .text 0x10038c : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
