/* Historical PS2 EE kernel.S SYSCALL shape, retained in the canonical
 * translation unit. Original macro: src/ps2/kernel.S.
 * Target listing: analysis/functions/libkernel_syscalls_0019ce60.asm.
 * Syscall number belongs in $3 (v1), not $2 (v0, return value).
 * The wrappers are assembly, not recovered original C.
 */
#include "libkernel_syscall_asm.h"

EE_KERNEL_SYSCALL(syscall_0xCC, -52);
EE_KERNEL_SYSCALL(syscall_0x40, 64);
EE_KERNEL_SYSCALL(syscall_0x41, 65);
EE_KERNEL_SYSCALL(syscall_0xBD, -67);
EE_KERNEL_SYSCALL(syscall_0x44, 68);
EE_KERNEL_SYSCALL(syscall_0x64, 100);
EE_KERNEL_SYSCALL(syscall_0x98, -104);
EE_KERNEL_SYSCALL(syscall_0x76, 118);
EE_KERNEL_SYSCALL(syscall_0x77, 119);
EE_KERNEL_SYSCALL(syscall_0x79, 121);
EE_KERNEL_SYSCALL(syscall_0x7A, 122);
