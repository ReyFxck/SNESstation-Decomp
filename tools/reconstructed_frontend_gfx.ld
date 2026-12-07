gfx = 0x35d480;
hires = 0x345565;
extra = 0x1baf00;
driver = 0x1baf08;
dma_addr = 0x1baf10;
memalign = 0x19e698;
memset = 0x19c39c;
fail = 0x1018fc;
register_callback = 0x1993c8;
handler = 0x100870;
SECTIONS { .text 0x100114 : { *(.text) } /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }
