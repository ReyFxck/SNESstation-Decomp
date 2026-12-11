# Historical source producers in the final link

The historical lineage checks and the Stage-3P producer selection now share the
same C/C++ source inputs for eight already-proven target spans. The frozen
selected-source evidence and the old assembly witnesses remain unchanged.

| Target | Address | Bytes | Relocations |
|---|---:|---:|---:|
| `_splitpath` / `path_split` | `0x00105ae8` | 464 | 15 |
| S-DD1 loader | `0x00105e48` | 524 | 43 |
| `C4ConvOAM` | `0x0010c340` | 952 | 9 |
| `C4DoScaleRotate` | `0x0010c6f8` | 1,208 | 29 |
| `C4TransformLines` | `0x0010cfa4` | 772 | 46 |
| `S9xUnfreezeZSNES` | `0x001728d4` | 4,944 | 204 |
| `MixStereo` | `0x00175300` | 2,484 | 47 |
| `MixMono` | `0x00175cb4` | 2,244 | 35 |
| **Total** | | **13,592** | **428** |

The source variants preserve the archived bodies and comments as documented by
existing lineage proofs, with the already-reviewed PS2 adaptations. The new
producer contract pins both archive and implementation SHA-256, the target
span hash, object layout, and fixed providers. It does not count these existing
historical recoveries again as new provenance entries.

## Independent public proof

```sh
make bootstrap-ee-cxx-stage1
python3 tools/historical_link_sources.py
```

The check recompiles the lineage inputs with the historical compiler and checks
all eight isolated linked spans against the frozen hashes. It then prepares the
real relocated code objects using the same Stage-3P routine, replaces five
sections in the two V80/V81 assembler groups, and compares the old and new link
results, including every unchanged section in those groups. The three existing
C4 direct slots use the new compiled historical source instead of the previous
recovered assembly. A final combined link verifies all the replacement objects
and group members together at their original addresses and exact extents. The
workflow `archived-frontier-proof.yml` runs this proof.

The prior complete-image claim remains the frozen private-reference baseline.
This public proof does not reconstruct or reverify the complete ELF. A complete
private-reference Stage-3P replay and outer ELF comparison are still needed to
revalidate the full image after the producer substitution. No private target
bytes are included in this contract or used to create the public source objects.

## Remaining source questions

The existing source-lineage total remains unchanged. The DOS path-helper
lineage independently verifies `_makepath`, but this new link path does not
replace that slot. `S9xPlaySample` shares a frozen combined span with the SPC700
prefix; the full span has not yet passed the same relocatable-object conversion.
It remains on its previous verified evidence path. Trivial controller stubs
were also investigated: older Unix ports contain comparable mouse/Super Scope
no-op callbacks, but identical trivial return behavior does not establish the
PS2 source origin. These are not promoted as historical recoveries.
