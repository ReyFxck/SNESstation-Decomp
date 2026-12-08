# Exact mnemonic assembly preservation

These two independently assembled source files close the two remaining
instruction-scheduling gaps in the audited preservation inventory. They
derive from the corresponding C++ candidates and explicitly preserve the
observed instruction schedule, including MIPS delay slots. Neither is an
original historical file, a compiler-only C++ match, or a new canonical
provider.

| Routine | Address | Linked instruction bytes | Resolved relocations | Differences |
|---|---:|---:|---:|---:|
| init_display | 0x0010038c | 548 | 47 | 0 |
| S9xMixSamplesO | 0x00176594 | 5360 | 216 | 0 |

The files contain mnemonic instructions, local labels and provider symbol
relocations instead of embedded instruction words. The linker scripts
resolve the original provider addresses. The historical verification gate
assembles and links the files directly and compares the complete linked
function hashes against the frozen target evidence. No object-byte patch
or private target executable is required.

The compiler-only C++ candidates are retained unchanged in
[../candidates](../candidates/README.md), together with the exact residual
proofs. Source provenance distinguishes `linked-target-mnemonic-assembly`
from verified local C/C++ or hybrid implementations and archived upstream
implementation evidence. This establishes complete audited preservation
coverage, **not** the original C/C++ file identity or a new canonical build.
