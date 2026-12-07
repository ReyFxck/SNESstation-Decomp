ENTRY(_heap_mem_fit)

PROVIDE(ps2_sbrk = 0x0019f078);
PROVIDE(memset = 0x0019c39c);

SECTIONS
{
  . = 0x0019e474;
  .text : { *(.text) }

  /* F_malloc owns the three allocator globals in this exact target order. */
  . = 0x00425a74;
  .alloc_globals (NOLOAD) :
  {
    *(.data)
    *(.sdata)
    *(.bss)
    *(.sbss)
    *(COMMON)
  }

  /DISCARD/ : { *(.comment) *(.mdebug*) *(.pdr) }
}
