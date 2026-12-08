audio_volume = 0x10773c;
_ZN6Driver4syncEv = 0x1998f8;
driver = 0x1baf08;
settings = 0x3454e0;
_ZN6Driver5alphaEi = 0x199aa8;
_ZN6Driver4rectEiiiiii = 0x19adf8;
_ZN6Driver4vramEv = 0x199198;
gfx = 0x35d480;
_ZN6Driver6uploadEjiiiiPvii = 0x199f88;
_ZN6Driver7textureEjiiiiiiii = 0x19a588;
_ZN6Driver12draw_textureEiiiiiiiiij = 0x19b028;
padGetState = 0x1a88a8;
padRead = 0x1a8864;
card_ready = 0x1ebaec;
sram_enabled = 0x34e2d4;
state_path = 0x1057fc;
fioOpen = 0x19cfc0;
mcGetInfo = 0x1a0a68;
mcSync = 0x1a1974;
font = 0x1baf20;
low_space = 0x1b08d8;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
_ZN6Driver4swapEv = 0x199268;
_ZN6Driver6vblankEv = 0x1991e8;
_ZN6Driver4doneEv = 0x199208;
fioClose = 0x19d090;
save_state = 0x1711e8;
no_state = 0x1b0910;
load_state = 0x17124c;
low_sram = 0x1b0930;
sram_path = 0x105750;
save_sram = 0x1534b8;
memory = 0x34e2b0;
no_sram = 0x1b0968;
load_sram = 0x153354;
calibrate_game = 0x1008dc;
title = 0x1b0988;
item0 = 0x1b09a0;
item1 = 0x1b09b0;
item2 = 0x1b09c0;
item3 = 0x1b09d0;
item4 = 0x1b09e0;
item5 = 0x1b09f0;
item6 = 0x1b0a08;
quit_flag = 0x1bbd44;
SECTIONS {
 .text 0x100e78 : { *(.text) }
 .rodata 0x1b0a10 : { *(.rodata*) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
