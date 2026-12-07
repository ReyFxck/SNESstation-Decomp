/* Original addresses for the archived SPC700 interpreter's prefix. */
String = 0x345060;
sprintf = 0x19e3d0;
S9xMessage = 0x1056b0;
APU = 0x3453b8;
S9xExit = 0x1018fc;
IAPU = 0x345498;
APURegisters = 0x3454d8;
_Z14S9xAPUGetByteZh = 0x1ac994;
_Z14S9xAPUSetByteZhh = 0x1aca50;
Int8 = 0x35b758;
Int16 = 0x35b75a;
Work8 = 0x35b750;
_Z13S9xAPUGetBytej = 0x1acb3c;
_Z13S9xAPUSetBytehj = 0x1acbf0;
Settings = 0x3454e0;
ICPU = 0x345318;
CPU = 0x345340;
Work16 = 0x35b752;
Int32 = 0x35b760;
Work32 = 0x35b754;
W1 = 0x35b743;
S9xGetAPUDSP = 0x10b7f8;
S9xSetAPUControl = 0x10b564;
S9xSetAPUDSP = 0x10ad48;
SECTIONS { .text 0x1780fc : { *(.text) } .rodata 0x1b84b8 : { *(.rodata) } /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }
