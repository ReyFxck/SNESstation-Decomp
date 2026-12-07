config = 0x1ebd40;
mc_present = 0x1ebaec;
path = 0x1b1020;
sound = 0x1b1128;
newline = 0x1b1140;
pad = 0x1b1148;
enable = 0x1b1158;
stereo = 0x1b1168;
rate = 0x1b1178;
alt = 0x1b1188;
shoulders = 0x1b11b8;
display = 0x1b11a0;
framerate = 0x1b11c8;
screen = 0x1b11e0;
guix = 0x1b11f8;
guiy = 0x1b1208;
palx = 0x1b1218;
paly = 0x1b1228;
ntscx = 0x1b1238;
ntscy = 0x1b1250;
fioOpen = 0x19cfc0;
fioWrite = 0x19d244;
fioClose = 0x19d090;
strlen = 0x19c5e8;
sprintf = 0x19e3d0;
SECTIONS {
 .text 0x1064c0 : { *(.text) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
