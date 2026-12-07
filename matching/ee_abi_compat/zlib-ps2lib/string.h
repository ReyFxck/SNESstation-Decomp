#ifndef ZLIB_PS2LIB_STRING_H
#define ZLIB_PS2LIB_STRING_H
/* Historical PS2LIB copy lengths are 32-bit, independently of EE size_t. */
void *memcpy(void *, const void *, unsigned int);
void *memset(void *, int, unsigned int);
int memcmp(const void *, const void *, unsigned int);
#endif
