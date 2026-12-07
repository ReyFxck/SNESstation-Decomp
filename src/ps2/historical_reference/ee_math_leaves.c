/* Target-verified hardware wrappers, reconstructed from the PS2 EE ABI.
 * The archived Newlib software algorithms are different. These are not
 * claimed as original source or counted as historical-library provenance.
 */
float sqrtf_candidate(float x)
{
    float result;
    __asm__("sqrt.s %0,%1" : "=f"(result) : "f"(x));
    return result;
}

float fabsf_candidate(float x)
{
    return __builtin_fabsf(x);
}
