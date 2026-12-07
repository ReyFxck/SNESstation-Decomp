DAT_0034e2b0 = 0x34e2b0;
memset = 0x19c39c;
C4CosTable = 0x335e50;
C4SinTable = 0x335a50;
SECTIONS { .text 0x10c6f8 : { *(.text) } /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.data*) *(.bss*) *(.gcc_except_table*) } }
