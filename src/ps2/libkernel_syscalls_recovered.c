/* Historical PS2 EE kernel.S SYSCALL shape, retained in the canonical
 * translation unit. Original macro: src/ps2/kernel.S.
 * Target listing: analysis/functions/libkernel_syscalls_0019fcd0.asm.
 * Syscall number belongs in $3 (v1), not $2 (v0, return value).
 * The wrappers are assembly, not recovered original C.
 */
#include "libkernel_syscall_asm.h"

EE_KERNEL_SYSCALL(syscall_0x16, 22);
EE_KERNEL_SYSCALL(syscall_0x17, 23);
EE_KERNEL_SYSCALL(syscall_0x42, 66);
EE_KERNEL_SYSCALL(syscall_0x45, 69);
EE_KERNEL_SYSCALL(syscall_0x88, -120);
