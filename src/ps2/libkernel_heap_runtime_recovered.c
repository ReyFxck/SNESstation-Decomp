#include <stdint.h>
#include "../../include/ps2_libkernel_recovered.h"

/*
 * DIntr/EIntr: historical PS2LIB glue.c (Marcus R. Brown, 2003), preserved
 * in third_party/historical_refs/ps2lib-kernel-lineage/glue.c.
 * The EE compiler's -Os profile reproduces the original instructions.
 * The host-only branch is a behavioral model for syntax/testing.
 */
#if defined(__mips__)
/* Target: 0x0019f018. */
int DIntr(void)
{
    int eie, res;

    __asm__ volatile ("mfc0\t%0, $12" : "=r" (eie));
    eie &= 0x10000;
    res = eie != 0;

    if (!eie)
        return 0;

    __asm__ (".p2align 3");
    do {
        __asm__ volatile ("di");
        __asm__ volatile ("sync.p");
        __asm__ volatile ("mfc0\t%0, $12" : "=r" (eie));
        eie &= 0x10000;
    } while (eie);

    return res;
}

__asm__(".p2align 3");
/* Target: 0x0019f060. */
int EIntr(void)
{
    int eie;
    __asm__ volatile ("mfc0\t%0, $12" : "=r" (eie));
    eie &= 0x10000;
    __asm__ volatile ("ei");
    return eie != 0;
}
#else
static int host_interrupt_enabled = 1;
int DIntr(void)
{
    int was_enabled = host_interrupt_enabled;
    host_interrupt_enabled = 0;
    return was_enabled;
}
int EIntr(void)
{
    int was_enabled = host_interrupt_enabled;
    host_interrupt_enabled = 1;
    return was_enabled;
}
#endif

/* Target: 0x0019f5c0, historical kernel.S syscall 0x3e. */
ee_addr32_t EndOfHeap_0019f5c0(void)
{
#if defined(__mips__)
    register uint32_t v0 __asm__("$2");
    register uint32_t v1 __asm__("$3") = 0x3eu;
    __asm__ volatile("syscall" : "=r"(v0), "+r"(v1) : : "memory");
    return v0;
#else
    return UINT32_MAX;
#endif
}

/* Target: 0x0019e474, historical PS2LIB alloc.c _heap_mem_fit.
 * Retain the separately named model; the historical malloc object actually
 * supplies this function in the exact executable. PS2LIB size_t is 32-bit.
 */
typedef struct heap_mem_header {
    void *ptr;
    uint32_t size;
    struct heap_mem_header *prev;
    struct heap_mem_header *next;
} heap_mem_header_t;

void *HeapFindBlock_0019e474(void *head, uint32_t size)
{
    heap_mem_header_t *prev_mem = head;
    uint32_t prev_top, next_bot;

    while (prev_mem != NULL) {
        if (prev_mem->next != NULL) {
            prev_top = (uint32_t)(uintptr_t)prev_mem->ptr + prev_mem->size;
            next_bot = (uint32_t)(uintptr_t)prev_mem->next - prev_top;
            if (next_bot >= size)
                return prev_mem;
        }
        prev_mem = prev_mem->next;
    }
    return prev_mem;
}
