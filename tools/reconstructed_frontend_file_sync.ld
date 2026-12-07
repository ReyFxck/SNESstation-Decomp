vtable = 0x426c28;
release = 0x19e784;
delete_obj = 0x1a90f8;
fmt = 0x1b0df8;
fioOpen = 0x19cfc0;
fioLseek = 0x19d360;
fioClose = 0x19d090;
fioRead = 0x19d120;
memalign = 0x19e698;
memset = 0x19c39c;
memory = 0x34e2b0;
ippu = 0x35c268;
skip_frames = 0x34551c;
latch = 0x1baf18;
period_value = 0x1bbd54;
period_previous = 0x1bbd50;
period_counter = 0x1bbd48;
audio_active = 0x1ebd40;
audio_arg0 = 0x1ebae4;
audio_arg1 = 0x1ebae0;
audio_state = 0x1eab80;
volume_state = 0x1bbd80;
volume_work = 0x1d3480;
mix_audio = 0x176578;
set_volume = 0x1078f8;
padInit = 0x1a8484;
mtap_init = 0x108a9c;
mtap_open = 0x108bfc;
mtap_get = 0x108ce4;
padPortOpen = 0x1a8690;
pad_open = 0x1049f0;
pad_buffers = 0x1bbc38;
multitap_active = 0x428118;
padGetState = 0x1a88a8;
padRead = 0x1a8864;
swap_buttons = 0x1ebd44;
soft_reset = 0x345501;
SECTIONS {
 .text.controller 0x104a54 : { *(.text.controller_init) }
 .text.joy 0x104bbc : { *(.text.read_joypad) }
 .rodata 0x1b0e20 : { *(.rodata) }
 .text.load 0x104234 : { *(.text.load_file) *(.text.destroy) }
 .text.delete 0x104394 : { *(.text.destroy_delete) *(.text.format) }
 .text.sync 0x105898 : { *(.text.sync_speed) }
 /DISCARD/ : { *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) }
}
