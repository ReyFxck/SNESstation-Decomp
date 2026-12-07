ENTRY(_SifSendCmd)

PROVIDE(FlushCache = 0x0019ceb0);
PROVIDE(SifSetDma = 0x0019cee0);
PROVIDE(SifSetReg = 0x0019cef0);
PROVIDE(SifGetReg = 0x0019cf00);
PROVIDE(SifWriteBackDCache = 0x0019cf10);
PROVIDE(DIntr = 0x0019f018);
PROVIDE(EIntr = 0x0019f060);
PROVIDE(AddDmacHandler = 0x0019f5a0);
PROVIDE(RemoveDmacHandler = 0x0019f5b0);
PROVIDE(iSifSetDma = 0x0019f5e0);
PROVIDE(SifSetDChain = 0x0019f5f0);
PROVIDE(EnableDmac = 0x0019fb00);
PROVIDE(DisableDmac = 0x0019fb78);
PROVIDE(iSifSetDChain = 0x0019fd10);

SECTIONS
{
  .text.cmd 0x0019f138 : {
    sif_cmd_send.o(.text)
    sif_cmd_main.o(.text)
    sif_cmd_addhandler.o(.text)
    sif_sreg_get.o(.text)
  }

  .text.irq 0x0019fbf0 : {
    _sif_cmd_int_handler.o(.text)
  }

  .data 0x00425a88 : {
    sif_cmd_main.o(.data)
  }

  .bss 0x00445180 (NOLOAD) : {
    sif_cmd_main.o(.bss)
    sif_cmd_main.o(COMMON)
  }

  /DISCARD/ : {
    *(.comment)
    *(.mdebug*)
    *(.pdr)
    *(.reginfo)
  }
}
