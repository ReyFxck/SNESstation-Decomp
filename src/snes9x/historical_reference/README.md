# Snes9x 1.41-1 historical source closure

The original six reference files preserve every original source body behind the final 36
unresolved entries in `analysis/functions/native_bulk_census.tsv`. They come
from the pinned `snes9x-1.41-1-src.tar.gz` archive (SHA-256
`5e8b72c88c889464746e2f2f10449b9b324451c095a343081057f8f7ceb8378b`).
The two remaining census entries are the checked-in comparator bodies in
`src/snes9x/native_clip.cpp`.

The files are reference source, not canonical linked translation units. Their
presence closes the source-body inventory without claiming target instruction
identity where no complete frozen target witness exists. Four MEMMAP/DSP
bodies also retain their recorded failed full-link comparison status.

The archive stores the sources as Latin-1. Repository copies use UTF-8 so they
remain readable and transport safely; encoding each checked-in file back to
Latin-1 reproduces the exact pinned archive bytes. For five ASCII-only files,
the repository and archive SHA-256 values are identical.

Run `python3 tools/run-native-pending-archive-source-recovery.py` to verify the
archive pin, byte-for-byte round trip, all 36 historical compiler symbols and
sizes, the two checked-in clip helpers, and the zero-gap census classification.

## Recovered PS2 memory initialization

`memory_init_ps2.cpp` is a separate, target-verified adaptation, not an
unchanged archive copy. The original `MEMMAP.CPP` above remains untouched.
The PS2 port guards all eleven allocator calls and retains only the per-ROM
cleanup tail of Deinit. The archived frontier gate compiles the C++ file
using the pinned headers and provider-links both functions at their original
addresses. All 748 target bytes match the complete public listing, including
the relocation fields. The compatibility C models and existing final-image
providers are retained so their frozen ABI and ownership do not change.

## DSP1 float adaptation

`dsp1emu_ps2.c` is the complete pinned DSP1EMU.C with float storage and
float math calls; normal double literals are unchanged. The original archive
is untouched. The archived frontier gate verifies Atan, InitDSP, DSPOp02,
GetRXYPos and DSPOp06 against hash-pinned target witnesses, masking known
relocation fields only. Other routines in this reference unit are not newly
asserted as matching. It is not included in the canonical aggregate.

## IPS patch loader

`memory_ips_ps2.cpp` preserves the original MEMMAP.CPP IPS parsing logic
and comments, adapting the file operations to the PS2 fio API and a
buffered global input cursor. The final-frontier gate regenerates the
source from the pinned archive, compiles it and links the original provider
addresses. All 1,188 target bytes match, including 81 relocation fields.

## SPC7110 pack/cache PS2 adaptation

`spc7110_pack_cache_ps2.cpp` preserves eleven routines in the three
remaining SPC7110 cache partitions: initialization, MovePackData,
ReadPackData, GetPackData, Load7110Index, all three load methods and
all three cleanup methods. The pinned upstream implementation is unchanged.
The PS2 port restores the historical game-name dispatch block, replaces
stdio/stat/chdir with fio and device-aware GfxPacks paths, and redirects
error reporting to printf. Both proof projections use the same historical
data declarations and are linked separately at their original addresses.
All 5,740 target bytes agree, including the 435 relocation fields.
The separate logging no-op is an exact reconstruction, not recovery of the
upstream logging algorithm.

## Complete archived core proof inputs

All 38 implementation units used by `tools/run-archived-snes9x-proof.py`
are now preserved here in full, with upstream comments, copyright notices,
formatting and even unused source bodies intact. No reconstructed code was
substituted into these files. As with the original six reference files, UTF-8
repository copies reproduce the archive bytes when encoded back to Latin-1.

The proof runner verifies each copy against the pinned archive, then stages
the verified src bytes in its existing historical include layout and builds
the unchanged header/compiler profiles. The frozen ledger retains the
original archive provenance and its 258 historical function witnesses
across 25 implementation units; no proof classification is promoted merely
because a file is present. The other 13 units are retained as complete
historical proof inputs without an independent matching claim from this ledger.

Run `python3 tools/run-archived-snes9x-proof.py --check` with the historical EE
C++ toolchain to recheck all frozen witnesses. These files are not yet
canonical linked translation units: replacing final-image providers separately
requires matching their exact extents, relocations, dependencies and layout.

## Historical final-link producer inputs

`LOADZIP.CPP` is additionally preserved here (39 complete units in total).
Twelve historical build recipes now stage their original implementations from
this directory, including the V52 APU/GFX/MEMMAP/PPU/snapshot/audio objects
and the V72 DMA/LOADZIP/OBC1/SPC7110 objects used by the final code-window
link. They retain the original extraction layout, compatibility headers,
compiler profiles and existing target-specific patches. The original archive
is independently checked against its pin and never modified.

