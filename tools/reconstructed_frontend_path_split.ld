strcpy = 0x19c528;
strcat = 0x19c3d4;
strchr = 0x19c610;
strrchr = 0x19eaa4;
slash_text = 0x1b0eb8;
SECTIONS {
  .text 0x105ae8 : { *(.text) }
  /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
