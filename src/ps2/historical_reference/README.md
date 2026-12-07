# Historical Newlib mathfp adaptation

These three files preserve the pinned Newlib 1.10.0 float sine/cosine,
tangent and arctangent implementations, including their original comments.
The PS2 ABI uses a global errno, an unprototyped classification call,
and historical inline helper and literal conventions. The original archive
remains unchanged.

The archived final-frontier gate regenerates these files and compares all
2,232 bytes of the four function extents against the pinned public listing,
masking known relocation fields and checking every call destination. These
are reference source units, independent of the canonical linked aggregate.
They are not claimed to be verbatim copies of the lost PS2 port files.

`ee_math_leaves.c` is separate from the historical mathfp adaptation:
its hardware sqrt and abs wrappers are target-verified reconstructions,
not copies of the archived software algorithms. The local frontier gate
checks both eight-byte leaf extents and the existing 128-byte numtestf
assembly without relocation masks.
