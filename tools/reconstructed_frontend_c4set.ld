DAT_0034e2b0 = 0x34e2b0;
_DAT_00335938 = 0x335938;
_DAT_0033593a = 0x33593a;
DAT_0033593c = 0x33593c;
DAT_0033593e = 0x33593e;
DAT_00335940 = 0x335940;
DAT_00335942 = 0x335942;
DAT_00335944 = 0x335944;
C41FXVal = 0x335946;
C41FYVal = 0x335948;
C41FAngleRes = 0x33594a;
C41FDist = 0x33594c;
C41FDistVal = 0x33594e;
C4CosTable = 0x335e50;
C4SinTable = 0x335a50;
C4TestPattern = 0x3359d0;
S9xC4ProcessSprites = 0x10d734;
C4DrawWireFrame = 0x10cdcc;
C4Op0D = 0x10c1f8;
C4Op1F = 0x10c094;
C4TransfWireFrame2 = 0x10bbcc;
S9xGetMemPointer = 0x1ab4e8;
memset = 0x19c39c;
memmove = 0x19c4a0;
sqrt = 0x1a06a0;
__muldi3 = 0x1a1b20;
SECTIONS {
 .text 0x10d7dc : { *(.text) }
 .rodata 0x1b192c : { *(.rodata) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.data*) *(.bss*) *(.gcc_except_table*) }
}
