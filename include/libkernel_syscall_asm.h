#ifndef LIBKERNEL_SYSCALL_ASM_H
#define LIBKERNEL_SYSCALL_ASM_H

/* Historical kernel.S SYSCALL instruction sequence. File-scope assembler
 * avoids a compiler-generated prologue, return-value move or delay slot.
 * Use a private address-named symbol in each recovered object; the existing
 * canonical kernel.S retains ownership of the historical public names.
 */
#define EE_KERNEL_SYSCALL(name, number) \
    __asm__(".text\n.set push\n.set noreorder\n.align 4\n" \
            ".globl " #name "\n.type " #name ",@function\n" \
            ".ent " #name "\n" #name ":\n" \
            "li $3," #number "\nsyscall\njr $31\nnop\n" \
            ".end " #name "\n.size " #name ",.-" #name "\n.set pop\n")

#endif
