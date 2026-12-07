section_buf = 0x427e18;
section_enum_buf = 0x427f18;
key_enum_buf = 0x428018;
section_fmt = 0x1b0e00;
delimiters = 0x1b0e08;
close_bracket = 0x1b0e10;
equals = 0x1b0e18;
sprintf = 0x19e3d0;
memalign = 0x19e698;
strcpy = 0x19c528;
strtok = 0x19e99c;
strstr = 0x19eaf8;
isspace = 0x19efac;
strlen = 0x19c5e8;
strchr = 0x19c610;
free = 0x19e784;
SECTIONS { .text 0x104418 : { *(.text) } /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) } }
