/* Linked S9xPlaySample extent, including the original jump table address. */
SoundData = 0x34db50;
APU = 0x3453b8;
_Z14S9xFixEnvelopeihhh = 0x10b370;
_Z20S9xSetSoundFrequencyii = 0x174728;
IAPU = 0x345498;
_Z13S9xSetEnvRateP7Channelmii = 0x173e6c;
SECTIONS { .text 0x177e6c : { *(.text) } .rodata 0x1b8490 : { *(.rodata) } /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }
