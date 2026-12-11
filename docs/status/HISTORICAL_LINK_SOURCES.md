# Historical source producers in the final link

The historical lineage checks and the Stage-3P producer selection now share the
source-built objects for 46 already-proven target spans: 20 historical C/C++,
one mixed historical/local, 21 locally reconstructed C/C++, two local hybrid
C++/assembly, and two exact mnemonic assembly spans. All selected spans of
the V80/V81 groups are now supplied by these source objects. The frozen
selected-source evidence and the old assembly witnesses remain unchanged.

| Target | Address | Bytes | Source relocations |
|---|---:|---:|---:|
| `_makepath` | `0x001059cc` | 284 | 13 |
| `_splitpath` / `path_split` | `0x00105ae8` | 464 | 15 |
| S-DD1 loader | `0x00105e48` | 524 | 43 |
| `C4ConvOAM` | `0x0010c340` | 952 | 9 |
| `C4DoScaleRotate` | `0x0010c6f8` | 1,208 | 29 |
| `C4TransformLines` | `0x0010cfa4` | 772 | 46 |
| `S9xSetC4` + locally reconstructed `is_hex` | `0x0010d7dc` | 2,912 | 128 |
| `DSPOp02` | `0x0012c558` | 1,664 | 201 |
| `GetRXYPos` | `0x0012cbd8` | 576 | 73 |
| `DSPOp06` | `0x0012d05c` | 728 | 65 |
| `CMemory::Init` | `0x00151074` | 700 | 28 |
| `CMemory::CheckForIPSPatch` | `0x001584d0` | 1,188 | 81 |
| `S9xUnfreezeZSNES` | `0x001728d4` | 4,944 | 204 |
| `MixStereo` | `0x00175300` | 2,484 | 47 |
| `MixMono` | `0x00175cb4` | 2,244 | 35 |
| `S9xPlaySample` | `0x00177e6c` | 656 | 17 |
| SPC700 interpreter prefix | `0x001780fc` | 27,432 | 2,409 |
| SPC7110 initialization/pack move | `0x001806a4` | 1,244 | 85 |
| SPC7110 pack read/get | `0x00180b80` | 2,160 | 174 |
| SPC7110 cache functions | `0x00182984` | 2,336 | 176 |
| Sound reset/playback | `0x00177a84` | 616 | 31 |
| **Historical + mixed subtotal** | | **56,088** | **3,909** |

The source variants preserve the archived bodies and comments as documented by
existing lineage proofs, with the already-reviewed PS2 adaptations. The
producer contract pins both archive and implementation SHA-256, the target
span hash, object layout, and fixed providers. It does not count these existing
historical recoveries again as new provenance entries. The mixed C4 slot is
still classified as locally reconstructed in the original source inventory.

## Local source producers

These already-verified local sources are not original author files. The five
file-sync projections select the original target function order from separate
compiler output sections; the shared destructor is independently emitted in
both target slots. The sound reset/playback producer above instead recompiles
the archived SOUNDUX.CPP, with the previously proved float intermediate in
the playback-rate expression. Its two function boundaries, raw object hashes,
and 31 relocations are checked against native_sound_reset_exact_844.tsv.

| Class | Spans | Bytes |
|---|---:|---:|
| Historical C/C++ | 20 | 53,176 |
| Mixed historical/local C++ | 1 | 2,912 |
| Local C/C++ (including 2 hybrids) | 23 | 24,868 |
| Exact mnemonic assembly (display and mixer) | 2 | 5,908 |
| **Total** | **46** | **86,864** |

The local C/C++ spans comprise graphics, frame, textures, panel, message,
calibration, config load/save, memory card and icon, game calibration/menu,
intro, GUI, options, INI, main, memory card browser, file load/delete,
controller init, joypad read, and sync speed. The GUI and main spans retain
their existing explicit hybrid classification.

## Independent public proof

```sh
make bootstrap-ee-cxx-stage1
python3 tools/historical_link_sources.py
```

