/*
 * SNES Station v0.23 WIP reconstruction
 * Original function VA: 0x00104e7c
 *
 * Status: PGEN 2004 peer implementation with target-specific return adaptation.
 * Archived at third_party/historical_refs/pgen-2004-source/ps2/pgen.cpp.
 * The original PGEN code preserves the SifLoadModuleBuffer result; the
 * target instead leaves the SifFreeIopHeap result in the return register.
 * The local frontier gate links all five providers and verifies all 156 bytes.
 */

#include <stdint.h>

typedef struct SifDmaTransfer {
    const void *src;
    void *dest;
    int size;
    int attr;
} SifDmaTransfer_t;

/* Provisional names independently identified from call behaviour. */
extern void *SifAllocIopHeap(int size);                 /* 0x0019d63c */
extern int   SifSetDma(SifDmaTransfer_t *dmat, int len);/* 0x0019cee0 */
extern int   SifDmaStat(int id);                        /* 0x0019ced0 */
extern int   SifLoadModuleBuffer(void *ptr, int arg_len,
                                 const char *args);      /* 0x0019d620 */
extern int   SifFreeIopHeap(void *ptr);                 /* 0x0019d6b8 */

int loadModuleBuffer(const void *buffer, int size, int argc, const char *argv)
{
	void *iopMem;
	SifDmaTransfer_t dmaTrans;
	int i;

	iopMem = SifAllocIopHeap(size);

	dmaTrans.src = buffer;
	dmaTrans.dest = iopMem;
	dmaTrans.size = size;
	dmaTrans.attr = 0;
	i = SifSetDma(&dmaTrans, 1);
	while(SifDmaStat(i) >= 0);

	SifLoadModuleBuffer(iopMem, argc, argv);

	return SifFreeIopHeap(iopMem);
}
