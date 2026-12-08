memalign = 0x19e698;
released = 0x1bb2cc;
directory_buffer = 0x427010;
state = 0x1bb2c0;
skip_mode = 0x1bb87c;
config = 0x1ebd40;
_ZN6Driver4modeEiiiiiiiiii = 0x198d78;
load_textures = 0x1019a8;
_ZN6Driver5ztestEi = 0x199b80;
count_files = 0x103c7c;
current_path = 0x1bb340;
flush_cache = 0x19c0d0;
draw = 0x101b64;
font = 0x1bb748;
inactive_msg = 0x1b0a78;
_ZN4Font5printEiiiiyiPKc = 0x19b948;
wait_frame = 0x101e8c;
header_left = 0x1bb2f0;
header_right = 0x1bb2d0;
_ZN6Driver7scissorEiiii = 0x199ef8;
footer = 0x1b0ac0;
is_dir = 0x103cb0;
selected = 0x1bb2c8;
list_y = 0x1bb2c4;
names = 0x427018;
folder = 0x1b0af8;
empty_list = 0x1b0a98;
padGetState = 0x1a88a8;
filename = 0x103cd4;
padRead = 0x1a8864;
fptodp = 0x1a3340;
dpsub = 0x1a3610;
dptofp = 0x1a3cc0;
device_menu = 0x1029c4;
credits_size = 0x2ec1f4;
credits_blob = 0x2ebc30;
credits = 0x103b34;
options = 0x103314;
dpadd = 0x1a35b0;
msg0 = 0x1b0b00;
puts = 0x19e414;
msg1 = 0x1b0b18;
slash = 0x1b0b30;
strcat = 0x19c3d4;
msg2 = 0x1b0b38;
select_file = 0x103d90;
msg3 = 0x1b0b70;
release = 0x19e784;
msg4 = 0x1b0b88;
_Znwj = 0x1a9e88;
_ZN6DriverC1Ev = 0x198cc8;
_ZdlPv = 0x1a90f8;
_Unwind_Resume = 0x1a5ac0;
SECTIONS {
 .text 0x102ab0 : { *(.text) }
 .rodata 0x1b0ba0 : { *(.rodata*) }
 /DISCARD/ : { *(.data*) *(.bss*) *(.reginfo) *(.mdebug*) *(.comment) *(.pdr) *(.eh_frame*) *(.gcc_except_table*) }
}
