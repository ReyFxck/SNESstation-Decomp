config = 0x1ebd40;
path = 0x1b1020;
sound = 0x1b1038;
enable = 0x1b1048;
stereo = 0x1b1050;
rate = 0x1b1058;
alt = 0x1b1060;
pad = 0x1b1070;
shoulders = 0x1b1080;
display = 0x1b1090;
framerate = 0x1b10a8;
screen = 0x1b10b8;
guix = 0x1b10c8;
guiy = 0x1b10d8;
palx = 0x1b10e8;
paly = 0x1b10f8;
ntscx = 0x1b1108;
ntscy = 0x1b1118;
_ZN7IniFileC1Ev = 0x10421c;
_ZN7IniFileD1Ev = 0x104358;
_ZN7IniFile4loadEPKc = 0x104234;
_ZN7IniFile3getEPKcS1_Pc = 0x104418;
strtol = 0x19eb80;
_Unwind_Resume = 0x1a5ac0;
SECTIONS {
 .text 0x1060dc : { *(.text) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.rodata*) *(.gcc_except_table*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
