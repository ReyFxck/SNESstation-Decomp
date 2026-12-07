fioOpen = 0x19cfc0;
fioRead = 0x19d120;
fioClose = 0x19d090;
memcmp = 0x19c458;
S9xReset = 0x115b58;
_Z15S9xSetSoundMuteh = 0x17487c;
CPU = 0x345340;
Registers = 0x3453a8;
Settings = 0x3454e0;
S9xSetCPU = 0x15ad6c;
Memory = 0x34e2b0;
PPU = 0x35b788;
S9xSetPPU = 0x159268;
IPPU = 0x35c268;
IAPU = 0x345498;
APURegisters = 0x3454d8;
APU = 0x3453b8;
S9xSetAPUTimer = 0x10b72c;
memmove = 0x19c4a0;
S9xSetAPUDSP = 0x10ad48;
_ZN7CMemory11FixROMSpeedEv = 0x1535c0;
S9xFixColourBrightness = 0x1591a8;
_Z28S9xFixSoundAfterSnapshotLoadv = 0x174350;
ICPU = 0x345318;
_Z12S9xSetPCBasej = 0x1ac024;
s7r = 0x413508;
rtc_f9 = 0x423548;
S9xSetSA1 = 0x15e40c;
SA1Registers = 0x345ae8;
SRAM = 0x34e298;
fioLseek = 0x19d360;
S9xFixSA1AfterSnapshotLoad = 0x15db74;
SECTIONS {
 .text 0x1728d4 : { *(.text) }
 .rodata 0x1b8390 : { *(.rodata) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.data*) *(.bss*) *(.gcc_except_table*) }
}
S9xOpcodesM1X1 = 0x3367f8;
S9xOpcodesM1X0 = 0x336bf8;
S9xOpcodesM0X1 = 0x3373f8;
S9xOpcodesM0X0 = 0x336ff8;
