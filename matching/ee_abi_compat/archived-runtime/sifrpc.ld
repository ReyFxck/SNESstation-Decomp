ENTRY(SifBindRpc)

PROVIDE(iWakeupThread = 0x0019ce60);
PROVIDE(CreateSema = 0x0019ce70);
PROVIDE(DeleteSema = 0x0019ce80);
PROVIDE(iSignalSema = 0x0019ce90);
PROVIDE(WaitSema = 0x0019cea0);
PROVIDE(SifSetReg = 0x0019cef0);
PROVIDE(SifGetReg = 0x0019cf00);
PROVIDE(SifWriteBackDCache = 0x0019cf10);
PROVIDE(DIntr = 0x0019f018);
PROVIDE(EIntr = 0x0019f060);
PROVIDE(SifSendCmd = 0x0019f264);
PROVIDE(iSifSendCmd = 0x0019f2a0);
PROVIDE(SifInitCmd = 0x0019f304);
PROVIDE(SifExitCmd = 0x0019f510);
PROVIDE(SifAddCmdHandler = 0x0019f544);
PROVIDE(SifGetSreg = 0x0019f57c);

SECTIONS
{
  . = 0x0019c688;
  .text : { *(.text) }

  . = 0x00425a40;
  .data : { *(.data) }

  . = 0x00443940;
  .bss (NOLOAD) : { *(.bss) *(COMMON) }

  /DISCARD/ : {
    *(.comment)
    *(.mdebug*)
    *(.pdr)
  }
}
