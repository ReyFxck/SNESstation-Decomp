/* PS2 mathfp ABI compatibility: archived constants and global errno.
 * Derived from pinned Newlib 1.10.0 mathfp sources.
 * See tools/archived_mathfp.py; not part of the canonical aggregate.
 */
#include <float.h>
#include <errno.h>
#undef errno
extern int errno;
#define NUM 3
#define NAN 2
#define INF 1
#define __PI 3.14159265358979323846
#define __PI_OVER_TWO 1.57079632679489661923132
typedef const union { long l; float f; } ufloat;
extern ufloat z_notanum_f;
extern float z_rooteps_f;
extern float frexpf(float, int *);
extern int target_numtest();
#define numtestf target_numtest
#define fabsf __builtin_fabsf

/* @(#)z_sinef.c 1.0 98/08/13 */
/******************************************************************
 * The following routines are coded directly from the algorithms
 * and coefficients given in "Software Manual for the Elementary
 * Functions" by William J. Cody, Jr. and William Waite, Prentice
 * Hall, 1980.
 ******************************************************************/
/******************************************************************
 * sine generator
 *
 * Input:
 *   x - floating point value
 *   cosine - indicates cosine value
 *
 * Output:
 *   Sine of x.
 *
 * Description:
 *   This routine calculates sines and cosines.
 *
 *****************************************************************/


static const float HALF_PI = 1.570796326;
static const float ONE_OVER_PI = 0.318309886;
static const float r[] = { -0.1666665668,
                            0.8333025139e-02,
                           -0.1980741872e-03,
                            0.2601903036e-5 };

static __inline__ __attribute__((always_inline)) float
inline_sinef(float x , int cosine)
{
  int sgn, N;
  float y, XN, g, R, res;
  float YMAX = 210828714.0;

  switch (numtestf (x))
    {
      case NAN:
        errno = EDOM;
        return (x);
      case INF:
        errno = EDOM;
        return (z_notanum_f.f); 
    }

  /* Use sin and cos properties to ease computations. */
  if (cosine)
    {
      y = fabsf (x) + HALF_PI;
      __asm__ __volatile__("" : "+f"(y));
      sgn = 1;
    }
  else
    {
      if (x < 0.0)
        {
          sgn = -1;
          y = -x;
        }
      else
        {
          sgn = 1;
          y = x;
        }
    }

  /* Check for values of y that will overflow here. */
  if (y > YMAX)
    {
      errno = ERANGE;
      return (x);
    }

  /* Calculate the exponent. */
  if (y < 0.0)
    N = (int) (y * ONE_OVER_PI - 0.5);
  else
    N = (int) (y * ONE_OVER_PI + 0.5);

  if (N & 1)
    sgn = -sgn;

  if (cosine)
    XN = (float) N - 0.5;
  else
    XN = (float) N;

  y = fabsf (x) - XN * __PI;

  if (-z_rooteps_f < y && y < z_rooteps_f)
    res = y;

  else
    {
      g = y * y;

      /* Calculate the Taylor series. */
      R = (((r[3] * g + r[2]) * g + r[1]) * g + r[0]) * g;

      /* Finally, compute the result. */
      res = y + y * R;
    }
 
  res *= sgn;

  return (res);
}

/* @(#)z_cosf.c 1.0 98/08/13 */
/******************************************************************
 * Cosine
 *
 * Input:
 *   x - floating point value
 *
 * Output:
 *   cosine of x
 *
 * Description:
 *   This routine returns the cosine of x.
 *
 *****************************************************************/


float
cosf(float x)
{
  return (inline_sinef (x, 1));
}


/* @(#)z_sinf.c 1.0 98/08/13 */
/******************************************************************
 * Sine
 *
 * Input:
 *   x - floating point value
 *
 * Output:
 *   sine of x
 *
 * Description:
 *   This routine returns the sine of x.
 *
 *****************************************************************/


float
sinf(float x)
{
  return (inline_sinef (x, 0));
}

