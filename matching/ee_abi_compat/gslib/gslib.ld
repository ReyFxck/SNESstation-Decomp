PROVIDE(FlushCache = 0x19ceb0); PROVIDE(iFlushCache = 0x19cec0);
PROVIDE(free = 0x19e784); PROVIDE(memalign = 0x19e698);
PROVIDE(memcpy = 0x19c364); PROVIDE(puts = 0x19e414);
SECTIONS {
  .text 0x198c58 : { gsDriver-recompiled.o(.text) gsPipe-recompiled.o(.text) gsFont-recompiled.o(.text) hw-recompiled.o(.text) }
  .text.inline 0x1b0790 : { gsFont-recompiled.o(.gnu.linkonce.t._ZN8gsDriver17getTexSizeFromIntEi) }
  .rodata 0x1ba248 : { gsDriver-recompiled.o(.rodata) gsPipe-recompiled.o(.rodata) gsFont-recompiled.o(.rodata) }
  .data 0x425a28 : { hw-recompiled.o(.data) }
  .bss 0x43ecd0 (NOLOAD) : { gsPipe-recompiled.o(.bss) }
  /DISCARD/ : { *(.pdr) *(.reginfo) *(.mdebug*) *(.comment) *(.note*) }
}
