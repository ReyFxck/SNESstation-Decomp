/* Newlib 1.10.0 rand.c, PS2 global-state adaptation.
 * See third_party/historical_refs/newlib-1.10.0-bac0006c-stdlib/rand.c
 * and the adjacent newlib-1.10.0-bac0006c-headers/COPYING.NEWLIB.
 *
 * Body fragment: SNES_RAND_STATE is an unsigned 64-bit lvalue. The real
 * target uses its single global, not the portable model's state pointer.
 * The historical multiplier and return expression are kept unchanged.
 */
#ifndef SNES_RAND_STATE
#error "SNES_RAND_STATE must name the generator state"
#endif
  /* This multiplier was obtained from Knuth, D.E., "The Art of
     Computer Programming," Vol 2, Seminumerical Algorithms, Third
     Edition, Addison-Wesley, 1998, p. 106 (line 26) & p. 108 */
  SNES_RAND_STATE =
     SNES_RAND_STATE * __extension__ 6364136223846793005LL + 1;
  return (int)((SNES_RAND_STATE >> 32) & 0x7fffffff);
#undef SNES_RAND_STATE
