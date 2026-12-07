ENTRY(fioOpen)

PROVIDE(fioInit = 0x0019f600);
PROVIDE(_fio_intr = 0x0019f6e8);
PROVIDE(WaitSema = 0x0019cea0);
PROVIDE(iSignalSema = 0x0019ce90);
PROVIDE(SifCallRpc = 0x0019c7b0);
PROVIDE(SifWriteBackDCache = 0x0019cf10);
PROVIDE(memcpy = 0x0019c364);
PROVIDE(strncpy = 0x0019c550);

PROVIDE(_fio_init = 0x00425ab0);
PROVIDE(_fio_completion_sema = 0x00426e44);
PROVIDE(_fio_block_mode = 0x00426e48);
PROVIDE(_fio_cd = 0x00450310);
PROVIDE(_fio_intr_data = 0x00450340);
PROVIDE(_fio_recv_data = 0x004503c0);

SECTIONS
{
  . = 0x0019cfc0;
  .text : { *(.text) }
  /DISCARD/ : { *(.data) *(.bss) *(COMMON) *(.comment) *(.mdebug*) *(.pdr) }
}
