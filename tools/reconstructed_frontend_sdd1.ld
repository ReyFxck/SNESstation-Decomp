Memory = 0x34e2b0;
free_sdd = 0x151360;
path_split = 0x105ae8;
path_make = 0x1059cc;
strncmp = 0x19c458;
strcpy = 0x19c528;
strcat = 0x19c3d4;
fioOpen = 0x19cfc0;
fioLseek = 0x19d360;
fioRead = 0x19d120;
fioClose = 0x19d090;
malloc = 0x19e4b4;
free = 0x19e784;
compare = 0x105e38;
qsort = 0x1080cc;
star = 0x1b0fd0;
soc = 0x1b0ff0;
sfa = 0x1b0fe0;
idx = 0x1b1000;
dat = 0x1b1010;
SECTIONS {
 .text 0x105e48 : { *(.text) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
