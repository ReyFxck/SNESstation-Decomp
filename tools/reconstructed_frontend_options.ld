released = 0x1bb2cc;
padGetState = 0x1a88a8;
draw_panel = 0x101b64;
_ZN6Driver4syncEv = 0x1998f8;
driver = 0x1bb2c0;
font = 0x1bb748;
heading = 0x1b0bb0;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
sound = 0x1b0bc0;
config = 0x1ebd40;
off = 0x1b0bd8;
wait_frame = 0x101e8c;
card_ready = 0x1ebaec;
save_config = 0x1064c0;
on = 0x1b0bd0;
stereo = 0x1b0be0;
stereo_off = 0x1b0c00;
stereo_on = 0x1b0bf8;
rate = 0x1b0c08;
rate2 = 0x1b0c20;
rate1 = 0x1b0c30;
unknown = 0x1b0c38;
rate3 = 0x1b0c28;
decode = 0x1b0c40;
framerate = 0x1b0c58;
fps_off = 0x1b0c78;
fps_on = 0x1b0c70;
region = 0x1b0c80;
pal = 0x1b0c90;
auto_region = 0x1b0ca0;
ntsc = 0x1b0c98;
calibrate = 0x1b0ca8;
card = 0x1b0cc0;
disclaimer = 0x1b0cd8;
skip_off = 0x1b0cf0;
skip_on = 0x1b0ce8;
intro = 0x1b0cf8;
intro_off = 0x1b0d10;
intro_on = 0x1b0d08;
exit_text = 0x1b0d18;
padRead = 0x1a8864;
calibrate_game = 0x103dd4;
browse_card = 0x106ca0;
SECTIONS {
 .text 0x103314 : { *(.text) }
 .rodata 0x1b0d20 : { *(.rodata*) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) }
}
