APU = 0x3453b8;
SoundData = 0x34db50;
so = 0x3ab718;
IAPU = 0x345498;
Settings = 0x3454e0;
MixBuffer = 0x3d2e48;
__floatdisf = 0x1a1b98;
fptodp = 0x1a3340;
dpmul = 0x1a3680;
__fixunsdfdi = 0x1a1c98;
__muldi3 = 0x1a1b20;
_Z13S9xSetEnvRateP7Channelmii = 0x173e6c;
_Z13S9xAPUSetEndXi = 0x173e4c;
_Z11DecodeBlockP7Channel = 0x174fe4;
_Z20S9xAPUSetEndOfSampleiP7Channel = 0x173dfc;
SECTIONS {
 .text 0x175300 : { *(.text) }
 .rodata 0x1b83f0 : { *(.rodata) }
 .bss 0x42ecc0 (NOLOAD) : { *(.bss) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.data*) *(.gcc_except_table*) }
}
