so = 0x3ab718;
SoundData = 0x34db50;
Echo = 0x3ab748;
EchoBuffer = 0x3e2e48;
MixBuffer = 0x3d2e48;
Settings = 0x3454e0;
right_samples = 0x1bbd80;
left_samples = 0x1d3480;
Z = 0x3f2e68;
Loop = 0x3f2e70;
FilterTaps = 0x3f2e48;
memset = 0x19c39c;
_Z9MixStereoi = 0x175300;
_Z7MixMonoi = 0x175cb4;
SECTIONS {
 .text 0x176594 : { *(.text) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.data*) *(.gcc_except_table*) }
}