`python3 tools/verify-preserved-snes9x-build.py` recompiles the V52, V72,
V73, V74, V75, V76 and V77 producers, plus the V46, V47, V48, V49
and V51 core producers with the public archive fixtures.
It compares whole ELF objects and compile metadata before and after the
source input migration, and checks all 233 selected frozen raw code slices
(447,944 selected bytes). All 51 reproduced object files and their metadata
are byte-identical before and after the migration.
No original target binary is needed for this regression gate; the formal
whole-image link remains a separate private-reference gate. The V46 core producer and both V49 profiles now stage from src as well. Their pristine profiles retain the original extracted build-cache paths, compiler flags and archived source lineage so the full ELF object metadata stays identical. The checked src bytes are copied into the disposable extraction only after validation; the archive itself remains immutable.

## Core header preservation (50 files)

The preserved set includes 39 complete implementation units and 11 original
headers: `65c816.h`, `MEMMAP.H`, `apu.h`, `cpuaddr.h`, `cpuexec.h`,
`cpumacro.h`, `cpuops.h`, `getset.h`, `port.h`, `ppu.h`, `snes9x.h`.
These contain original declarations, memory access routines, CPU addressing
and opcode macros, hardware state layouts, configuration and comments.
The pinned archive bytes are recovered from the readable copies before
compilation; the historical PS2 layout adjustments are applied only to the
staged build copies. This also includes the pristine and PS2-header profiles
in the archived 258-function proof runner. No new function-match claim is
made simply by preserving these headers.

## Additional core header preservation (60 files)

The ten original DMA, DSP1, Super FX, graphics, pixel conversion, SA-1,
sound, SPC700 and tile headers are now included in the same pinned source
staging gate: `dma.h`, `dsp1.h`, `fxemu.h`, `fxinst.h`, `gfx.h`,
`pixform.h`, `sa1.h`, `soundux.h`, `spc700.h`, `tile.h`.
That checkpoint comprised 39 implementation units and 21 headers,
with archived comments and inline implementations intact.


## Complete portable core headers (80 files)

All 41 top-level headers from the pinned Snes9x 1.41-1 core are now
preserved and staged from src, alongside the existing 39 implementation
units. The final header batch includes:
`3d.h`, `SDD1.H`, `apumem.h`, `c4.h`, `cheats.h`, `copyright.h`, `debug.h`, `display.h`, `font.h`, `messages.h`, `missing.h`, `netplay.h`, `obc1.h`, `sar.h`, `screenshot.h`, `seta.h`, `snaporig.h`, `snapshot.h`, `spc7110.h`, `srtc.h`. Original notices,
comments, inline code and declarations are retained. The archive round-trip
check and the compiler comparison both apply to the expanded source set.
The remaining platform/debug/tool implementation files in the archive are
not asserted to have been present in the PS2 executable.

## Revalidated historical C4, audio and snapshot lineage

Seven previously local-reconstruction audit entries now have independently
regenerated historical implementation evidence. The archived C4 bodies
(C4ConvOAM, C4DoScaleRotate and C4TransformLines) differ only in linkage
declarations; the PS2-specific ABI scaffolding remains explicitly separate.
MixStereo uses a static wave buffer and a float-to-double conversion;
MixMono differs in a comment and the PS2 memory-access scaffold. The
ZSNES snapshot importer converts the stdio reads and seeks to PS2 fileIO.
S9xPlaySample retains the complete upstream body and its audited extent
also includes a 27,432-byte prefix of the pinned SPC700 interpreter.
The regenerated sources are compared to the existing src partitions and
provider-linked at their original addresses. All 40,692 selected bytes
match the frozen code-window hashes. The S9xSetC4 body also matches after
one signed multiply conversion, but its audited partition includes the
local is_hex helper, so that entry remains a mixed reconstruction.

Run the historical final-frontier gate to reproduce these results:
`python3 tools/run-archived-final-frontier-proof.py --check`.
No original SNES Station-specific source file identity is asserted.

## S-DD1 pack loader

`sdd1_loader_ps2.c` regenerates the original Snes9x 1.41-1 Win32
`S9xLoadSDD1Data` body from the pinned archive. The PS2 version removes
Windows GUI path and region selections, substitutes native fileIO and
target layout/provider declarations, and preserves the original index
format comments and license. The historical final-frontier gate links
all 524 bytes at 0x00105e48 with 43 resolved relocations, matching the
frozen target evidence exactly. This proves a historical implementation
variant, not the unavailable original SNES Station author file.

### MS-DOS path lineage

The contemporary Snes9x 1.42 MS-DOS `msdos.cpp` is preserved unchanged
under `third_party/historical_refs/snes9x-1.42-msdos`. The source dates to
the December 2003 release, before the January 2004 target. Its path
helpers share the distinctive branch structure and path split mechanics.
The deterministic `tools/historical_path_lineage.py` derivation preserves
the original copyright and adapts device prefixes, separators and the
EE calling convention. `msdos_makepath_ps2.c` reproduces the complete
284-byte frozen object (13 relocations); only its `_makepath` body is
credited. The 464-byte `msdos_splitpath_ps2.c` reproduces the linked
target (15 relocations) with four explicit byte-copy instructions.
These are verified historical implementation variants, not unchanged
Hiryu originals, and do not change the canonical link providers.
