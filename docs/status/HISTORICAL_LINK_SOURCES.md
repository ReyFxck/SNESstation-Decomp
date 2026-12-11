# Historical source producers in the final link

The historical lineage checks and the Stage-3P producer selection now share the
same C/C++ source inputs for twenty already-proven target spans (19 historical
and one mixed historical/local). The frozen selected-source evidence and the
old assembly witnesses remain unchanged.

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
| **Total** | | **55,472** | **3,878** |

The source variants preserve the archived bodies and comments as documented by
existing lineage proofs, with the already-reviewed PS2 adaptations. The
producer contract pins both archive and implementation SHA-256, the target
span hash, object layout, and fixed providers. It does not count these existing
historical recoveries again as new provenance entries. The mixed C4 slot is
still classified as locally reconstructed in the original source inventory.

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

The 3,878 input relocation records become **3,864 live relocations and 14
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

The prior complete-image claim remains the frozen private-reference baseline.
This public proof does not reconstruct or reverify the complete ELF. A complete
private-reference Stage-3P replay and outer ELF comparison are still needed to
revalidate the full image after the producer substitutions. No private target
bytes are included in this contract or used to create the public source objects.

## Remaining source questions

The historical source-lineage total remains unchanged. The separately preserved
`S9xMixSamplesO` C++ candidate is still four bytes away from the exact target.
A sweep of 24 assignment orders and 168 additional chained/grouped assignment
expressions in the two mono echo branches did not reproduce the target's
instruction schedule. Reproduce the sweep with
`python3 tools/probe-soundux-samples-schedule.py`; it writes the variant
source and linked hashes, sizes and differences under the build directory.
The exact mnemonic source remains the verified witness;
no unproved C++ candidate was substituted. The original PS2 frontend source
has not been located, and comparable desktop stubs are not proof of origin.
