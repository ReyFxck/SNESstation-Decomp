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

## Top-level GUI browser (0x00102ab0)

`frontend_gui.cpp` independently compiles and links to the full 2,148-byte
function with 180 resolved relocations. Its 16 bytes of compiler-generated
double constants also match the original data at 0x1b0ba0.

Only one instruction differs, at 0x102adc: GCC emits `move s7,s6` instead
of `li s7,1`. Both versions have already loaded s6=1 at 0x102ac8, with no
intervening write to s6. The resulting register state is identical.
The historical verification workflow checks the frozen whole-function hashes,
the exact residual location and both constants through
`tools/frontend_gui_candidate.py`. No post-compilation patch is applied.
This compiler-only candidate remains outside the exact source count and canonical ownership. A separate hybrid C++/assembly implementation in ../frontend_gui.cpp now links exactly, with one explicit constant-load instruction and no binary patching.

## Main emulator loop (0x00104f18)

`frontend_main.cpp` independently rebuilds the entire 1,944-byte main
routine with 220 resolved relocations. Six bytes differ across three store
instructions (0x1052b4, 0x1052b8, 0x1052d8), all within one basic block.
The three stores write exactly the same input registers to distinct settings
offsets, but in a different order. No intermediate read occurs in the block.
`tools/frontend_main_candidate.py` verifies both frozen hashes, identical
bytes outside that block, and the exact symbolic map of stores. This candidate
is not a byte-identical source entry and does not replace the canonical code. A separate hybrid reconstruction in ../frontend_main.cpp now links exactly; it explicitly orders seven settings stores with named C++ memory output operands.

## Sound conversion/output mixer (0x00176594)

`soundux_samples.cpp` is a PS2 adaptation of the archived Snes9x 1.41
mixer, including the original playback-rate settings field, stereo/mono
sample replication and echo/filter paths. It independently compiles and
links at the target address to 5,360 bytes with 216 resolved relocations.
Only four bytes differ, at 0x176d1c, 0x176d2c, 0x17702c and 0x17703c:
two halfword stores exchange offsets in each of two mono echo paths.
There are no intervening reads, and the same four halfwords receive the
same sample before leaving each basic block. The whole linked hash,
target witness and residual store pairs are checked independently by
`tools/soundux_samples_candidate.py`. This is a nonmatching candidate,
not a byte-identical source entry or a claim of historical provenance.
The canonical provider is unchanged.

## Exact low-level preservation

The display and sound conversion candidates now also have separately
assembled, exact mnemonic-source counterparts in
[../assembly](../assembly/README.md). Their original C++ candidates and
residual proofs remain unchanged; the mnemonic sources are reported as a
distinct evidence class, not compiler-only or historical C++ matches.
