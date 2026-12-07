driver = 0x1bb2c0;
font = 0x1bb748;
load_textures = 0x1019a8;
cdvd_stop = 0x19c0d0;
draw = 0x101b64;
wait_frame = 0x101e8c;
_ZN6Driver7scissorEiiii = 0x199ef8;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
_Znwj = 0x1a9e88;
_ZN6DriverC1Ev = 0x198cc8;
_ZdlPv = 0x1a90f8;
_Unwind_Resume = 0x1a5ac0;
SECTIONS {
 .text 0x103b34 : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
