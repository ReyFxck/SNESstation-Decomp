#ifndef ZLIB_PS2LIB_STDLIB_H
#define ZLIB_PS2LIB_STDLIB_H
/* The target zcalloc passes both uInt arguments directly to PS2LIB.
 * Generic EE size_t is 64-bit and would add four conversion instructions.
 * This source-proof-only header preserves the historical call contract. */
void *calloc(unsigned int, unsigned int);
void free(void *);
#endif