The check recompiles the lineage inputs with the historical compiler and
validates the target independently. It then prepares the code objects using
the same Stage-3P routine, replaces the selected sections in the V80/V81
assembler groups, and compares the old and new link results, including every
unchanged section in those groups. The four existing C4 direct slots use the
compiled historical/local C++ sources instead of recovered assembly.

The previously normalized DSP1 proofs now pass the full placed-link comparison,
including their symbol addresses. The original target scalar data and
sine/cosine tables have different placement rules; their providers are checked
separately without moving any data. SPC7110's local callback function pointers
retain real HI16/LO16 relocations. The SPC700 code prefix is linked next to
`S9xPlaySample` in their original combined evidence slot, preserving the
27,432-byte interpreter boundary. The recorded 2,409 SPC700 relocations are
actual unique ELF relocation records (the earlier per-symbol mask tally was
2,411 because of overlapping symbol coverage).

The 5,978 input relocation records become **5,964 live relocations and 14
explicitly proved unmatched HI16 bindings**. Those HI16 instructions refer to
known providers whose matching low relocations are outside the selected slice
or ordered before it. The `_makepath` producer uses the full public listing and
frozen raw object hash to validate its redistributed slash/dot string
providers and one adjusted relocation addend. It replaces the selected
subrange within the existing evidence object without changing the enclosing
section extent. Both exact and interior evidence-slot cases are tested.

A final combined link verifies the replacement objects and group members
together at their original addresses and exact extents. The workflow
`archived-frontier-proof.yml` runs this proof.

This public proof does not itself reconstruct or reverify the complete ELF.
A separate clean private-reference replay has now verified the complete image
after the producer substitutions, including all 13 compressed blocks and the
outer ELF (726,968/726,968 bytes). See
[the private replay report](V112_PRIVATE_REPLAY_AND_HISTORICAL_PEERS.md).
No private target bytes are included in this contract or used to create the
public source objects.

## Remaining source questions

The archived 2004 PGEN module loader supplies a verified historical variant at
`0x00104e7c`: its original 164-byte implementation preserves the load result,
while the target returns the heap-free result. With that adaptation and the
C declarations, all 156 target bytes and five provider relocations match;
the complete canonical module-loader object is byte-identical to its prior
version. See the [archive provenance](../../third_party/historical_refs/pgen-2004-source/PROVENANCE.txt).
This is contemporaneous peer-source evidence, not proof of Hiryu’s author file.

The two disabled
controller callbacks at `0x00104e48` and `0x00104e50` now retain the exact
Snes9x 1.41-1 and 1.42 SVGA source bodies (only C linkage is added). The contemporary
XFree86 source has the same return statement. Both revisions of both ports independently compile
to the two frozen eight-byte targets, and the full canonical controller
object retains its original SHA-256. These are peer-port witnesses, not
proof that the PS2 author used either file. See
[the 1.41-1 archive](../../third_party/historical_refs/snes9x-1.41-1-unix/README.md)
and [the 1.42 archive](../../third_party/historical_refs/snes9x-1.42-unix/README.md).
The preserved 1.42 MS-DOS file is also byte-identical to the original
1.41-1 release, confirming the earlier path-helper lineage.

The separately preserved
`S9xMixSamplesO` C++ candidate is still four bytes away from the exact target.
A sweep of 24 assignment orders and 168 additional chained/grouped assignment
expressions in the two mono echo branches did not reproduce the target's
instruction schedule. Another 552 volatile/pointer-expression variants
504 empty scheduling-barrier variants, and 630 focused combinations of
volatile stores and barriers also fail to produce an exact
match (the best result remains four differing bytes). Reproduce all four
sweeps with `python3 tools/probe-soundux-samples-schedule.py` and its
`--suite volatile`, `--suite barrier`, and `--suite combined` options; each writes variant source
and linked hashes, sizes and differences under the build directory.
The exact mnemonic source now supplies the final-link slot and remains
the verified witness; no unproved C++ candidate was substituted. The original PS2 frontend source
has not been located, and comparable desktop stubs are not proof of origin.
