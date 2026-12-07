dir = 0x1b1478;
path = 0x1b1488;
file = 0x1b14a0;
title = 0x1b14c0;
view = 0x1b14d0;
icon = 0x1ebe00;
icon_data = 0x322980;
icon_size = 0x335278;
fioMkdir = 0x19d410;
fioOpen = 0x19cfc0;
fioClose = 0x19d090;
fioLseek = 0x19d360;
fioWrite = 0x19d244;
memset = 0x19c39c;
sprintf = 0x19e3d0;
strcpy = 0x19c528;
set_title = 0x1a1a54;
SECTIONS {
 .text 0x107358 : { *(.text) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
