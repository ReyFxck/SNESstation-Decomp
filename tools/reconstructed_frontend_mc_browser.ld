memalign = 0x19e698;
load_textures = 0x1019a8;
path1 = 0x1b1350;
mcGetDir = 0x1a1204;
mcSync = 0x1a1974;
path2 = 0x1b1360;
padGetState = 0x1a88a8;
draw = 0x101b64;
driver = 0x1bb2c0;
_ZN6Driver7scissorEiiii = 0x199ef8;
strcpy = 0x19c528;
strrchr = 0x19eaa4;
font = 0x1bb748;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
is_sram = 0x106bcc;
sram = 0x1b1370;
slot_number = 0x106c08;
sprintf = 0x19e3d0;
size_fmt = 0x1b1378;
footer = 0x1b1380;
wait_frame = 0x101e8c;
slot_fmt = 0x1b13c0;
empty = 0x1b13d0;
padRead = 0x1a8864;
fptodp = 0x1a3340;
dpsub = 0x1a3610;
dptofp = 0x1a3cc0;
release = 0x1a90f8;
confirm = 0x1b13f8;
delete_fmt = 0x1b1458;
mcDelete = 0x1a147c;
dpadd = 0x1a35b0;
SECTIONS {
 .text 0x106ca0 : { *(.text) }
 .rodata 0x1b1468 : { *(.rodata*) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
