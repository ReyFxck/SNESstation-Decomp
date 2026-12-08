# Source candidates not yet byte-identical

These C/C++ experiments are deliberately kept separate from verified
`reconstructed_reference` and from the canonical translation units. They
do not increase the exact source-provenance count.

## GS display initialization (0x0010038c)

`frontend_display.cpp` independently compiles to a 548-byte function
with 47 relocations, all resolved at the original addresses.
Exactly 68 bytes (20 instruction positions) differ from the frozen
target: four argument-setup schedules preceding the graphics driver
call. Two of the schedules include an unconditional branch and its
delay slot. Each pair contains the same instructions and produces the
same symbolic outgoing register and stack state.

The historical verification workflow calls
`tools/frontend_display_candidate.py`, which compiles and links this
candidate, verifies the frozen hashes, rejects differences outside the
four blocks and compares the symbolic effects of their instructions.
It does not modify the candidate or target bytes. This limited proof
does not establish original-source identity or a byte-identical object.

The original canonical assembly remains the provider for this extent.
