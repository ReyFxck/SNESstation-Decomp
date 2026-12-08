# Recovered code and historical origin

This page records what each recovered part of SNES Station is, where its
historical model came from and how its current claim is verified. It replaces
the old practice of using numbered update documents as the public project
history.

## Main recovered areas

| Area | Historical origin | What was recovered | Current result | Main proof |
|---|---|---|---|---|
| Application and frontend | SNES Station v0.23 binary | Boot flow, menu, input, file browser, configuration and frontend glue | All audited entries have source models and formal byte evidence | `make checkpoint-1041-check` |
| SNES emulation core | Snes9x 1.41 lineage | CPU/APU support, memory, DMA, renderer helpers and special-chip code | Function frontier complete; historical data rebuilt where source identity is known | `make check` |
| Renderer and PlayStation 2 GS | SNES Station binary plus early Hiryu `gsLib` lineage | Draw family, texture upload, GS state and frontend rendering | 30/30 audited draw-family entries reconstructed and mapped | `make check` |
| ZIP and compression | zlib 1.1.3 and Gilles Vollant unzip 0.15 | Deflate/inflate and legacy Shrink, Reduce, Implode and Explode paths | Audited functions complete; version strings and source fingerprints recorded | `make check` |
| PlayStation 2 runtime | Early PS2DEV/PS2LIB lineage | File I/O, RPC, controller, memory-card, kernel and C/C++ runtime providers | 53/53 runtime contracts resolved | `make runtime-overrides` |
| Compiler runtime | GCC 3.2.2-era `libgcc` and `libsupc++` | Arithmetic helpers, exception handling, RTTI and unwind metadata | 7/7 compiler-runtime contracts closed; selected tail metadata linked exactly | `make libgcc-contracts` |
| Startup | Historical PS2 `crt0.s` | `_start`, `_exit`, `_root`, entry point and startup BSS | 276/276 bytes, 3/3 functions and 27 relocations exact | `make startup-integration` |
| Public historical data | Pinned Snes9x, zlib, PGEN/gsLib and PS2 runtime source | Tables, constants, strings, vtables, unwind metadata and typed data intervals | 810,542 typed historical bytes plus a final 35,067-source-byte and 2,220-semantic-byte tranche that closes window 11 | `make window11-rodata-check` |
| Embedded frontend media | Hash-verified private reference | Frontend background/logo/panel, music and Memory Card icon | Six containers integrated; payload remains private and untracked | `make media-assets` |
| Whole-image code | Historical objects, recovered source, public instruction listings and labelled exact assembly | Complete 64 KiB code regions | 51/51 image windows exact; unpacked image hash matches | `make code-windows` |
| Executable packing | SjCRUNCH 2.1 and LZO | LZO1X-999 level 8, 13 blocks and exact container geometry | 714,268/714,268 container bytes exact | `make sjcrunch-packing-check` |
| Loader wrapper | Public SjCRUNCH 2.1 source/object archive by Sjeep | Startup object, loader/miniLZO archive, linker script and empty `.pdr` section | 12,700/12,700 wrapper and metadata bytes exact | `make sjcrunch-outer-elf-check` |
| Final executable | Exact integrated image plus public SjCRUNCH wrapper | Complete packed file and private-reference identity | 726,968/726,968 bytes exact; packed SHA-256 matches | `make reproduce` |

## Exact APU memory source

[`src/snes9x/apumem.cpp`](../src/snes9x/apumem.cpp) isolates the four historical
Snes9x 1.42 `apumem.h` bodies from the archive pinned by SHA-256
`136c7c9bf826bf9dba91073aae14e4b315ab78e67eee189322dec2637e949ffb`.
EE GCC 3.2.2 `-Os` reproduces all **880/880 bytes** at
`0x001ac994..0x001acd04`, including **43 relocations**. The proof checks the
historical object fingerprints and compares every byte after linking the two
state objects and three callbacks to their target addresses. The audit's
Get/SetByte labels exchange the historical Z/non-Z names; the evidence table
records the actual C++ symbols without changing the frozen audit labels.

Run `python3 tools/run-apumem-source-recovery.py` for this corridor, or
`make source-recovery-check` for every maintained recovery proof. The latter
discovers Python and shell runners, includes CDVD and SIF RPC, and keeps each
log plus the full pass/fail list under `build/source-recovery/`. Public
provenance updates preserve frozen payload hashes and comparison results;
changes to section geometry or historical source pins require recapture.

## Historical renderer selector and audio RPC clients

`src/snes9x/selecttilerenderer.cpp` restores the Snes9x 1.42 renderer selector.
Its 66 relocations resolve to the existing renderer owners and target data
addresses; all **348/348 provider-linked bytes** match the committed listing.
The compiler profile and source archive pin are recorded beside the source.

`src/ps2/sjpcm_rpc.c` and `src/ps2/amigamod_rpc.c` restore the public PGEN
clients from `ps2homebrew/pgen@403f1710e5eacb7d04e5031e1cb0a40435ff9d33`.
Minimal historical declarations preserve the 40-byte SIF client and DMA ABI.
AmigaMod initialization uses the target-proven quadword copy, and loading
uses the IOP heap already initialized by the application. The frozen V51
evidence proves these two SNES Station differences from the upstream file.

The audio proof reproduces **18/18 function bodies and 2892/2892 bytes**.
Sixteen historical bodies retain their frozen object fingerprints across
the two RPC suffixes and the two variants. The two log bodies now reproduce
their complete target instructions with the historical 32-bit `memcpy` length;
using the bootstrap's 64-bit `size_t` disables the compiler's EE block copy.
Three SjPCM wrappers and both logs additionally match **872/872 bytes** after
provider linkage. Several old audit names identify different historical
functions; the sidecar records each actual identity at its target address.

Run `python3 tools/run-selecttilerenderer-source-recovery.py` and
`python3 tools/run-audio-rpc-source-recovery.py`, or `make source-recovery-check`
for all runners. The tree now contains **161 canonical translation units**;
1866 external contracts remain; all frozen whole-image claims are preserved.
The SjPCM license notice remains in both source and header, with the complete
LGPL 2.1 text in [`licenses/LGPL-2.1.txt`](licenses/LGPL-2.1.txt).

## Complete cheat management and RAM searches

`src/snes9x/cheats2.cpp` restores all twelve historical cheat-management
functions from the pinned Snes9x 1.41-1 archive. The target uses PS2 FIO
file descriptors, a 32-bit memory-length ABI, and no file removal when the
cheat list is empty. The original ignored `enable` argument, deletion behavior
and saved-byte state are preserved. Twelve bodies reproduce **1768 bytes**;
eleven additionally match **1712/1712 bytes** after resolving real providers.
The save-file witness contains two following comparators; this recovery claims
only the actual 340-byte save function.

`src/snes9x/cheat_search.cpp` restores the four historical RAM-search functions
present in the target build. The three preceding text-code parsers are omitted
by that build. The upstream full object reproduces the frozen `cheats_prefix`
and `cheats_text_tail` raw hashes. Per-function hashes derived from those
validated slices prove **23936/23936 bytes** in the isolated source with only
**15 known relocation fields** normalized. The two large comparison/value
searches reproduce **23364/23364 raw bytes**, with no relocations. Removing
parser strings changes the output routine's string addends; its historical,
isolated and normalized hashes are all recorded separately.

Run `python3 tools/run-cheats-source-recovery.py` or `make source-recovery-check`.
The readable sources retain the full historical copyright and license notice.

## Complete S-RTC source and memory base pointer

`src/snes9x/srtc.cpp` restores all nine functions in the historical Snes9x
1.41-1 S-RTC file. The V48 evidence pins the SNES Station timestamp to signed
32 bits at offset `0x14` and replaces wall-clock reads with zero. The original
pad keeps the eight-byte timestamp/save-state copy intact. The source retains
the historical command state machine, date rollover, SRAM serialization and
calendar rules. Existing canonical data and division providers are shared.

`src/snes9x/rtc_days.cpp` restores the SPC7110 month helper, and
`src/snes9x/getbasepointer.cpp` restores the memory-map base-pointer switch.
`tools/run-calendar-memory-source-recovery.py` links these sources at their
target addresses with their real providers and jump-table placements. All
**11/11 functions, 2300/2300 instruction bytes and 92 relocations** match the
complete public listings. The sidecar preserves both historical full-file
object hashes and isolated object hashes, since table offsets can change
during isolation. Nine source promotions are new; two replace earlier low-level
models with the proved historical bodies. Old models remain available as evidence.

## Preserved source candidates

These files are historical compiler inputs, not the normal recovered source
tree. Their former per-directory READMEs were consolidated here so the reason
for keeping each candidate is visible in one place.

| Candidate directory | Source lineage | Result it preserves |
|---|---|---|
| `matching/candidates/progress60/` | Early PS2SDK/PS2LIB source variants compiled with EE GCC 3.2.2 `-Os` | Ten exact function matches across unzip, FileIO, `libmc`, `libpad` and string helpers |
| `matching/candidates/progress61/` | NEW_PADMAN `libpad` variant | Exact `padInfoMode` at `0x001a8b24` |
| `matching/candidates/progress65/` | PS2LIB-era `libmc.c`, PS2SDK commit `01d625018c3fde3044292446c910b8ea508adfdc` | Six exact memory-card client functions |
| `matching/candidates/progress67/` | Historical NEW_PADMAN object layout | Five exact `libpad` functions and three corrected boundaries |
| `matching/candidates/progress68/` | PS2LIB-era `libpad.c` with the NEW_PADMAN selector | Exact 400-byte `padInit` function and independently verified zero-filled listing gaps |

The `.c.txt` suffix is intentional: these snapshots require the historical EE
headers and compiler, so the host C syntax pass must not treat them as ordinary
translation units. Immutable hashes and per-function results remain in
`analysis/matching/`.

## Evidence policy

- `src/` contains readable recovered source.
- `matching/` contains compiler experiments and exact byte candidates.
- `analysis/` contains the machine-readable manifests that define every count.
- `tools/history/` and `docs/archive/` preserve old investigations without
  presenting them as the current workflow.
- The original ELF and extracted private payloads are never committed. The
  README logo is the sole documentation-only exception described in
  [`LEGAL.md`](LEGAL.md).

## Historical memory-map and ROM metadata methods

`src/snes9x/memmap_methods.cpp` restores eleven methods from the pinned
Snes9x 1.41-1 source: ROM-speed mapping, write protection, SPC7110 SRAM mode,
TV standard, speed, map type, SRAM size, ROM size, cartridge contents, map mode
and ROM identifier. The V51-proved extra PS2 Settings byte keeps `BS` at
`0x12d` and `SETA` at `0x134`. Static return buffers, lowercase `%02x`, and
the original SRAM-mask calculation remain intact.

The full historical object reproduces all eleven frozen code-window hashes;
the isolated source reproduces **1168/1168 bytes** after normalizing only
**98 known relocation fields**. Four methods retain their complete historical
raw object fingerprints (**256 bytes**). String, pointer-table and buffer
addends change when the methods are isolated, so both historical and isolated
hashes are recorded. This proof does not add a complete provider-linked byte
comparison. Run `python3 tools/run-memmap-methods-source-recovery.py`.

## Complete OBC1 and S-DD1 bank mapping

`src/snes9x/obc1.cpp` restores the full five-function OBC1 source with the
V72-proved R5900 packed-word read sequence and original bytewise writes.
The OBC1 RAM pointer and Memory object use the existing target state owners.
The full source reproduces **1276/1276 historical object bytes**; `SetOBC1`
additionally matches the frozen **1116/1116-byte target digest** after resolving
state, jump-table and memset providers. Its real exported `GetOBC1` and
`SetOBC1` definitions close two former external function contracts.

`src/snes9x/sdd1_map.cpp` restores bank mapping, reset, post-load mapping and
the original logged-record comparator: **340/340 historical object bytes**.
Bank mapping and reset additionally match **204/204 provider-linked target
bytes**. PS2 FIO log persistence retains its existing exact source owners.
Run `python3 tools/run-otherchips-source-recovery.py` for all nine bodies.

The current source namespace contains 1848 external contracts, 1517 link
contracts, and 237 provider-frontier entries. These reductions close real
canonical functions; no historical byte proof or whole-image claim changed.

## Complete S-DD1 log persistence and cheat loader linkage

`src/snes9x/sdd1_log_save.cpp` and `src/snes9x/sdd1_log_load.cpp` restore both
S-DD1 log persistence bodies with the V51-proved PS2 FIO adaptation. Together
with the four mapping helpers, all six historical S-DD1 functions now have
canonical C++ source. The writer retains its dirty-counter check, eight-byte
sort and byte-sized file write. The reader preserves the raw `fioRead` return
value in both counters. Shared target state, filename, extension and sorting
providers are retained.

Both historical object fingerprints and all **324/324 provider-linked bytes**
match. The writer uses `-Os`; the reader uses `-O2 -falign-functions=4` because
its target entry `0x0016fbb4` is four-byte aligned. This removes only section
alignment padding; all 148 instruction bytes retain the exact V51 hash.
Run `python3 tools/run-sdd1-logs-source-recovery.py`.

The cheat proof now resolves `fioRead` at its recorded target entry
`0x0019d120` and compares the 304-byte cheat loader to its frozen V73 target
hash. Eleven management bodies now have **1712/1712 provider-linked bytes**;
the 56-byte initialization body retains its historical object proof.
Public ownership refreshes also preserve all captured named-data hashes and
geometry while updating requester lists. Range/hash/roster changes fail before
writing, with dedicated regression coverage.

## Complete historical C4 mathematics

`src/snes9x/c4_math.cpp` preserves the complete six-function Snes9x 1.41-1
C4 mathematics module with the target-proved V75 float/math changes. Both
wireframe transforms, line stepping, angle, distance and vector scaling now
have original readable C++ source. The 132-byte `C4Op15` is retained as an
auxiliary companion between `C4Op1F` and `C4Op0D`; it does not add a row to the
frozen 1041-function audit.

All **2652/2652 provider-linked bytes** and 268 known relocation fields pass.
The runner rebuilds the complete hash-pinned V75 upstream object, verifies its
frozen code-window fingerprint, compares exact normalized instructions, then
links the canonical module to the recorded data, math and runtime addresses.
Signed short operands and float scratch state share the existing target data.
The distance output at `0x0033594c` now has a live canonical consumer; its
existing data contract replaces the retired-consumer marker without changing
the captured range or hash. Fifteen other retired data aliases remain pinned.
The target uses normal 64-bit double constants, `-Os` and `-fno-builtin`.
Compiler libcalls are routed to existing behavioral providers by symbol aliases;
this does not assert new exact runtime-library implementations.

Run `python3 tools/run-c4-math-source-recovery.py`. No private ELF is required,
and all frozen whole-image result and claim fields remain unchanged.

## Original SETA dispatch and ST010 helper source

`src/snes9x/seta_dispatch.cpp` preserves both historical indirect-call
wrappers and shares the existing SETA function-pointer slots. Their real
`S9xGetSetaDSP` and `S9xSetSetaDSP` definitions close two external contracts.
`src/snes9x/st010_helpers.cpp` preserves the SRAM getter, doubled signed
multiply helper and original sine/cosine rotation. The rotation uses the
original short conversion rather than the old model's `lrintf` rounding.
The getter retains its original read logging.

All five bodies reproduce **440/440 historical instruction bytes**. The
rotation additionally matches **248/248 provider-linked bytes** in the public
listing. The getter lies outside the frozen 1041-row audit and is recorded as
an auxiliary recovered body. The ST010 command writer remains outside this
recovery; the frozen 880-byte historical prefix also contains part of that
writer, so this recovery claims only the three complete helper bodies.

Run `python3 tools/run-seta-source-recovery.py`. The runner compiles the
unaltered pinned upstream modules and checks their frozen code windows before
comparing the isolated canonical sources. Frozen whole-image evidence is
unchanged.

The current namespace has 1846 external contracts, 1515 link contracts
(245 blocked), and 235 provider-frontier entries (191 address anchors).
The fixed counts follow the two new canonical SETA definitions; no captured
binary result, range, payload hash or whole-image claim changes.

The ST010 getter's isolated Memory prefix now retains all four original
pointer slots (`RAM`, `ROM`, `VRAM`, `SRAM`), placing SRAM at byte offset 12.
Its complete 68 raw object bytes must equal the historical body as well as
passing normalized comparison. This corrects the prior isolated declaration's
SRAM offset without changing the already exact rotation or dispatch bodies.

## Five original SPC7110 state and persistence helpers

`src/snes9x/spc7110_helpers.cpp` restores RTC update, ROM base lookup and
register/bank50 reset. The RTC retains the target's 32-bit persisted timestamp
and disabled wall clock. ROM lookup reads the original standalone ROM pointer;
the 64 KiB bank50 reset and original register defaults are preserved. All three
bodies match **1092/1092 provider-linked bytes**. Separate function sections
place them across the intervening unrecovered loader without changing any
instruction bytes. The existing exact days-in-month helper is reused.

`src/snes9x/spc7110_rtc_io.cpp` restores the V74 PS2 FIO save/load adaptation.
Both functions retain their 24-byte little-endian record layout, byte-at-a-time
I/O and original ignored transfer results. They match **692/692 provider-linked
bytes**. The following eight-byte empty leaf is outside the 360-byte reader
proof and remains separately owned.

Run `python3 tools/run-spc7110-source-recovery.py` for all five bodies:
**1784/1784 bytes**, with 52 known relocations. The runner rebuilds the pinned
V72/V74 source objects, checks frozen historical fingerprints, compares exact
normalized instructions and links to the recorded real target providers.
Complete public listings also independently check the base lookup and reset.
The source tree has 150 canonical units; all frozen whole-image captures and
claims remain unchanged, with no new private-image rerun.

## Original SPC7110 register and ROM access

`src/snes9x/spc7110_access.cpp` restores the complete register reader/writer
switches and direct ROM byte reader. All **4596/4596 historical instruction
bytes** reproduce the pinned V72 source. The writer matches its frozen
**2480/2480-byte target digest**, and the direct ROM read matches the public
**136/136-byte target listing**. Both real read providers now close former
external contracts used by canonical Snes9x memory access.

The register reader also matches **1980/1980 fully linked historical-reference
bytes**. This distinct proof checks every provider value, shared-state field
and jump-table addend against the rebuilt original module at the recorded core
layout; it does not assert a freshly captured private-target digest for that
reader. The isolated pair of jump tables retains all 132 entries and occupies
528 bytes at `0x001b85dc`. Setter/direct-ROM byte proofs independently validate
the same providers and placement.

Run `python3 tools/run-spc7110-access-source-recovery.py`. The namespace now
contains 1844 external contracts, 1513 link contracts (243 blocked), and 233
provider-frontier entries (189 address anchors). Reductions reflect the two
canonical read functions. All frozen whole-image results and claims remain
unchanged, with no new private-image rerun.

## Complete original CPU reset module

`src/snes9x/cpu_reset.cpp` restores all four original functions:
`S9xResetSuperFX`, `S9xResetCPU`, `S9xReset`, and `S9xSoftReset`.
The complete **956/956 raw historical instruction bytes** match the pinned
Snes9x 1.41-1 CPU module. The full raw comparison retains every state-field
addend, with no relocation masking needed for the whole-module identity.
All four bodies additionally match fully linked historical references at
`0x001159f4` through `0x00115daf`. The hard reset retains its prior normalized
MATCH witness; no new private-target byte digest is asserted.

Shared storage comes from existing address contracts. The native 64-bit
`long` CPU timing fields and original register/status behavior remain intact.
A rebuild of the already frozen **718920-byte GLOBALS data interval** checks
CPU, ICPU, registers, settings, memory, and the 24-byte SuperFX state at
`0x0035b770`. The earlier context-argument reset models do not have the native
callee ABI, so eight native external call contracts retain their recorded
actual target entries instead of binding to incompatible behavioral functions.
This does not claim newly recovered implementations of those eight callees.

Run `python3 tools/run-cpu-reset-source-recovery.py`. The canonical tree now
contains 152 translation units, 1853 external contracts, 1522 link contracts
(251 blocked), and 241 provider-frontier rows (197 address anchors). These
increases record the original module's real dependencies. All frozen
whole-image results and claims remain unchanged.

## Complete original CPU execution module

`src/snes9x/cpu_execution.cpp` restores the entire main loop, IRQ set/clear,
and horizontal-blank processing from Snes9x 1.41-1. All **2448/2448 complete
raw historical instruction bytes** reproduce the public frozen module,
including all 201 relocation addends. Each of the four full functions also
matches a freshly linked historical reference, with native call addresses
and the recorded shared-state layout. No new private-target digest is claimed.

The original APU stepping loop, interrupt delays and WAI wakeup, SA1 dispatch,
frame/vblank transitions, HDMA calls, PPU timers, and SPC700 timer updates
remain readable source. CPU timing uses the original 64-bit `long` fields.
The already frozen complete GLOBALS data interval independently verifies
CPU, APU, PPU, SA1, register, settings, memory and debug-state addresses.
Twelve newly exposed native callee contracts retain their target ABIs;
three bind to existing compatible functions and nine retain address anchors.
implementations of those callees remain separately tracked.

Run `python3 tools/run-cpu-execution-source-recovery.py`. There are now 153
canonical translation units, 1866 external contracts, 1535 link contracts
(260 blocked), and 250 frontier rows (206 address anchors). The original
216-row named-contract and 1265-row address-data ledgers remain intact;
these later native dependencies are validated separately. Frozen whole-image
results and claims remain unchanged.

## Native C4, DMA and SA1 reset implementations

`src/snes9x/native_chip_resets.cpp` restores three real no-argument native
reset routines used by the recovered CPU module. All **416/416 complete raw
historical instruction bytes** match their Snes9x 1.41-1 bodies. The DMA and
SA1 routines match all **376/376 bytes of the public target listing** after
binding the actual shared DMA, memory and SA1 state. The C4 initializer
matches its frozen **40/40-byte original instruction window** and a fully
linked historical reference. No new private-target digest is claimed for C4.

The original eight 22-byte DMA records, sentinel values, register initialization,
SA1 interrupt/arithmetic state, and 8192-byte C4 RAM reset are retained.
No replacement state is allocated. `S9xInitC4`, `S9xResetDMA` and `S9xSA1Init`
now resolve to these original native implementations instead of address anchors.

Run `python3 tools/run-native-chip-resets-source-recovery.py`. The canonical
tree has 154 translation units, 1863 external contracts, 1532 link contracts
(257 blocked), and 247 provider-frontier rows (203 address anchors). The three
reductions close real native call dependencies. All frozen results and claims
remain unchanged.

## Original DSP1 initialization, reset and native dispatch

`src/snes9x/dsp_dispatch.cpp` restores four complete original functions,
covering **200/200 historical instruction bytes** and **200/200 fully linked
historical-reference bytes**. The reset and both dispatch wrappers retain
all 140 raw original instruction bytes. Initializer isolation changes only
the original data relocation for its shared once-only flag.

The initializer reuses `0x00341660`, rather than allocating a new flag;
the original DSP1 state and two function-pointer slots remain at their
recorded target addresses. The original full DSP data-section placement and
the already frozen complete GLOBALS interval check every state/provider
addend. The remaining `InitDSP` math initializer retains its independently
recorded native entry; its implementation remains a separate task.
No new private-target byte digest is claimed for these wrappers.

`S9xGetDSP`, `S9xSetDSP`, and `S9xResetDSP1` now close three real native
contracts used by memory access and CPU reset. Run
`python3 tools/run-dsp-dispatch-source-recovery.py`. The canonical tree has
155 translation units and 1863 external contracts. There are 1532 link
contracts (1277 resolved, 255 blocked) and 245 frontier rows (201 address
anchors). The namespace total is unchanged because three closed calls are
replaced by one remaining initializer and two actual shared-state addresses.
All frozen results and claims remain unchanged.

## Provider-linked native DSP table initialization

`src/snes9x/dsp_table_init.c` restores `InitDSP` through its native
`S9xInitDSP` source contract. The readable historical table-building loop
uses the already proved V51 PS2 adaptation: 2048 float entries per table,
normal 64-bit double angle calculations, and native `cosf`/`sinf` calls.
All **272/272 fully provider-linked target bytes** match the frozen V51
target digest, including all 20 relocation values. The two double constants
retain their actual locations at `0x001b20c8` and `0x001b20d0`.

Both existing 8192-byte cosine/sine tables are reused. No replacement table
or initializer flag is allocated. The native initializer now closes the
last DSP reset-chain math call. Symbol aliases route compiler libcalls to
existing behavioral providers while preserving their prior claim levels;
this does not claim original archive identity for the runtime or math library.

Run `python3 tools/run-dsp-table-init-source-recovery.py`. The canonical
tree now contains 156 translation units, 1862 external contracts, 1531 link
contracts (254 blocked), and 244 frontier rows (200 address anchors).
The historical data and whole-image results/claims remain unchanged,
with no new private-image rerun.

## Complete provider-linked native APU reset

`src/snes9x/apu_reset.cpp` restores original `S9xResetAPU` at `0x0010a934`.
All **1044/1044 provider-linked target bytes** match the frozen V52 digest,
and the complete historical raw instruction stream retains every state-field
addend and all 51 native relocations. The PS2 32-bit memory byte-count ABI
is preserved along with the original 224-byte APU, 60-byte internal APU,
8-byte register state, 64-byte boot ROM, DSP dump and two 256-entry cycle tables.
The full historical GLOBALS data digest independently verifies their geometry.

This closes the native APU call from the CPU reset module. The two original
sound callees remain explicit native address contracts at `0x00177a84` and
`0x00174120`; no signature-incompatible earlier model replaces either call.
No RAM, ROM, table or DSP dump storage is duplicated. The historical address
and named-contract ledgers retain their frozen rosters and claims.

Run `python3 tools/run-apu-reset-source-recovery.py`. The canonical tree now
contains 157 units, 1864 external contracts, 1533 link contracts (255 blocked),
and 245 frontier rows (201 address anchors). No fresh private-image rerun or
whole-image identity is claimed. The namespace-count refresh also restores
the ELF relocation-type parser's original `0xff` mask; count changes must
never alter bit masks or unrelated constants.

## Complete native audio reset, echo and playback rate

`src/snes9x/native_sound_reset.cpp` restores three historical native routines,
with **844/844 fully provider-linked public target bytes**. Echo enable covers
228 bytes at `0x00174120`. The previously address-labelled 616-byte span at
`0x00177a84` is now precisely identified as two original functions: 436-byte
`S9xResetSound` and 180-byte `S9xSetPlaybackRate` at `0x00177c38`.
The playback routine retains the target-proved float intermediate before its
normal-double calculation, and both constants retain `0x001b8440`/`0x001b8448`.

The two native APU sound callees now resolve to original source. The full
historical GLOBALS data digest verifies the 1864-byte sound state (eight
224-byte channels), 48-byte sound status, original echo buffers and filter
arrays. No sound state or buffer is copied or replaced. Existing behavioral
soft-double providers preserve their prior claim level; no archive identity
is inferred. Playback's echo-delay and sound-frequency calls retain their
actual native ABI and addresses for subsequent recovery.

Run `python3 tools/run-native-sound-reset-source-recovery.py`. The canonical
tree contains 158 units, 1866 external contracts, 1535 link contracts (255
blocked), and the same 245-row provider frontier. Historical frozen ledgers,
results and claims remain unchanged, with no new private-image rerun.

## Complete native echo-delay/write and sound-frequency controls

`src/snes9x/native_sound_controls.cpp` restores three more original audio
routines, with **452/452 fully provider-linked target bytes**: 136-byte
`S9xSetEchoDelay`, 52-byte `S9xSetEchoWriteEnable`, and 264-byte
`S9xSetSoundFrequency`. Both echo routines match complete public instruction
listings; frequency matches its frozen V52 target digest. The PS2 float
intermediate, native unsigned 64-bit division/conversion calls, 0.98 double
constant at `0x001b83e8`, and existing 128-byte noise-frequency table are retained.

Playback's native echo-delay and frequency contracts now resolve to original
source, and the echo routines call the newly recovered native echo-enable
implementation. Full historical GLOBALS data verifies the shared sound,
channel and noise-table geometry. Existing runtime providers retain their
prior claim level. No sound state, table or buffer is duplicated.

Run `python3 tools/run-native-sound-controls-source-recovery.py`. The canonical
tree contains 159 units, 1864 external contracts, 1533 link contracts (253
blocked), and 243 frontier rows (199 address anchors). Frozen historical
ledgers, results and claims remain unchanged; no private-image rerun is claimed.

## Complete native PPU resets and palette/controller helpers

`src/snes9x/ppu_reset.cpp` restores five original routines, totalling 3372
linked historical instruction bytes. Both native PPU resets (1280 and 1212
bytes) and 516-byte mouse processing retain every raw historical instruction
and state-field addend, match a fully linked historical reference, and retain
their frozen normalized MATCH witnesses. These three routines have no frozen
complete target digest: their claim remains **linked-historical-reference**.
The 192-byte BGR555 brightness and 172-byte next-controller helpers additionally
match all **364 complete public target-listing bytes**.

The full GLOBALS and Window-35 color-table digests verify original PPU/IPPU,
Settings, Memory and the 512-byte brightness table. The native four-argument
mouse-position call resolves to the already proved eight-byte zero-return leaf
at `0x00104e50`, which writes no output references. The controller's seven-entry
jump table retains `0x001b7dbc`. No PPU, palette or mouse state is duplicated.

Both CPU-reset PPU callees now resolve to native source. The complete Settings
declarations also retain the independently proved PS2 port byte preceding
`ChuckRock`: full target checks require its resulting Justifier field offset.
The earlier CPU/APU/audio routines do not read the shifted fields, and their
existing complete instruction proofs remain unchanged.

Run `python3 tools/run-ppu-reset-source-recovery.py`. The canonical tree has
160 units, 1863 external contracts, 1532 link contracts (251 blocked), and
241 frontier rows (197 address anchors). Frozen historical ledgers, results
and claims remain unchanged. No private-image rerun or full-image identity
is claimed; unselected reference code/data is comparison-only and never executed.

## Complete original native Super FX control module

`src/snes9x/native_fxemu.cpp`, with its original licensed native headers,
restores **all 21 functions and the complete 3456-byte historical text** of
`fxemu.cpp`. The full original raw window retains its frozen digest and all
168 relocations. Every linked instruction matches the original fully linked
historical module, including native register/cache handling, screen pointers,
512-byte reset, execution, breakpoints, stepping and accessors. Code claims
remain **linked-historical-reference**; no fresh private code digest is inferred.

The complete 2280-byte original state/data section independently matches its
frozen provider-linked target digest, including all original dispatch-pointer
and mode-selection cells. The complete 6672-byte instruction-table data section
also retains its frozen raw digest and geometry. The native 2044-byte GSU,
all dispatch arrays and static mode tables are reused through extern aliases.
No replacement GSU or function tables are allocated.

The native `S9xFxReset(FxInit_s*)` contract now closes the last unresolved
callee introduced by the original CPU reset module. Original C++ ABI names
are retained for all other Super FX exports. Run
`python3 tools/run-native-fxemu-source-recovery.py`.

The canonical tree now contains 161 units, 1867 external contracts, 1536 link
contracts (250 blocked), and 240 frontier rows (196 address anchors). Frozen
historical ledgers, results and claims remain unchanged. No fresh private-image
rerun or full-image identity is claimed.

The decomp.dev report groups the same fixed 1041-function universe into 106
current source groups after adding the native Super FX module (previously 105).
Both group-count guards are updated to the actually derived grouping. Function
counts, code-byte totals, frozen image/chunk metrics and target hashes remain
unchanged; source grouping is not a new binary comparison.

## Native Super FX execution and CPU IRQ bridge

The original 184-byte `S9xSuperFXExec` body is now part of
`src/snes9x/ppu_reset.cpp`, and all **184/184 provider-linked target bytes**
match the frozen V51 digest. The routine retains the actual PS2 Settings
layout, register checks, native `FxEmulate(uint32)` calls at `0x001309c4`,
and native `S9xSetIRQ(uint32)` at `0x00116128`. Both callees now have canonical
native implementations, so CPU execution's Super FX address anchor is closed.

The earlier five PPU routines retain their exact proof scope and bytes. Their
shared TU now contains six routines and 3556 native instruction bytes; the
184-byte execution bridge has its own complete target proof. Run
`python3 tools/run-superfx-execution-source-recovery.py`.

The canonical tree remains at 161 units, with 1866 external contracts, 1535
link contracts (249 blocked), and 239 frontier rows (195 address anchors).
The report's current 106 source groups and all frozen historical binary
results/claims remain unchanged. No fresh private-image rerun is claimed.


### Native HDMA setup and scanline execution

Recovered the original native `S9xStartHDMA` (176 bytes at `0x0012b3e8`)
and `S9xDoHDMA` (1292 bytes at `0x0012b498`) in `src/snes9x/native_hdma.cpp`.
Both CPU execution callees now resolve to canonical implementations.
The original channel flags, line counters, indirect addressing, all eight
transfer modes, repeat behavior, Hook VRAM exclusion, Uniracers OAM fix and
64-bit CPU cycle accounting are retained. No native state is duplicated.

The public source proof rebuilds the pinned Snes9x 1.41-1 DMA module with
EE GCC 3.2.2 and checks its frozen complete 9320-byte code-window hash.
Isolation retains every instruction and field addend; only the scanline
jump-table addend changes by 24 bytes when its unused DMA prefix is removed.
Placing that table at `0x001b1f38` produces all 1468 identical bytes against
a fully linked original-source historical reference and reproduces its table.
The frozen normalized MATCH witnesses remain unchanged. These are linked
historical-reference proofs, with no independently captured complete target
digest or fresh private-image rerun claimed.

The frozen full GLOBALS data hash proves the geometry of the original DMA,
CPU, PPU, Settings, debug state, seven-byte game-fix structure, both eight-entry
pointer tables and mode-byte-count table. Native memory callees retain their
already proved ABI and entry addresses; register writes retain the actual
`S9xSetPPU` address contract. Unselected historical DMA context is comparison
context only and is neither executed nor promoted by this proof.

### Native PPU/CPU register access and horizontal timer

Recovered `S9xUpdateHTimer`, `S9xSetPPU`, `S9xGetPPU`, `S9xSetCPU`,
`S9xGetCPU` and the PPU-local OAM/CGRAM helpers in
`src/snes9x/native_ppu_registers.cpp`. All seven routines preserve their original
native signatures and complete historical instructions, totaling **13580 bytes**.
The public proof reproduces the complete frozen 18580-byte historical PPU code
window, the full original GLOBALS data hash and the geometry of shared state.

All selected provider-linked bytes match a fully linked original-source
reference. `S9xGetPPU`, `S9xSetCPU` and the CGRAM helper additionally match
**6292 complete target bytes** from previously frozen public digests. The other
7288 bytes retain linked historical-reference and normalized MATCH evidence;
they are not promoted to independently captured complete target hashes.
The original 2724 jump-table bytes and both eight-byte VRAM tables retain their
placement and values. No CPU, PPU, APU, DMA or controller state is duplicated.

Memory readers and writers and native HDMA now call canonical native register
implementations. `CMemory::FixROMSpeed`, SRTC, SPC7110, IRQ, brightness and Super
FX callees keep their established ABIs. The original zero-argument `rand` uses
its original address contract: the earlier explicit-state model cannot supply
that signature. Run `python3 tools/run-native-ppu-registers-source-recovery.py`.

### Native general DMA and its audited partitions

Recovered the full **6388-byte** `S9xDoDMA` in `src/snes9x/native_dma.cpp`, together
with its local OAM (748 bytes) and CGRAM (532 bytes) helpers. The two audited
boundaries at `0x00129af4` and `0x0012a400` are partitions of the same contiguous
original routine, rather than separate implementations. Both complete partitions
match their frozen target digests after all providers are placed. CGRAM also
matches its complete target digest: **6920 provider-linked target bytes** total.
All **7668 selected bytes** match a fully linked original historical reference;
the OAM helper retains its narrower historical-reference proof scope.

The proof rebuilds the pinned complete 9320-byte DMA code window, preserves
all 24 general-DMA jump-table bytes and checks original shared-state geometry.
All transfer modes, DMA directions, VRAM/OAM/CGRAM writes, S-DD1 lookup,
SPC7110 bank-50 wrapping, SA-1 character conversion, APU execution, HBlank
processing and 64-bit CPU cycle accounting retain the original instructions.
Native allocation calls retain `_Znaj` and `_ZdaPv` address contracts because
the earlier callback/opaque models have incompatible signatures. Run
`python3 tools/run-native-dma-source-recovery.py`.

The integrated tree now has **164 canonical translation units**, **1866 external
contracts**, **1535 link contracts** (1287 resolved, 248 blocked), and **238 provider
frontier rows** (194 address anchors, 39 compatibility-storage providers and five
semantic aliases). The source-address-alias ledger remains 331/345 proved, with
14 intentionally blocked aliases. Generated source-unit totals now derive from
the canonical manifest rather than stale literal counts.

All **71 maintained source-recovery proofs pass**. The report still derives 106
function source groups. All 1041 function-audit results, complete image metrics,
payload hashes and original full-file proof claims remain frozen. Public
requester/provenance hashes were refreshed; no fresh private-image rerun or new
replacement-ELF comparison is claimed.

### Partial-link validation after retiring provisional data consumers

The source-address and link-contract gates now honor the explicit
`retired-target-data` rows in `analysis/source_tree/special_ownership.tsv`.
Those 15 historical identities remain in public ledgers, while their removed
provisional consumers remain absent from the compiled aggregate. The gates
still reject unexpected missing references or a retired consumer returning.
The semantic-alias check also accepts a strong text alias to weak canonical
text, as emitted by EE binutils for `memmove_like` and `memmove`, while rejecting
data symbols and differing addresses. Regression tests cover both cases.

Fresh partial-link checks preserve allocated sections through both zero-byte
gates: 1851 live externals become 1520 after source aliases, then 248 after link
contracts. A namespace-only check using the ten frozen private-asset addresses
closes the remaining **238 -> 0 undefined globals** with the reviewed provider
plan and compatibility storage. It does not consume or verify private asset
payloads, establish image identity or replace the original private-asset gate.

Final repository validation: `make check` passes, including 604 tool tests
(one existing skip), generated-document checks, host syntax and every public
identity/provenance gate. `make source-recovery-check` passes all 71 proofs.

### Native SA-1 memory, registers, DMA and character conversion

Recovered the remaining original `sa1.cpp` module in `src/snes9x/native_sa1.cpp`:
**16 routines, 6172 instruction bytes**, with 12 global native entries and four
local helpers. This covers reset, snapshot restoration, BWRAM mapping, byte/word
access, PC mapping, register reads/writes, character conversion, internal DMA,
variable-length reads and opcode selection. The already recovered 192-byte
`S9xSA1Init` remains in `native_chip_resets.cpp`; initialization and shared state
are not duplicated.

The proof recompiles the pinned Snes9x 1.41-1 archive with EE GCC 3.2.2. It checks
all 6364 original code bytes, including the frozen 6256-byte code-window prefix,
then compares every selected instruction against a fully linked historical
reference. Eight routines additionally match **1632 complete target instruction
bytes** from committed assembly listings. The other 4540 bytes retain their
linked historical-reference and frozen normalized MATCH evidence. All **632
jump-table bytes** match the original linked reference and frozen target digest.
Run `python3 tools/run-native-sa1-source-recovery.py`.

The full frozen GLOBALS data hash validates CPU, Memory, SA-1, SA-1 registers and
OpenBus addresses and extents. The complete **21872-byte original SA1CPU data
section** is also reproduced, proving the four 1024-byte opcode-table provider
geometries. `M0X0` starts at `0x003f5840` and `M0X1` at `0x003f5c40`; these original
identities are checked before linking. The local SA-1 cycle helper is proved at
`0x0015f15c` using its complete target instructions, independently of older
relocation-normalized CPU-helper identity guesses.

Native PPU register access and DMA now call canonical `S9xGetSA1` and `S9xSetSA1`.
The tree contains **165 canonical translation units**, **1868 external contracts**,
**1537 link contracts** (1291 resolved, 246 blocked), and **236 provider-frontier
rows** (192 address anchors, 39 compatibility-storage providers, five semantic
aliases). The four new native opcode-table imports have their own source proof;
the historical 1265-row unnamed-data roster remains unchanged. Runtime requester
refreshes preserve all captured hashes and validate before dependent data gates.

Fresh partial-link checks preserve allocated bytes through both alias gates:
**1853 -> 1522 -> 246** live externals. The namespace-only check binds the ten
frozen private-asset addresses and closes **236 -> 0 undefined globals**, without
supplying private asset payloads. The report now derives **107 function source
groups** from current ownership. The original 1041 function results, 722892 code
bytes and all complete image metrics, payload hashes and proof claims remain
frozen; no fresh private-image or replacement-ELF comparison is claimed.

Validation passes: `make source-tree-check` verifies all 165 EE translation
units, `make check` runs 604 tool tests (one existing skip) and every public gate,
and `make source-recovery-check` passes all **72 maintained proofs**. The native
SA-1 proof also passes after the final source formatting cleanup.

### Native SA-1 instruction dispatch and IRQ entry

Recovered `S9xSA1MainLoop` (256 bytes at `0x0016efa0`) and
`S9xSA1Opcode_IRQ` (296 bytes at `0x0016ded4`) in
`src/snes9x/native_sa1_execution.cpp`. The loop retains pending-IRQ handling,
wakeup from WAI, the three-opcode execution limit, early stopping and the
original PC-at-opcode-start tracking. IRQ entry preserves bank/PC/status stack
writes, OpenBus, decimal/IRQ flags and the original register-selected vector.
Both routines reuse canonical native SA-1 memory callees and shared state.
CPU execution now calls the canonical loop rather than an absolute address.

All **552 raw instruction bytes** preserve every original state-field addend
before relocation and match a fully linked historical reference afterward.
The proof recompiles the complete frozen **67560-byte SA1CPU code window**
and retains both normalized MATCH witnesses. These selected code claims are
linked historical-reference proofs; no independent complete target-code digest
or fresh private-image comparison is inferred from them.

The full GLOBALS source hash checks all 24 historical shared-provider geometries.
Every import in the complete reference object uses its actual original address,
including the native byte/word memory routines and C++ personality. The complete
**21872-byte original SA1CPU data section**, with 1411 relocations, reproduces
its frozen linked target digest `bb4e64679d46f3cc1fa54fc08ccaee1dc1102e8a910a039116a9583dd52d7a64`.
This also checks all four 1024-byte opcode tables and their original helper
addresses. Only the two selected routines are promoted; the full historical
object is comparison context, and no shared data or tables are duplicated.
Run `python3 tools/run-native-sa1-execution-source-recovery.py`.

The canonical tree now has **166 translation units**, **1867 external contracts**
and **1536 link contracts** (1291 resolved, 245 blocked). The provider frontier
contains **235 rows**: 191 address anchors, 39 compatibility-storage providers
and five semantic aliases. Fresh zero-byte alias gates preserve allocated bytes
through **1852 -> 1521 -> 245** live externals; the namespace-only check uses the
ten frozen private-asset addresses and closes **235 -> 0 undefined globals**.
Private payloads are not supplied by that namespace check. The 107 report source
groups, 1041 function-audit results and complete image proof fields remain
unchanged; consumer ownership and public input hashes are refreshed.

Validation passes: canonical EE compilation covers all 166 translation units,
`make source-recovery-check` passes all **73 maintained proofs**, and
`make check` passes all public gates and 604 tool tests (one existing skip).

### Native main-CPU IRQ and NMI entries

Recovered `S9xOpcode_IRQ` at `0x00127b78` and `S9xOpcode_NMI` at
`0x00127e00`, each 648 instruction bytes, in
`src/snes9x/native_cpu_interrupts.cpp`. Both retain native/emulation stack
writes, packed status, OpenBus, decimal/IRQ flags, bank clearing, SA-1 vector
overrides and the original six/twelve-cycle interrupt entry adjustment.
The functions reuse shared CPU, internal CPU, registers, Settings and Memory
storage, plus the canonical native memory callees; no state is duplicated.

All **1296 raw instruction bytes** preserve every original field addend and
match the complete selected instructions in a fully linked historical
reference. The proof independently recompiles the frozen **78772-byte CPUOPS
code window** and GLOBALS state section, checking 28 historical shared-provider
geometries, including the 36-byte internal CPU object. Every import in the full
reference uses its actual address. The frozen normalized target MATCH witnesses
remain unchanged; no independent complete target-code digest is inferred.
Run `python3 tools/run-native-cpu-interrupts-source-recovery.py`.

CPU execution now imports the original C++ symbols `_Z13S9xOpcode_IRQv` and
`_Z13S9xOpcode_NMIv`, replacing its two plain-name address contracts. Its full
**2448 raw and linked historical instruction bytes** remain unchanged. The
canonical `S9xSetPCBase` build also now uses the existing historical source-proof
profile: `VAR_CYCLES`, the original ABI and optimization options restore its
**364 bytes** and timing updates, replacing the prior 284-byte default-profile
object. Its proof uses that same canonical profile and still reproduces all
364 public target-listing bytes with 29 relocations.

The canonical tree has **167 translation units**, **1613 owned definitions**,
**1865 external contracts** and **1534 link contracts** (1291 resolved, 243
blocked). The provider frontier contains **233 rows**: 189 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1850 -> 1519 -> 243** live externals;
the namespace-only check binds the ten frozen private-asset addresses and
closes **233 -> 0 undefined globals** without private asset payloads.

The 107 report function groups, 1041 original audit entries, 722892 code bytes
and complete-image proof claims, hashes and results remain unchanged. Consumer
ownership and public input hashes are refreshed. Validation passes:
`make source-recovery-check` runs **74/74 maintained proofs**, canonical EE
compilation covers all 167 units, and `make check` verifies all public gates
and 604 tool tests (one existing skip). No fresh private-image or replacement
ELF comparison is claimed.

### Native controller updates, peripheral callbacks and C4/ST018 register IO

Recovered three PPU controller paths in `src/snes9x/native_controllers.cpp`:
`ProcessSuperScope` (276 bytes at `0x0015cce4`), `S9xUpdateJustifiers` (536 at
`0x0015cea4`) and `S9xUpdateJoypads` (632 at `0x0015d0bc`). They retain opposite
joypad-direction filtering, automatic input-register population, port swapping,
mouse/Super Scope dispatch, beam latching and alternating Justifier players.
Four original eight-byte PS2 callbacks now export their native signatures:
`JustifierOffscreen`, `JustifierButtons`, `S9xReadSuperScopePosition` and
`S9xReadMousePosition`. Their frozen leaf behavior is unchanged. PPU mouse
processing now imports the canonical native mouse callback; all 3372 historical
PPU reset/helper instruction bytes still match the existing source proof.

`src/snes9x/native_chip_io.cpp` supplies `S9xGetC4` (24 bytes at `0x0010c328`),
`S9xGetST018` (8 at `0x001701fc`) and `S9xSetST018` (40 at `0x00170204`).
C4 reuses the original shared RAM pointer. ST018 retains the original `0x81`
dummy read and diagnostic write, including its complete 24-byte target string.
No writable shared state is duplicated. The original Justifier last-player
byte is imported at `0x0042e888`; the independent source has a zero-fill
section, and its consumed one-byte extent and zero hash match the frozen range.

All **1548 selected instruction bytes** match historical source or independent
frontend leaf reconstruction. Six routines reproduce **672 complete target
instruction bytes**, including the full frozen 632-byte joypad target digest.
The remaining four use complete linked historical-reference proofs with frozen
normalized target witnesses. The proof independently recompiles the full
18580-byte PPU code window and GLOBALS data section, checks shared-state geometry,
retains the frozen 24-byte C4 source slice and reproduces all 24 ST018 target data
bytes. Unselected historical context remains comparison-only.
Run `python3 tools/run-native-controller-chip-io-source-recovery.py`.

CPU execution now calls the canonical `S9xUpdateJoypads`. Its one-argument PS2
`S9xReadJoypad` dependency remains a reviewed address provider at `0x00104bbc`;
the earlier multitap model uses an additional RPC context and cannot supply this
ABI. Its later source contract is verified separately from the frozen 216-row
named-data tranche. Original function matching, payload hashes and image claims
are preserved; consumer ownership and dependent public manifest hashes change.

The canonical tree has **169 translation units**, **1624 owned definitions**,
**1862 external contracts** and **1531 link contracts** (1291 resolved, 240
blocked). The provider frontier has **230 rows**: 186 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1847 -> 1516 -> 240** live externals,
and the namespace-only check binds ten frozen private-asset addresses and
closes **230 -> 0 undefined globals** without private payloads. The report keeps
107 function groups and all 1041 original audit entries; 337 explicit source
promotions now have checked evidence.

Validation passes: canonical EE compilation covers all 169 units,
`make source-recovery-check` passes **75/75 maintained proofs**, and `make check`
passes every public gate and 604 tool tests (one existing skip). No fresh
private-image or replacement-ELF comparison is claimed.

### 2026-10-08 — Native mode-2 ROM conversion and PS2 message callback

Recovered `S9xDeinterleaveMode2` (544 bytes at `0x001520b8`) and the real
three-argument `S9xMessage` callback (8 bytes at `0x001056b0`) in
`src/snes9x/native_rom_deinterleave.cpp`. The ROM path retains the original
Settings display-color update, block permutation, allocation-failure behavior,
three-way 32-KiB swaps, ROM reinitialization and reset sequence. Settings and
Memory reuse their original shared providers; no writable state is duplicated.
The PS2 message callback retains its independently frozen no-op behavior.

Both routines reproduce **552 complete target instruction bytes**. The isolated
ROM routine differs from historical raw code only at the verified diagnostic
string LO16 addend: the historical literal sits at `.rodata+0xe8`, whereas the
isolated literal begins at zero. Placing both at the original literal address
`0x001b64c0` reproduces the complete frozen target digest. All 56 literal bytes,
including padding, match the independently frozen MEMMAP rodata prefix. The
runner also recompiles the complete historical GLOBALS data section and checks
Settings/Memory geometry. The native `CMemory::InitROM(bool8)` dependency is a
separate reviewed ABI/address contract at `0x001522d8`, not an alias to an older
context model; unselected historical methods remain comparison-only.
Run `python3 tools/run-native-rom-deinterleave-source-recovery.py`.

The canonical tree has **170 translation units**, **1627 owned definitions**,
**1862 external contracts** and **1531 link contracts** (1291 resolved, 240
blocked). The provider frontier remains **230 rows**: 186 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1847 -> 1516 -> 240** live externals;
ten frozen private-asset addresses then close **230 -> 0 undefined globals**
in the namespace-only check, without supplying or verifying private payloads.
All 1041 original audit entries and 107 function groups are retained; there are
338 checked source promotions. Frozen code/data results and image claims remain
unchanged; only consumer ownership and public build metadata are refreshed.

Validation: all 170 canonical EE units compile, all **76/76 maintained recovery
proofs** pass, and `make check` passes the public gates and 604 tool tests (one
existing skip). No fresh private-image or replacement-ELF comparison is claimed.

### 2026-10-08 — Native C4 line drawing and sprite disintegration

Recovered `C4DrawLine` (540 bytes at `0x0010cbb0`) and `C4SprDisintegrate`
(580 at `0x0010d4f0`) in `src/snes9x/native_c4_raster.cpp`. The line helper
retains the two endpoint transforms, signed fixed-point stepping, clipping and
two bitplane writes. Sprite disintegration retains its scale/center arithmetic,
packed pixel reads, four-plane writes and 32-bit memset length. Both share the
original C4 RAM pointer and signed-short math state; no writable state is added.
The existing canonical wireframe implementation now calls the native line
helper directly, retiring its previous reviewed semantic link alias.

All **1120 selected instruction bytes**, including original relocation addends,
match the independent archive-pinned PS2 historical source profile. Complete
selected historical placements also match. Sprite disintegration additionally
reproduces **580 complete frozen target instruction bytes**; line drawing keeps
its frozen normalized target witness and linked historical-reference proof.
The runner verifies the frozen source code slices, shared state geometry and
canonical math/memset callee ownership. Unselected historical code remains
comparison-only. Run `python3 tools/run-native-c4-raster-source-recovery.py`.

The canonical tree has **171 translation units**, **1630 owned definitions**,
**1861 external contracts** and **1530 link contracts** (1290 resolved, 240
blocked: 1255 address anchors and 35 semantic aliases). The provider frontier
remains **230 rows**: 186 address anchors, 39 compatibility-storage providers
and five semantic aliases. Fresh partial links preserve allocated bytes through
**1846 -> 1515 -> 240** live externals. The namespace-only check then binds ten
frozen private-asset addresses and closes **230 -> 0 undefined globals** without
supplying or verifying private payloads. All 1041 audit entries, 107 report
function groups and 338 checked source promotions are retained. Original payload
hashes, results and image claims are unchanged; public consumer ownership changes.

Validation: all 171 canonical EE units compile, **77/77 maintained recovery
proofs** pass, and `make check` passes every public gate and 604 tool tests (one
existing skip). No fresh private-image or replacement-ELF comparison is claimed.

### 2026-10-08 — Native C4 wave renderer and bitmap table

Recovered `C4BitPlaneWave` (584 bytes at `0x0010d2a8`) and its original 80-byte
bitmap offset table at `0x00335a00` in `src/snes9x/native_c4_wave.cpp`. The routine
retains wave height sampling, alternating bitplane masks, packed PS2 reads and
bytewise writes. Its C4 RAM comes from the existing original Memory provider.
The table is the sole local data object; no independent runtime state is added.

All **584 complete target instruction bytes** and **80 target data bytes** match
the frozen independent evidence. Four historical table LO16 addends change from
`.data+0x30` to zero in the isolated TU; each difference is checked explicitly,
and placing the native table at the original address reproduces the full target
code digest. The independent source recipe verifies the official archive,
PS2 packed-access patches and V78 allocation profile. Its complete 2176-byte
C4 table prefix matches the frozen window-35 data witness. Unselected historical
code and metadata remain comparison-only.
Run `python3 tools/run-native-c4-wave-source-recovery.py`.

The canonical build now automatically constructs the already-proved
`mips-local-t5-before-t4` compiler profile for this TU alone. It reuses the
historical C++ bootstrap's host build objects and leaves the canonical compiler
unchanged. All **171 prior translation-unit object fingerprints** remain exactly
unchanged; the proof also verifies the canonical cc1plus hash before/after profile
construction. This requires the complete historical C++ bootstrap build tree,
as the existing V78 source recipe already did.

The canonical tree has **172 translation units**, **1632 owned definitions**,
**1861 external contracts** and **1530 link contracts** (1290 resolved, 240
blocked). The provider frontier remains **230 rows**: 186 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1846 -> 1515 -> 240** live externals;
ten frozen private-asset addresses then close **230 -> 0 undefined globals**
in the namespace-only check without supplying or verifying private payloads.
All 1041 audit entries, 107 function groups and 338 checked source promotions
are retained. Frozen code/data results, source pins and image claims are preserved;
consumer provenance and canonical build metadata are refreshed.

Validation: all 172 canonical EE units compile, **78/78 maintained recovery
proofs** pass, and `make check` passes every public gate and 604 tool tests (one
existing skip). No fresh private-image or replacement-ELF comparison is claimed.

### 2026-10-08 — Native PS2 sound callback

Recovered the native C-ABI `S9xGenerateSound` frontend callback (8 bytes at
`0x00101904`) in `src/ps2/native_sound_callback.c`. The original PS2 callback is
a no-op; the canonical CPU execution path now resolves directly to this source.
Its archive-pinned declaration/caller and independently frozen raw-equal leaf
reproduce **all eight complete target instruction bytes**. No storage or imports
are added. Run `python3 tools/run-native-sound-callback-source-recovery.py`.
The later CPU address provider is retired without changing the historical
216-row named-data tranche or the existing CPU execution instruction proof.

The canonical tree has **173 translation units**, **1633 owned definitions**,
**1860 external contracts** and **1529 link contracts** (1290 resolved, 239
blocked). The provider frontier has **229 rows**: 185 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1845 -> 1514 -> 239** live externals;
ten frozen private-asset addresses then close **229 -> 0 undefined globals**
in the namespace-only check, without supplying or verifying private payloads.
All 172 preceding canonical object fingerprints, 1041 original audit entries,
107 report function groups and frozen code/data results are preserved. There
are now 339 checked source promotions.

Validation: all 173 canonical EE units compile, **79/79 maintained recovery
proofs** pass, and `make check` passes every public gate and 604 tool tests (one
existing skip). No fresh private-image or replacement-ELF comparison is claimed.

Next C4 investigation: the independent high-level `C4DoScaleRotate` body produces
1208 bytes with the portable historical SAR fallback, but its register allocation
and linked digest still differ from the frozen V81 target witness. A second-mask
read variant produces 1240 bytes and also differs. These probes remain research
artifacts outside canonical source; no matching promotion is made for them.

### 2026-10-08 — Fifteen native ROM and RAM mapping methods

Recovered the complete **15-method, 12816-byte** mapping interval from
`0x00153674` through `0x00156884` in `src/snes9x/native_rom_maps.cpp`:
MapRAM, MapExtraRAM, LoROM, BSLoROM, HiROM, Tales, Alpha, SuperFX, SA1,
LoROM24MBS, Sufami Turbo, SRAM512K, BSHiROM, Jumbo LoROM and SPC7110 HiROM.
Two previously modeled helpers receive their first checked source promotions;
thirteen older low-level promotions now point to native C++ methods. Genuine
method signatures, map sentinels, timing constants and all original shared
Memory/Settings/SA1/SRAM providers are retained.

All **12816 selected instruction bytes** reproduce the fully linked historical
reference. HiROM and Tales additionally reproduce **2116 complete target code
bytes**, independently pinned by V51. The isolated **8-byte Tales literal** also
matches the complete frozen target rodata prefix at `0x001b6728`. The other
thirteen methods retain strict frozen normalized target witnesses and complete
linked historical equality; no new full target-code digest is inferred for them.
Run `python3 tools/run-native-rom-maps-source-recovery.py`.

The proof separately rebuilds the earlier LoROM/BSLoROM Settings profile and
V51's unpatched diagnostic/literal context. It bounds every difference to the
three independently verified native SETA/BS field LO16 corrections and one
historical literal displacement. Isolation changes only the Tales literal LO16
and two scratch-provider LO16 fields. The existing bank-biased address contract
`DAT_00426820+0x6000` names the original 8 KiB buffer at `0x0042c820`; original
placement reproduces all selected instructions without allocating another
buffer. Historical `.bss` is checked as zero-fill geometry, never read as file
payload. Compiler-generated frame metadata is separately bounded; it is not
claimed as newly recovered target metadata.

SPC7110 retains the genuine zero-argument C++ initializer
`_Z14S9xSpc7110Initv` at `0x001806a4`. The earlier lifted context model remains
a separate implementation. This introduces one reviewed target-address call
contract, leaving the canonical tree at **174 translation units**, **1649 owned
definitions**, **1861 external contracts** and **1530 link contracts** (1290
resolved, 240 blocked). The provider frontier has **230 rows**: 186 address
anchors, 39 compatibility-storage providers and five semantic aliases.
Fresh partial links preserve allocated bytes through **1846 -> 1515 -> 240**
externals; ten frozen private-asset addresses then close **230 -> 0 undefined
globals** in the namespace-only check, without supplying private asset bytes.

All **173 preceding canonical source objects** retain their exact fingerprints.
There are now **341 checked source promotions**. All 1041 audit entries, 107
report function groups, frozen binary payload hashes, results, source pins and
image claims remain unchanged. Only consumer ownership changes in the existing
unnamed-data and data-backing ledgers.

Validation: `make source-tree-check` verifies all 174 canonical EE units;
**80/80 maintained recovery proofs** pass; `make check` passes every public gate
and **604 tool tests** (one existing skip). No fresh private-image or
replacement-ELF comparison is claimed.

### 2026-10-08 — Complete native SA-1 opcode core: 67008 instruction bytes

Recovered **465 native opcode/helper routines and 67008 instruction bytes** in
`src/snes9x/native_sa1_opcodes.cpp`, with original types, addressing helpers and
arithmetic bodies in `src/snes9x/native_sa1_opcode_state.h`. The four native
256-entry dispatch tables add **4096 data bytes**, counted separately. Existing
IRQ and main-loop owners retain their 552 bytes; those bytes are excluded from
this batch. The batch exceeds the requested 50000-byte instruction threshold
by 17008 bytes, without counting headers, comments, tables or compiler metadata.

Every new routine preserves its original size and binding. All **67008 linked
instruction bytes** match the independently rebuilt historical reference at the
original function addresses, including local helper calls and shared-state
operands. The maintained proof first authenticates the frozen complete
67560-byte SA1CPU source window and its 5131 text relocations, the original
GLOBALS geometry, and the complete 21872-byte target-linked historical data
digest. The four selected native tables then reproduce the corresponding
complete target-linked data slices. Per-function raw, normalized and linked
hashes are retained in `analysis/functions/native_sa1_opcodes_exact_67008.tsv`;
separate table hashes are in
`analysis/functions/native_sa1_opcode_tables_exact_4096.tsv`.
Run `python3 tools/run-native-sa1-opcodes-source-recovery.py`.

All scratch state reuses existing original providers. `Work32` and `Int8` use
assembler expressions over the existing `DAT_0035b752` and `DAT_0035b75a`
anchors; their original offsets are checked before linking. No duplicate SA-1,
register, memory or arithmetic state is allocated. Source-owned opcode tables
are the only new sized data definitions. Compiler-generated frame records are
excluded from the recovered-byte count and from new target-metadata claims.

The 465 routines comprise five existing audit entries and 460 additional
internal entries outside the frozen 1041-function manifest. Five audited helper
promotions now reference native code; four replace earlier low-level source
models and one is new, leaving **342 checked source promotions**. The manifest
membership and all matching evidence remain unchanged. The report now groups
its same 1041 entries into **108 source groups**; this is an ownership change,
not an enlargement of the frozen function audit.

The canonical tree has **175 translation units**, **2119 owned definitions**,
**1861 external contracts** and **1530 link contracts** (1290 resolved, 240
blocked). Its provider frontier remains **230 rows**: 186 address anchors,
39 compatibility-storage providers and five semantic aliases. Fresh partial
links preserve allocated bytes through **1846 -> 1515 -> 240** externals;
ten frozen private-asset addresses then close **230 -> 0 undefined globals**
in the namespace-only check, without supplying private asset payloads.
All **174 preceding canonical source objects** retain their exact fingerprints.
All frozen binary-identity JSON manifests remain unchanged. Existing unnamed
data and data-backing ledgers change only consumer requesters.

Validation: all **175 canonical EE units** compile; **81/81 maintained source
recovery proofs** pass; `make check` passes every public gate and **604 tool
tests** (one existing skip). Code proof remains at the linked historical
reference level; no fresh private-target or replacement-image comparison is
claimed for this batch.

### 2026-10-08 — Native CPU, Super FX and rendering: 206104 instruction bytes

Recovered **1094 native routines / 206104 new instruction bytes** from the
Snes9x 1.41-1 archive pinned by SHA-256
`5e8b72c88c889464746e2f2f10449b9b324451c095a343081057f8f7ceb8378b`.
The maintained proof rebuilds the historical objects with EE GCC 3.2.2,
authenticates their complete frozen raw code windows and relocation rosters,
then compares every selected instruction after linkage at its original address.

| Native module | Routines | New linked instruction bytes | Function ledger |
|---|---:|---:|---|
| CPU opcodes and helpers | 464 | 77476 | `analysis/functions/native_cpu_opcodes_exact_77476.tsv` |
| Super FX opcodes and helpers | 602 | 73372 | `analysis/functions/native_fx_opcodes_exact_73372.tsv` |
| Graphics and rendering | 28 | 55256 | `analysis/functions/native_gfx_exact_55256.tsv` |
| Total | 1094 | 206104 | `analysis/functions/native_core_206104_config.json` |

The instruction count exceeds 200000 by **6104 bytes**. It excludes headers,
comments, tables, compiler metadata, the existing IRQ/NMI routines, and the
already native CPUShutdown and SelectTileRenderer weak helpers. The original
StartScreenRefresh and EndScreenRefresh functions remain outside the new module:
their PS2 frontend callback identities are not supplied by this batch. The
comparison-only reference gives five unknown callback imports explicit zero
placeholders, and the proof rejects any use of them by selected instructions
or rodata. No byte of those excluded functions is promoted.

All original sizes and local/global bindings are preserved. The four CPU
opcode tables, Super FX bank/dispatch arrays and font objects reproduce another
**10516 data bytes**, counted separately. Both complete rodata sections reproduce
**7456 bytes** and retain their independent frozen target-linked digests. The
entire **6672-byte Super FX data section**, including its existing compiler
records, also matches its frozen target digest; those records add no recovered
instruction bytes. The original GLOBALS and GSU storage remains external through
existing address providers and checked offset expressions. The rendering path
retains the original zero-argument C++ ComputeClipWindows call at `0x00114818`.

The aggregate linked instruction SHA-256 is
`2036b0de9609af7473f6ee1b37258b4e4bff242f53f28b9bffcaf821481fca75`.
Run `python3 tools/run-native-core-200k-source-recovery.py` or
`make source-recovery-check` to reproduce the proof. Its new RenderLine and
S9xUpdateScreen definitions replace their former external model bindings.
Thirty-two existing audited entries now trace this lot's native functions;
the frozen audit still contains 1041 entries, grouped into **110 source groups**,
with **348 checked source promotions**. The additional internal functions are
tracked by the native ledgers without enlarging that audit.

The canonical tree has **178 translation units**, **3228 owned definitions**,
**1860 external contracts** and **1529 link contracts** (1288 resolved, 241
blocked). Its remaining **231 providers** comprise 187 address anchors,
39 compatibility-storage entries and five semantic aliases. Namespace-only
partial links close **1845 -> 1514 -> 241** externals, then **231 -> 0** after
ten frozen private-asset addresses are supplied. This check supplies no private
asset payloads. All **175 preceding canonical objects** remain byte-identical.
Frozen binary geometry, source pins, payload hashes and comparison results are
preserved; public consumer provenance and its dependent hashes are refreshed.

Validation: **178/178 canonical EE units**, **82/82 maintained recovery proofs**,
`make check`, and **604 tool tests** (one existing skip). This batch proves
complete selected code against linked historical references and the stated
frozen data witnesses; it does not claim a fresh private ELF or whole-image run.

### 2026-10-08 — Eight-module native bulk recovery: 68332 instruction bytes

Prepared the available tile, 2xSaI, DSP, APU, memory, sound and snapshot
functions together, then compared every selected instruction after linking.
The canonical batch contains **132 new native functions / 68332 instruction
bytes**. Previously proved echo-delay and echo-write functions retain their
existing owners and are excluded from this total.

| Module | New functions | Instruction bytes |
| --- | ---: | ---: |
| Tile renderers and original weak pixel writers | 55 | 48552 |
| 2xSaI filters | 10 | 6888 |
| DSP arithmetic and DSP2 helpers | 25 | 4592 |
| APU lifecycle, envelope, control and timer helpers | 6 | 1576 |
| Memory scoring, interleave override and SRAM helpers | 9 | 1924 |
| Sound controls and block decoders | 22 | 4076 |
| Snapshot wrappers and block helpers | 4 | 456 |
| Original snapshot block reader | 1 | 268 |
| Total | 132 | 68332 |

`tools/run-native-bulk-source-recovery.py` rebuilds the pinned Snes9x 1.41-1
archive with the maintained PS2 layout and EE GCC 3.2.2 profile. Original types
and declarations are expanded in each isolated unit to preserve the historical
layout without importing unrelated weak definitions from the older source models.
Frozen complete
code windows and inherited matching ledgers authenticate the original source
functions. A second build with function sections permits individual historical
entry placement where the target combines different module profiles. The proof
checks the complete linked instructions, **110816 bytes of sized original
storage**, retained **504-byte readonly slices**, zero-fill geometry and the
canonical symbol ownership map. Compiler unwind metadata is outside these
storage totals. Excluded reference bodies and comparison-only import bindings
are explicitly unclaimed; none of their zero bindings can reach selected code.

The native renderer and selector now reference the recovered original tile
symbols. Their previous instruction digests remain unchanged. The memory RTC
reference reuses the existing typed address anchor, and the sound batch reuses
the already proved native frequency and echo-delay implementations with the
original argument types. Snapshot callbacks, the remaining DSP byte handlers
and the snapshot freeze callback keep reviewed original ABI/address contracts.
Three zlib consumers resolve to existing source implementations. These public
contracts are checked separately from the frozen 216-row Stage-3E data tranche.

`analysis/functions/native_bulk_census.tsv` records **250 functions across ten
examined modules**: 132 newly proved, 24 with an existing native proof, 32 with
a retained canonical owner, and 62 pending. Those 62 comprise 45 without a
complete matching function witness, 15 blocked by the full link comparison and
two with ambiguous historical symbol aliases. This is a module census, not a
remaining-function count for the entire project. The unselected large DSP,
ROM-loading, mixer and snapshot paths, SPC7110 loading paths and clip-window
variant still require further recovery or ABI/layout evidence.

The canonical tree now has **186 units**, **3659 defined symbols** and **1868
external contracts**. There are **1537 link contracts** (1291 resolved, 246
blocked) and **236 remaining providers** (192 address anchors, 39 compatibility
stores and five semantic aliases). Namespace-only links close **1853 -> 1522 ->
246** externals, then **236 -> 0** after ten frozen private-asset addresses are
supplied; no private payloads are supplied by this check. **176 of the 178
preceding canonical objects** remain identical. The two changed objects are the
renderer and selector whose imports now name native tile owners.

Validation: **83/83 maintained recovery proofs**, **186/186 canonical EE units**,
`make check`, and **604 tool tests** (one existing skip). Frozen payload hashes,
source pins, target geometry and comparison results are preserved; only public
consumer provenance and dependent hashes are refreshed. Complete selected code
is proved against linked historical references. This batch does not assert a
fresh private-ELF comparison or a complete native replacement image.

## Native DSP, snapshot and clipping follow-up

The eight-module native batch now proves **147 functions / 78,388 complete
linked historical instruction bytes**, extending the preceding 132-function
batch by **15 bodies / 10,056 bytes**. Six DSP matrix/vector transforms additionally
match every byte in the committed target instruction listing; this disambiguates
legacy windows that reused the same zero-relocation symbol. DSP1GetByte retains
its original 2,048-byte readonly DSP ROM at section offset 896. Snapshot and
legacy snapshot loading retain their own 108-byte local S9xFixCycles helpers at
0x00173c24 and 0x00171160, respectively. Descriptor functions preserve the original
compressed-stream pointer ABI while authenticating their legacy FILE* symbol
witnesses; S9xUnfreezeGame authenticates the stdio witness before comparing the
fully linked compressed-stream implementation.

Native ComputeClipWindows separately matches **4,572/4,572 complete linked target
bytes**. Its qsort declaration uses the independently proved historical signed
32-bit count and stride ABI; the wider bootstrap size_t declaration generated an
extra instruction and different scheduling. Its two 40-byte public upstream
comparators remain unclaimed as target-body recovery because their complete
target bodies were not captured.

This follow-up therefore adds **16 proved bodies / 14,628 instruction bytes**.
Run tools/run-native-bulk-source-recovery.py and
tools/run-native-clip-source-recovery.py, or make source-recovery-check. The
250-entry ten-module census contains 148 newly proved bodies, 54 previously
retained owners/proofs, and 48 pending functions, including the two unclaimed
clip helpers. These are subset counts, not the whole project's remaining work.
All owned native storage and readonly slices are checked separately. No new
private-ELF, complete payload, or replacement-image comparison is claimed.

## Native DSP dispatch and APU DSP follow-up

The eight-module native proof now covers **151 functions / 84,756 complete
linked historical instruction bytes**. This batch adds **four bodies / 6,368
bytes**: DSPOp0A (580), DSPOp0E (128), DSP1SetByte (4,084), and S9xSetAPUDSP
(1,576). Their target entries are 0x0012ce18, 0x0012dde0, 0x0012e750 and
0x0010ad48. All eight original APU functions now have maintained native proofs,
including the earlier separate 1,044-byte S9xResetAPU proof.

DSP1SetByte's 768-byte switch table remains at 0x001b2120. DSP1ROM uses an
explicit readonly section at 0x001b24a0, corresponding to historical readonly
offset 896. This preserves both original relocation destinations while leaving
the 128-byte readonly block for the unselected DSP2 byte handler unclaimed. Each
readonly section is checked separately against its complete linked historical
slice, and the proof rejects additional unclaimed native readonly sections.
The APU retains its complete 992-byte readonly section in original order.
Original typed sound callbacks reuse already proved native C entry points;
remaining math and playback callbacks retain reviewed address/ABI contracts,
without claiming recovery of their bodies.

Run tools/run-native-bulk-source-recovery.py or make source-recovery-check. The
250-entry ten-module census now contains **152 newly proved bodies**, **54
retained owners/proofs**, and **44 pending functions**. Pending entries comprise
35 without a complete frozen witness, seven blocked by full link checks, and
the two clip comparators whose complete original target bodies remain uncaptured.
These counts concern this subset, not the entire project.

The canonical tree retains **187 translation units**, with **3,685 defined
symbols** and **1,878 external contracts**. The 1,547 link contracts include
1,293 resolved and 254 blocked; after the ten private-asset address contracts,
the remaining 244 providers comprise 200 address anchors, five semantic aliases
and 39 compatibility stores. Source-namespace closure is checked separately
from any private payload or complete replacement image. Frozen payload hashes,
source pins, target geometry and earlier comparison results remain unchanged.
No fresh private-ELF comparison is asserted.

Validation for this batch: **604 tool tests passed** (one existing skip),
**84/84 maintained recovery proofs passed**, and **187/187 canonical EE source
units passed**. Namespace-only links reduce 1,863 -> 1,532 -> 254 externals;
ten frozen private-asset addresses, without their payloads, then leave 244 -> 0.

## Native SRAM loading and sound entry-point follow-up

This batch adds **three functions / 580 complete linked historical instruction
bytes**: CMemory::LoadSRAM (356) at 0x00153354, S9xMixSamples (28) at 0x00176578,
and S9xInitSound (196) at 0x00177cec. The eight-module maintained proof now covers
**154 functions / 85,336 bytes**. LoadSRAM reuses the original S-RTC layout and
shared rtc address 0x00423858, already proved by the native calendar module;
its complete callback relocations retain the original RTC and file-I/O ABI.
Sound initialization calls the existing native sound-reset body with its
original bool8 argument. The mixer wrapper and sound-device callback use their
reviewed original entries 0x00176594 and 0x00105cb8 without claiming recovery of
the external mixer body. The complete 64-byte retained sound readonly slice is
checked at original section offset 72, including the device-open error string.

The 250-entry module census now contains **155 newly proved functions**, 54
retained owners/proofs and **41 pending entries** (35 without complete frozen
witnesses, four blocked by full link comparisons and two unclaimed clip helpers).
These are subset counts. Large memmap paths still require preservation of
individual historical strings and the separately placed switch table; their
compacted readonly section is not treated as exact recovery.

The canonical tree retains 187 units, with 3,688 defined symbols and 1,880
external contracts. Its 1,549 link contracts include 1,293 resolved and 256
blocked. After ten private-asset address contracts, 246 providers remain: 202
address anchors, five semantic aliases and 39 compatibility stores. No private
payload or fresh full-ELF comparison is asserted.

Validation: 604 tool tests passed (one existing skip), all 84 maintained source
proofs passed, and all 187 canonical EE units passed. Namespace-only links close
1,865 -> 1,534 -> 256 externals, then 246 -> 0 after ten frozen private-asset
addresses are supplied without payloads. Source ownership and consumer provenance
are updated; frozen binary results, providers and section inventories remain
unchanged.

## Native DSP profile and reader-boundary follow-up

This batch adds **two functions / 308 complete linked target instruction bytes**
outside the unchanged 154-function / 85,336-byte bulk ledger. S9xDSPAtan matches
the public PS2 float variant's complete 208-byte target at 0x0012bf5c, including
its original OR condition and normal-width double intermediates. Its six runtime
imports bind existing canonical runtime providers; no new runtime body claim is
made. Symbol-only .equ directives emit no instructions. The old assembler's
eight-byte code-section alignment is reduced to four in both the canonical
compiler gate and the comparison objects. Only sh_addralign changes: every
section payload, instruction and relocation remains untouched. Both complete
linked functions match the frozen target digest at the actual reviewed entry.
The 16-byte readonly slice at 0x001b20b8 is checked independently against the
original 32-byte normal-double constant section; the existing DSP initializer
owns the following 16-byte slice.

DSP2GetByte matches all 100 target bytes at **0x0012fb78**, the entry named by
PTR_FUN_0034165c in the pinned caller decompile. The old residual label starts
at 0x0012fb84, twelve bytes into the function. Its actual complete body comprises
the last twelve bytes of the adjacent DSP2SetByte capture and the first 88 bytes
of the old reader capture. Both complete captures, their contiguous addresses
and the reconstructed body digest are authenticated before comparison. The
following function's twelve-byte head is excluded. Existing frozen windows,
the 1,041-entry coarse audit and complete-image results are preserved; the old
0x0012fb84 span is not promoted as a complete native body. The typed reader
reuses the original SDSP1 layout and shared address 0x00345628 and owns no state.
DSP2SetByte remains unproved: public variants still differ in their unaligned
word store and register scheduling.

Run tools/run-native-dsp-profiles-source-recovery.py or make source-recovery-check.
The new ledger is analysis/functions/native_dsp_profiles_exact_308.tsv. The
census retains the public double-profile name _Z4Atand with an explicit proved
PS2 profile-variant status and the actual 208-byte size. Its 250 entries now
contain **157 newly proved functions**, **54 retained owners/proofs** and **39
pending entries**: 33 without a complete witness, four blocked after complete
link comparison and two unclaimed clip helpers. These are subset counts.

The canonical tree contains 189 units and 3,690 defined symbols. External
contracts remain 1,880; the 1,549 link contracts retain 1,293 resolved and 256
blocked. The frontier after ten private-asset address contracts remains 246
providers. No fresh private-ELF or complete replacement-image comparison is
claimed.

Validation for this DSP batch: **604 tool tests passed** (one existing skip),
**85/85 maintained proofs passed**, **189/189 canonical EE units passed**,
and host syntax passed for 122 C units. Source-namespace links retain
1,865 -> 1,534 -> 256 externals, then 246 -> 0 after the ten frozen private
addresses are supplied without their payloads.

Resume from the 39 pending census entries. DSP2SetByte variants produce 708 or
716 bytes against the reviewed 720-byte body ending at the proved reader entry;
their word-store addressing and scheduling still differ. DSPOp28 lacks an
authenticated sqrt fallback destination. The large memmap functions need the
original readonly prefix at 0x001b63d8, the dispatch slice at 0x001b1c80 (original
offset 2856), and CRC32table at 0x001b6ef8 (original offset 3328). S9xLoadOrigSnapshot
stdio/zlib profiles still differ from its frozen raw witness. Preserve these
blocks until complete linked comparisons, including their readonly data, pass.

## DSP census retained-profile correction

The public _Z7InitDSPv entry was still listed as pending with its 260-byte
standard-profile size. Its PS2 float-table variant is already owned by
src/snes9x/dsp_table_init.c as S9xInitDSP and has a maintained complete 272-byte
target proof at 0x0012c02c in analysis/functions/dsp_table_init_exact_272.tsv.
The original InitDSP caller in dsp_dispatch.cpp already binds that native
entry. The census now records this retained profile explicitly; it adds no new
functions or instruction bytes. The 250-entry subset therefore contains 157
newly proved bodies, 55 retained owners/proofs and **38 pending entries**
(32 without a complete witness, four blocked after full link comparisons and
two unclaimed clip helpers). Code, canonical ownership and binary evidence are
unchanged. The initializer and dispatcher proofs were rerun for this correction.

## Final native Snes9x source-body archive

The last **38/38 native census entries now have checked-in source bodies**.
Six complete files from the pinned Snes9x 1.41-1 archive preserve the 36 bodies
that were absent from the repository: five DSP1, eight MEMMAP, six SOUNDUX,
four SNAPSHOT, one snaporig and twelve SPC7110 functions. The two remaining
entries are the already checked-in `IntCompare` and `BandCompare` helpers in
`src/snes9x/native_clip.cpp`. This closes the source-body inventory at **zero
source gaps**.

The six archive files contain 303,645 original bytes. Repository text uses
UTF-8; converting it back to Latin-1 reproduces every byte of the pinned
archive, whose SHA-256 is
`5e8b72c88c889464746e2f2f10449b9b324451c095a343081057f8f7ceb8378b`.
The maintained proof verifies those round trips, recompiles all 36 functions
with EE GCC 3.2.2 and checks their historical symbol sizes. It also rebuilds
the two clip helpers and checks their sizes.

These preserved files remain reference-only and do not enter the canonical
link tree. A follow-up public-evidence pass now closes the old witness labels:
all **38/38 bodies have an explicit frozen target relation**. Nine historical
bodies are complete relocation-normalized target matches, the two clipping
comparators reproduce all 80 linked target bytes, and the remaining 27 bodies
map to exact target variants, aggregate windows, an inlined helper, or the
eight-byte SPC7110 logging no-op. The relation ledger is
`analysis/functions/native_pending_target_relations.tsv`.

This does not turn target variants into historical-source matches. Provider-
linked target, relocation-normalized target, exact target assembly and raw
historical source remain separate proof levels. No fresh private-ELF comparison
or complete-image claim is made. The canonical tree remains at **189
translation units**.

Validation for the completed closure: **604 tool tests passed** (one existing
skip), **86/86 maintained recovery proofs passed**, and **189/189 canonical EE
source units passed**. Run
`tools/run-native-pending-archive-source-recovery.py` for the focused archive,
compiler and target-relation gate.

## Post-native full reproduction repair

The final native promotions changed the canonical aggregate's function-section
and provider rosters without changing the recovered target bytes. The private
reproduction path now keeps canonical function models in a non-image linker
section, isolates that aggregate precisely during the Stage-3P exact link, and
renames both strong and weak globals in selected historical objects. The
FILEIO and formatter evidence paths now select their canonical historical
translation units, and the data-backing gate explicitly accounts for the 15
reviewed retired target-data contracts that no longer have live requesters.

All cumulative manifests were refreshed from the supplied reference. The
unpacked result again passes **51/51 exact windows with zero differing bytes**;
SJCRUNCH2 reproduces **13/13 blocks** and the 714,268-byte container; the public
SjCRUNCH 2.1 wrapper produces a **726,968/726,968-byte exact ELF** with packed
SHA-256 `4e7e2e22f7b4da9b861b884471f6343086765810581a4c00e96d0dce6754f487`.
The private ELF and generated build products remain ignored and untracked.
Final validation passed **607/607 tool tests**, **86/86 maintained source
recovery proofs**, **189/189 canonical EE units**, and the official
`make reproduce-check` public/private pipeline.

## Offline historical zlib decoder and utility proofs

The official zlib 1.1.3 revision `14763ac7c6c03bca62c39e35c03cf5bfc7728802`
now supplies retained decoder sources and their headers, with source hashes
matching the earlier window-11 inputs. Run:

```sh
make bootstrap-ee-stage1
python3 tools/run-zlib-decoder-source-recovery.py
python3 tools/run-zlib-zutil-adler-source-recovery.py
```

The decoder gate proves the complete 3,140-byte text corridor
`0x0019533c..0x00195f80` (four functions) and 152 bytes of linked rodata.
The public listing covers all of `infcodes` and all but four words of
`inffast`; the independently frozen target-span hashes of `inflate_fast`
close the latter gap. The utility gate uses the historical PS2LIB 32-bit
`calloc` argument contract, the correct `__umoddi3` link provider and a
hash-verified eight-byte zero instruction gap and 24-byte prefix. It now
verifies `zlibVersion`, `zError`, `zcalloc`, `zcfree` and `adler32` after
relocation, including the four-byte alignment word: 512/512 bytes. Both gates run without the private ELF.
These are standalone source-level proofs; they do not refresh the full-image
link roster or change its frozen counts.

## Complete historical Snes9x zlib source archive

`third_party/historical_refs/snes9x-1.41-1-zlib/` preserves all 25 library
source and header files from the hash-verified Snes9x 1.41-1 archive. Its
ten existing frozen source hashes match `window11_rodata.json`. The separate
upstream zlib 1.1.3 reference is retained, because the Snes9x archive has
CVS tags and a historical header variant.

Run `python3 tools/run-zlib-huffman-source-recovery.py` after the C-only
EE GCC 3.2.2 bootstrap. The 32-bit PS2LIB memory-operation argument profile
rebuilds and directly verifies 11 functions in `infblock.c`, `inftrees.c`
and `infutil.c`: 5,908 linked code bytes, 1,048 rodata bytes and 4,420 bytes
of fixed Huffman tables and the inflate mask. The listing's 16-byte gap is
validated against the existing frozen zero-span digest.

The same gate rebuilds `deflate.c`, `inflate.c`, `crc32.c` and `trees.c`: 44
frozen object slices (18,524 raw bytes, with relocation counts and symbol
boundaries checked) plus 592 additional linked listing bytes. Their linked
rodata (5,040 bytes) matches the prior data hashes. This repeats the source
side of the earlier exact-image proof but is not a fresh private-reference
comparison of every linked instruction. `gzio.c` and source variants that
are not independently proved by these gates remain separately identified.
The canonical tree and frozen full-image counts are intentionally unchanged.

## Consolidated private-reference zlib verification

With the verified original ELF supplied locally, run:

```sh
make zlib-reference-check
```

This reruns all four historical source gates, then compares 19 complete
linked extents directly against the hash-pinned unpacked reference (not
against a copy of the recovered output). The December 2026 run passed
with zero differing bytes:

| Section | Matched bytes |
|---|---:|
| Text (including section alignment) | 29,120 |
| Read-only data | 6,400 |
| Initialized data | 4,472 |
| Total | 39,992 |

The text covers `0x00190700..0x00193290` and
`0x00194628..0x00198c58`. The intervening 5,016-byte gzio corridor
is not covered by this consolidated test. The generated report is written
only to `build/matching/zlib-reference-check.json`. No original executable
or generated binary is added to version control.

A fresh full `make reproduce-check` attempt reached the canonical source
tree gate but failed compiling the pre-existing
`src/ps2/libkernel_syscalls_recovered.c`: missing `sys/syscall.h` and
unsupported `"$v0"` register bindings with the historical compiler.
The adjacent syscall recovery units use the same constructs and need
review. This failure is not suppressed; no whole-image verification is
claimed for this revision, and no prior matching manifests were refreshed
without a successful full reproduction.

## Libkernel source-tree repair and complete zlib text proof

The historical syscall instruction uses register `$3` (v1) for the
syscall number, while `$2` is the return value. Replaced the three invalid
C inline-register wrapper groups with the historical `kernel.S` assembly
macro shape, preserving their object names and existing candidate assembly.
The 19 wrappers compile to **304/304 exact text bytes**. They are explicitly
assembly, not claimed original C.

The historical PS2LIB `glue.c` DIntr/EIntr bodies compile with the original
`-Os` profile and a four-byte inter-member alignment gap. The heap helper
uses the historical `alloc.c` 32-bit size argument and four-field layout.
The rebuilt source object supplies 96 bytes of DIntr/EIntr, 16 bytes of
EndOfHeap and 64 bytes of _heap_mem_fit, all exact. The combined private
verification command is:

```sh
make libkernel-reference-check
```

All 480 bytes matched the private reference, with no differences. The
source-tree ownership and fingerprint maps were refreshed from the actual
compiler outputs (198 translation units; 192 canonical, 6 direct).
The final-link producer specifications now use the actual intr/EndOfHeap
object offsets and no longer select duplicate heap and FILEIO code over
the already selected historical malloc and fio_main objects. These final
link roster changes still require a complete image rerun.

The next full reproduction attempt passed the source tree, alias, provider,
named-contract and data-backing gates, but stopped at the Stage-3G frozen
startup comparison: 1,403,007 equal bytes instead of the older 1,403,344.
The exact startup instructions and entry passed the preceding local checks.
No full-image or startup hash baseline is silently altered in this revision.

### Historical PGEN gzip source

Preserved the pinned PGEN revision `403f1710e5eacb7d04e5031e1cb0a40435ff9d33`
gzip source and its supporting headers in
`third_party/historical_refs/pgen-403f1710-gzio/`. The historical upstream
files are unchanged; the source proof makes one documented call adaptation
in an ignored build copy: `gzputc(file, x & 0xff)` to
`fioPutc(x & 0xff, file)`. The original target's instruction listing proves
the argument order and call destination, even if that order appears unusual.

```sh
make bootstrap-ee-stage1
python3 tools/run-zlib-gzio-source-recovery.py
make zlib-reference-check
```

The offline gzip proof matches 5,016 linked text bytes, 56 read-only data
bytes and 8 initialized magic-table bytes. The independent, private
reference comparison now covers **every text byte** from `0x00190700` through
`0x00198c57`, without any gaps:

| Section | Exact bytes |
|---|---:|
| Text (whole zlib corridor, including alignment) | 34,136 |
| Read-only data | 6,456 |
| Selected initialized data | 4,480 |
| Total | 45,072 |

All 22 extents have zero byte differences. This proves the complete zlib
code corridor from historical sources and the one documented adaptation;
it does not claim every zlib data byte or the complete packed executable.

## PGEN ZIP source preservation and final-link repair

- Archived all eight files (including the untouched historical Makefile) from
  PGEN commit `403f1710e5eacb7d04e5031e1cb0a40435ff9d33`, directory `unzip/`.
  This Makefile is an upstream historical reference, not an identified original
  SNES Station build script.
- Independently compiled and linked the unchanged `unzip.c` and `unshrink.c`
  using EE GCC 3.2.2 and minimal ABI headers. The private unpacked reference
  matched 5,872 text + 96 read-only data + 8 initialized data bytes for unzip,
  and 1,464 text bytes for unshrink (7,440 total). The standalone public
  gate verifies frozen hashes and the public instruction listings.
  Other archived ZIP files remain candidates, not newly certified matches.
- Rebuilt startup through Stage-3P from existing source/evidence. Intermediate
  diagnostics changed by 337 bytes (the expected startup-scoped invariants
  did not change). Repaired misplaced C4DrawLine, object alignment, CDVD BSS,
  section-relative data relocation contracts, duplicate C4 assembly and
  redundant zero fill, and splitting of unselected assembly labels.
- The actual Stage-3P output matched all 51 chunks, 3,304,936 initialized bytes,
  with zero differences and unchanged target SHA-256
  `739e058834564ba81c2d8fc61fd9977502e9714c7eaafdd3a4ce3ec546fad71b`.
  No new claim of original source completeness follows from byte identity:
  historical source, recovered source and public assembly evidence remain
  distinguishable. The compressed outer ELF proof was not rerun in this
  environment because the LZO high-compression library is unavailable.

## Archived PS2SDK runtime and per-address provenance audit

The historical PS2SDK checkout at `01d625018c3fde3044292446c910b8ea508adfdc`
preserves the unmodified memory-card and controller source files and their
headers. Four dependency ABI headers are preserved from PS2DEV
`bac0006c6302edcf1bdae253799484497b4e5032`. No SDK download is necessary for
the focused proof after the historical compiler is available.

- `libmc.c`: original upstream bytes match the previously pinned SHA-256;
  freshly compiled and linked 5,044 text bytes at 0x001A0740..0x001A1AF4
  match the complete public target listing.
- `libpad.c`: the unmodified archive has the ROM_PADMAN selection. The
  proof builds the single-line NEW_PADMAN variant, checks the already pinned
  variant SHA-256, and verifies all 3,288 linked bytes at
  0x001A8420..0x001A90F8 against the public listing and zero-range ledger.
- 48 audited entry addresses are inside these exact corridors. The sources
  and historical build inputs remain separated from the canonical ownership
  map. No new private-image comparison or original SNES Station source-file
  identity is claimed.

The new `tools/run-ps2sdk-archived-rpc-source-recovery.py` proves 8,332 text
bytes independently and uses only archived headers, pinned source hashes,
the historical toolchain and the existing public evidence.

Also archived the PGEN build scripts, RPC sources and gsLib 0.51 public
headers, and the original PS2DEV compiler recipe scripts. The pinned PGEN
revision contains gsLib headers and a prebuilt archive but no gsLib
implementation files, so the headers are preserved and the archive
fingerprint recorded without claiming source recovery.

The generated [source provenance inventory](status/SOURCE_PROVENANCE.generated.md)
classifies every audited entry by its strongest recorded source evidence,
lists the current model and candidate witnesses, and provides a source-level
review queue. The separate historical script inventory records exact
upstream files, not confirmed SNES Station build scripts.

## gsLib 0.51 archive and legacy ZIP source audit

Archived the seven unchanged legacy ZIP source/header files from the
Snes9x 1.41-1 source release, pinned by the original tarball and per-file
SHA-256 hashes. Independently compiled both the PGEN and Snes9x
`explode.c` and `unreduce.c` variants with EE GCC 3.2.2.

- Seven distinct audited functions match their public target listings after
  masking only recognized relocation bits: `explode`, `ReadByte`,
  `huft_free`, `flush`, `flush_stack`, `FillBitBuffer`, and `LoadFollowers`.
  This is source-object evidence, not a full linked-unit proof.
- Five decoder functions still differ at the instruction/extent level.
  The public listings omit some words in `get_tree` and `huft_build`,
  so this audit refuses to invent bytes for those comparisons.
- The pinned PGEN gsLib 0.51 `libgs.a` has 67 matching audited function
  extents (11,576 bytes including proven zero padding). Eight additional
  functions have incomplete public listing coverage. PGEN did not include
  the implementation source, but the original release was subsequently
  recovered (see below).
- Contemporary PS2DEV forum posts document that the 0.51 release included
  source and examples (https://forums.ps2dev.org/viewtopic.php?t=645),
  and a later SVN checkout is described at
  https://www.cygwin.lukasz.dk/mirror/forums.ps2dev.org/viewtopice031.html?t=11419.
  These contemporary posts led to the original release download.

The [audit ledger](../analysis/functions/gslib_legacy_zip_audit.tsv)
records all comparisons, including negative results; it is consumed by
the source provenance inventory. To reproduce:

```sh
make bootstrap-ee-stage1 bootstrap-ee-cxx-stage1
python3 tools/run-gslib-legacy-zip-audit.py --gslib-archive /path/to/pinned/libgs.a --check
```

No target instructions are copied into the compiled candidates, and the
canonical linker inputs and previously verified ELF hashes are unchanged.

### Original gsLib distribution recovered

The PS2DEV release page was located in Wayback Machine, and the original
`gslib_0.51.zip` (2005-07-02 capture, SHA-256
`9617072403d7d9a3394a970f8cb401081338313761983484306eb577276a7683`)
was downloaded and CRC-verified. Its `libgs.a` is **byte-identical** to
the pinned PGEN archive; the five headers are also byte-identical.
Fifty original source, example, script and license files are archived in
`third_party/historical_refs/gslib-0.51-20050702/`, with original CRLFs
and the original research/non-commercial license retained.

Using the historical EE GCC/G++ 3.2.2, all four unchanged implementation
files (`gsDriver.cpp`, `gsPipe.cpp`, `gsFont.cpp`, `hw.c`) reproduce the
bundled code and constant/data bytes and semantic relocation records.
The separately emitted inline `gsDriver::getTexSizeFromInt` is mapped at
0x1b0790. Linking at the target addresses reproduced all 12,736 published
instruction bytes of the 12,824-byte gsLib corridor and all 532 bytes of
read-only data against the frozen target hashes. The other 88 instruction
bytes have no public listing coverage; their full target equivalence is
not claimed by this run. The reconstructed 12,824-byte corridor hash is
recorded as a rebuild fingerprint, not a newly verified private ELF hash.
67 complete, independently linked function extents now qualify as
unchanged-upstream-linked. Eight remaining extents retain incomplete
target-listing status. Original SNES Station file identity is still
not asserted, and canonical ownership remains unchanged.

The 11 original gsLib Makefile/script inputs have been added to the
historical scripts ledger. IDE project sources are also archived.

## Historical compiler CI compatibility

The GitHub Actions run 47859418444 failed during the host build of
Binutils 2.14, before the PS2SDK source proof ran. The log identified
`intl/dcgettext.c:102` (an old-style `char *getcwd ();` declaration)
and line 283 (the two-argument call). Modern C23 interprets an empty
parameter list as zero parameters, unlike the historical C dialect.

The shared stage-one bootstrap selects `-std=gnu89` explicitly for
host C compilation, separately from C++ flags. No PS2 target compiler
options, original source files, historical patches, or verification
thresholds are changed. The bootstrap also verifies and uses the
already-preserved PS2DEV patch files locally and retries failed or
corrupted downloads through GNU mirrors with the original SHA-256 pins.
The existing workflow cache keys include the bootstrap script hash,
so this change invalidates the old toolchain caches without disabling
any source proof.

## Original PS2LIB runtime inputs and Snes9x portable core

Preserved 60 original Git blobs from three pinned PS2SDK revisions
(694100b7, a80df908, 94d97570), including the complete historical runtime
input closure, additional strncmp assembly, original build scripts and
licenses. The source bytes are stored separately under historical_refs.
The materializer now reads the same SHA-256-pinned inputs locally rather
than requiring a network fetch. Compiler-supplied headers remain
independently pinned.

The new archived runtime gate independently rebuilds 57 objects/selectors:
47 reproduce complete target bytes (36 via linking, 11 without target
relocations), seven reproduce the existing frozen object evidence, and
three remain explicitly rejected. It links original SIF RPC, SIF CMD,
allocator and file I/O members at the known target addresses and compares
the public instruction listings. The old fio_gets candidate differs
(172 vs 168 bytes); the other eight file I/O selectors match. The older
puts and terminate members also remain rejected. No canonical ownership
or private reference image is changed.

Also retained the 106 original top-level portable core source, header,
text and build files from the already pinned Snes9x 1.41-1 release tarball.
These are the original upstream bytes, including Latin-1, not a claim
that every SNES Station file matches. The original license and copyright
notices are preserved. Platform subdirectories and assets are excluded.
The archive supports later comparisons of the native core and its scripts.

Reproduce the runtime results with:

```sh
make bootstrap-ee-stage1
python3 tools/run-archived-runtime-proof.py --check
```

## Large offline Snes9x and zlib upstream provenance pass

The portable Snes9x 1.41-1 archive is now used directly as the implementation
input for an independent cross-compiler pass. Its 38 candidate translation
units are tried under four compiler/stream profiles and two header profiles.
The original implementation unit is never patched; the PS2 header profile
applies the existing three reviewed layout/header adaptations to a temporary
copy. Both profiles use separately generated C library compatibility headers
and the newly preserved Newlib 1.10.0 include tree (60 original headers
and three license files, pinned to PS2DEV bac0006c).

Of 304 candidate compilations, 288 succeeded. The unsuccessful probes are
the Amiga-specific sound driver and dsp2emu.c in the C++ profile; these are
not promoted. Equivocal symbol/file identities are also excluded. The audit
records 258 uniquely identified address entries: 230 reproduce the raw
historical code and available normalized hashes used in earlier linked
proofs, and 28 reproduce the exact frozen object slice, size, symbol and
relocation roster. No newly linked private target is claimed.

The zlib inventory reruns all four public source gates and identifies 70
complete function extents from their original source files: 22 are verified
within complete linked target extents, while 48 are backed by frozen object
slices plus available linked listing evidence. One prior inventory address
without an exact symbol identity is left untouched. The gzio variant
remains separately classified.

The 1,041-address source inventory now contains 211 direct unchanged
upstream linked entries, 230 archived upstream prior-link-proof entries,
76 archived upstream frozen-object entries, and 71 historical variants.
That is 517 entries backed by unmodified upstream implementation files,
or 588 when including the explicitly modified historical variants. These
classes have different evidence strength; neither total demonstrates
that the original SNES Station project files were identical. No existing
canonical source owners, frozen target bytes, or binary match totals
were changed.

Reproduce with `python3 tools/run-archived-snes9x-proof.py --check`,
`python3 tools/run-archived-zlib-proof.py --check`, and
`python3 tools/source_provenance.py --check` after bootstrapping both
historical EE compiler targets.

## GCC 3.2.2, Snes9x and RPC frontier preservation pass

Archived 136 original runtime implementation, header, build and license
files from the SHA-256-verified official GCC 3.2.2 tarball. The C++
runtime is rebuilt directly from those unedited implementation files
with the documented generated generic header configuration. The libgcc
objects are extracted from the pinned historical bootstrap archive;
their implementation files are verified against the unmodified official
archive. This is not a new independent build of the entire toolchain.

- GCC runtime: 157 address entries, 35 raw target matches, 103
  relocation-normalized target matches, and 19 exact frozen objects.
  Duplicate short functions only resolve through prior identity or
  independently anchored section placement. Two remaining runtime
  entries are not promoted.
- Snes9x: 51 additional entries, of which 34 have unchanged implementation
  units and 17 require the explicit historical V52 source adaptations.
  The original archived tree is never patched; variant compilation occurs
  in temporary build directories.
- PGEN audio/CDVD RPC: 17 additional entries from original implementation
  and protocol headers with separate compatibility declarations; seven
  frozen-object and ten relocation-normalized proofs.
- Archived PS2LIB xprintf: 11 entries in five complete linked extents.
  The divergent target puts override is excluded.
- gsLib: five previously incomplete extents now reproduce all available
  target bytes using the hash-pinned residual ledger to fill listing gaps.
- Previously rebuilt original PS2LIB frozen objects now receive the
  archived-object evidence class, not the raw-linked class.

The generated inventory records 745/1041 (71.57%) address entries with
unchanged upstream implementation evidence, plus 88 explicitly
distinguished historical variants (833/1041 combined, 80.02%). 208
entries remain in analysis/source_tree/remaining_source_review.tsv:
35 adapted-source proofs, 58 historic matches awaiting source validation,
27 unclassified object matches, 73 reviewed reconstructions, and 15
review-needed entries. This is not a claim that all original SNES Station
source files or the original build system have been recovered. Existing
canonical source owners and binary matching targets remain untouched.
The complete source identity of application-specific code cannot be
established from a matching binary alone.

Reproduce after both historical compiler targets are available:

    python3 tools/run-archived-gcc-runtime-proof.py --check
    python3 tools/run-archived-rpc-frontier-proof.py --check
    python3 tools/run-archived-xprintf-proof.py --check
    python3 tools/run-archived-gslib-frontier-proof.py --check
    python3 tools/run-archived-snes9x-frontier-proof.py --check
    python3 tools/source_provenance.py --check


### Archived PS2 startup and DMAC frontier

- Archived the exact 2004 PS2SDK `crt0.s` and `sbrk.c` Git blobs, already
  named by the frozen startup and runtime proofs.
- Rebuilt the 276-byte startup corridor using documented link addresses and
  reproduced its complete frozen target SHA-256; this covers two audited
  entries (_start and the combined _exit/_root partition).
- Rebuilt the two DMAC syscall selectors from untouched `kernel.S`, and
  independently linked both interrupt-safe wrappers from the preserved
  `glue.c` lineage against their complete public instruction listings.
  The untouched sbrk implementation reproduces its prior 192-byte object
  witness with 13 relocations. Seven entries gain source provenance.
- Preserved Newlib 1.10.0 mathfp sources, supporting headers and the two
  original makefiles from the pinned PS2DEV snapshot. These are reference
  candidates, not proven target implementations: the initial standalone
  -O2 builds yield extents different from the target's seven math functions.
  No math candidate is counted as recovered.
- Source evidence now covers 752 unchanged upstream entries plus 88 historical
  variants, 840 of 1041 audited entries. The remaining queue is 201.

- Archived the pinned Newlib `qsort.c` and PS2SDK multitap client/header,
  and reproduced the prior qsort object fingerprint plus the two complete
  multitap target listing extents with known relocation masks. Three
  further source entries are supported; 755 upstream entries plus 88
  historical variants = 843/1041, leaving 198.

### Additional kernel and ZIP frontier

- Archived the pinned PS2DEV kernel.S and syscallnr.h Git blobs.
  Recompiled SifCheckStatRpc and independently linked SyncDCache against
  their complete target listings. The original _SyncDCache assembler
  selector reproduces its frozen 164-byte object witness.
- Recompiled nine ZIP functions from the untouched PGEN and Snes9x 1.41-1
  archived implementations, including get_tree, explode, ReadByte,
  huft_build, huft_free, flush, flush_stack, FillBitBuffer and LoadFollowers.
  All complete extents reproduce the target with only known relocation
  bits masked. The four explode_lit/nolit routines and unReduce still
  differ and are not promoted.
- Totals: 767 upstream entries plus 88 historical variants, 855/1041;
  186 await further provenance review.

### Offline historical variant and symbol window recovery

- The C4 math gate now rebuilds the pinned Snes9x 1.41-1 adaptation without
  fetching external archives and verifies the complete 2,652-byte text
  span, 268 relocations and all six provider-linked bodies. Five formal
  entries are counted; C4Op15 remains an auxiliary companion.
- Four gsLib routines reproduce three complete frozen object windows and
  one full raw target hash, using the original archived source/header.
- Eight explicitly identified Snes9x windows cover cheat initialization,
  ROM loading/initialization/fixes, cartridge identification, two instances
  of the unchanged inline cycle helper and audio block decoding.
- Thirteen additional object windows reproduce the V48, V72, V73, V74,
  V76 and V77 adaptations from archived Snes9x sources. These are tracked
  as variants, not pristine upstream or full linked-target proofs.
- Totals: 777 unchanged upstream evidence entries and 108 historical
  variants, 885/1041 (85.01%); 156 await further provenance review.
  The 1041/1041 binary matching record is unchanged.

### Review of the 156-entry historical-source frontier

- Regenerated complete historical CPUOPS, SuperFX, GFX, DMA and OBC1
  instruction windows; verified formal manifest partitions without claiming
  that those partitions are separately defined original functions.
- Rebuilt inline PPU/CPU/SA1 helpers, SPC700 slice, LoadZip, the original
  PS2DEV libgs source/header and multitap object, two loadfile selectors,
  the archived GCC unwind member and both partitions of inflate_fast.
- Reproduced the packed getset, PGEN Amiga RPC, cheat I/O and C4 wave
  adaptations directly from pinned upstream files. The S-DD1 load routine
  also matches after the documented FIO adaptation; save remains unproved.
- The offline proof now supports 38 additional entries: 806 unchanged
  upstream evidence entries and 117 variants, 923/1041 (88.66%).
- Audited all 156 entries in the preceding frontier and recorded each
  local model's hashes, frozen binary window references, provenance status
  and next evidence requirement. 118 entries remain without sufficiently
  established historical implementation provenance; the audit does not
  promote local reconstructions to originals. Original SNES Station build
  script identity remains unproved.

### ZIP default-long ABI closure

- The pinned Snes9x 1.42 mirror at neozeed/snes9x-1.42 commit
  b7a06f5e2a01e2e3143cb073ebc900cc9517dff5 has byte-identical
  explode.c, unreduce.c, unz.h, unzip.h and unzipP.h to the existing
  Snes9x 1.41-1 archive. No duplicate files are required.
- Removing -mlong64 from the historical compile profile reproduces every
  instruction of all four explode_lit/nolit routines and unReduce with
  only known relocation bits masked. The five methods are now proved.
- Updated frontier: 43/156 historical proofs, 113 unresolved; 811 unchanged
  upstream implementations plus 117 variants = 928/1041 (89.14%).

### Original Snes9x and GCC continuation

- Rebuilt the unchanged Snes9x 1.41-1 `S9xStartScreenRefresh` implementation
  (628 bytes) with the normal-double profile. Its instructions and relocation
  masks reproduce the symbol inside the independently verified full GFX text
  section, and a private-reference comparison also matches.
- Rebuilt the original `FreezeBlock` from SNAPSHOT.CPP using normal-double
  ZLIB headers. All 120 bytes match the public target instruction listing
  after normalization of known relocation fields.
- Verified the pinned GCC 3.2.2 `__udivmoddi4` member (1700 bytes) against
  the public hash-pinned residual and checked the additional four zero
  alignment bytes independently.
- The private SHA-verified target was used only for discovery and comparison;
  the public proof gate requires no private inputs. CMemory::Safe remains
  unresolved: its closest tested unmodified build differs in four
  non-relocation-controlled bytes. Zero-return/no-op coincidences were not
  promoted without independent identity evidence.
- Updated source provenance: 814 unchanged upstream entries plus 117
  historical variants = 931/1041 (89.43%); 110 entries remain unresolved.

### Default-long ABI and frontend wrapper continuation

- Removing `-mlong64` recovers the unchanged PGEN `CDVD_FindFile`
  (352 bytes), unchanged Snes9x `ComputeClipWindows` (4572 bytes), and
  unchanged Snes9x `CMemory::Safe` (288 bytes), with complete normalized
  instruction evidence. The previously rejected CMemory::Safe profile
  is superseded by this newly verified compiler configuration.
- The same S-DD1 FIO adaptation used for loading now reproduces
  `S9xSDD1SaveLoggedData` (176 bytes) with the 32-bit-long `-Os` profile.
- Archived the exact Newlib 1.10.0 rand.c blob from the already pinned
  PS2DEV revision. Substituting a single global state for the upstream
  reentrant state reproduces the frozen 104-byte random generator.
- Extracted the original Snes9x frontend snapshot-close wrapper from the
  archived Win32.cpp; its ZLIB implementation reproduces the 28-byte
  frozen object, with the call provider independently identified as
  gzclose. The earlier clear-IRQ label is not the function's semantics.
  The actual PS2 source file is still unknown, so this is a variant proof.
- Updated source provenance: 817 unchanged upstream entries and 120
  historical variants = 937/1041 (90.01%), with 104 unresolved.
  Reaching 95% requires 989 verified entries, 52 more. The existing
  1041/1041 binary matching proof remains unchanged.
- The offline gate uses only archived sources and committed target evidence.
  No private executable or derived private-only artifact is required.

### Verified historical implementations in src

- Restored the historical CMemory::Safe body in
  `src/snes9x/native_memory_safe.cpp`, keeping the two program-data storage
  aliases outside the method. The complete 288-byte object and its relocation
  mask are unchanged.
- Restored the archived S-DD1 save body in `src/snes9x/sdd1_log_save.cpp`
  with its PS2 FIO calls and canonical .dat string provider. Both persistence
  functions still reproduce all 324 linked bytes.
- The matching Newlib rand producer now includes the historical arithmetic
  body in `src/ps2/newlib_rand_body.h`. The portable state-pointer model is
  explicitly separate. The 104-byte target object is unchanged.
- Renamed the snapshot-close call in `src/ps2/native_frontend_leaves.c`
  to its verified semantics, preserving the old linker symbols and all
  28 object bytes.
- Preserved the actual C++ PS2 memory initialization and per-ROM teardown in
  `src/snes9x/historical_reference/memory_init_ps2.cpp`. Guarding the eleven
  historical allocations and retaining only the final two calls of Deinit
  gives 700 and 48 complete target bytes, respectively. Both functions are
  compiled and provider-linked from this checked-in source by the offline
  historical frontier gate. Their previous portable models and frozen
  final-image providers remain separate; no original PS2 file identity
  is asserted.
- Updated provenance: 817 unchanged upstream entries and 122 historical
  variants, 939/1041 (90.20%); 102 unresolved. Binary matching remains
  1041/1041. The early canonical source-tree object fingerprints are unchanged.

### DSP1 float implementation and PS2 SDK runtime variants

- Preserved the complete pinned Snes9x DSP1EMU.C adaptation in
  `src/snes9x/historical_reference/dsp1emu_ps2.c`. Float types and float
  math entry points replace the archived double types and double math calls;
  normal double literals are retained. The offline frontier gate recompiles
  and verifies Atan, InitDSP, DSPOp02, GetRXYPos and DSPOp06 against previous
  linked witnesses or hash-pinned complete target instruction spans.
  Known relocation fields are masked for these five source proofs; the
  existing final-image providers remain unchanged.
- Rebuilt historical PS2 SDK fioGets and puts with the independently verified
  PS2 port deltas. The two archived variants agree with the existing src
  producers and link to all 264 target bytes, including call relocation
  fields. The puts override remains distinct from standard libc puts.
- Provenance now covers 817 unchanged upstream entries and 129 documented
  variants (946/1041, 90.87%); 95 entries remain unresolved. Binary matching
  remains 1041/1041. No private input is needed to rerun these gates.

### Newlib mathfp and Snes9x IPS loader

- Preserved four original mathfp routines (cosf, sinf, tanf, atanf)
  in three C reference units under `src/ps2/historical_reference`.
  The historical compiler reproduces all non-relocation bits of the
  complete 2,232-byte target extents; resolved call destinations are
  checked independently against the pinned public listing.
- Preserved the original Snes9x IPS parser with the PS2 buffered fio
  adaptation under `src/snes9x/historical_reference/memory_ips_ps2.cpp`.
  The historical compiler and provider linker reproduce all 1,188
  target bytes, including all 81 relocations.
- Historical provenance now covers 817 unchanged upstream entries and
  134 variants (951/1041, 91.35%); 90 remain unresolved.
  Canonical final-image matching remains 1041/1041.

### SPC7110 cache and local reconstruction proofs

- Restored the archived SPC7110 game-specific initialization block and
  adapted the three cache methods for PS2 device paths, file descriptors,
  seek-based size discovery, and direct printf error output. The checked-in
  C++ recovery `src/snes9x/historical_reference/spc7110_pack_cache_ps2.cpp`
  rebuilds eleven named routines in three complete manifest partitions.
  All 5,740 target bytes and 435 relocation fields are identical after
  provider linking. The independent frozen assembly remains available.
- Verified seven local reconstructions separately: the frontend wait loop,
  memory-card save-state path, IOP module loader, hardware sqrtf/fabsf,
  numtestf assembly, and disabled SPC7110 logging. The loader now reproduces
  all 156 bytes from its actual C implementation and five named calls.
  All previously unclassified review-needed entries are now classified
  without treating these local reconstructions as historical originals.
- Historical provenance now covers 817 unchanged upstream and 137 adapted
  entries (954/1041, 91.64%); 87 remain without attributable historical
  implementations, including seven independently verified local sources.
  Binary matching remains 1041/1041.

- A further audit rebuilt 19 already-preserved frontend C/C++ entries
  independently and checked their complete frozen object bytes and relocation
  counts. The reconstructed-source ledger now covers 26 entries, including
  controller callbacks, frontend leaves, and C4 frontend data accessors.
  This does not change the historical-provenance percentage.

### Direct-ABI frontend source preservation and CI consistency

- Migrated the target-derived V47/V48 frontend implementations into
  `src/ps2/reconstructed_reference/` without changing canonical ownership.
  Independently compiled them and earlier C sources against 24 complete frozen
  matching windows, including browser, pad, audio, display, path and memory-card
  routines. One shared implementation accounts for two target addresses.
- Rebuilt the 36-byte shutdown path with all five relocation fields linked to
  named providers, and the 8-byte fatal loop directly against frozen target
  bytes. The reconstructed-source ledger now covers 52 audited entries.
- The historical-source count is unchanged: 954/1041. Together with verified
  local source there are 1006/1041 entries with independent source evidence;
  35 further entries need additional source evidence. This is not a claim of
  original author-file identity or a change to the 100% binary matching gate.
- Added the historical 156-entry review table to both `make docs` and
  `make check-generated` so stale audit output is caught by local checks
  before publication, as well as by the historical CI job.

### Provider-linked file, controller and frame synchronization reconstruction

- Preserved seven target-derived C routine bodies in
  `src/ps2/reconstructed_reference/frontend_file_sync.c`: file loading, two
  object destructor variants, virtual formatting, pad initialization, joypad
  mapping and frame/audio synchronization. The same destructor body occurs
  twice in the original target.
- Added a dedicated provider linker map and independent proof of five complete
  tracked partitions (1,804 target code bytes). All linked hashes match the
  frozen windows; the compiler-generated five-entry joypad jump table is also
  verified against the target data. This does not rely on copying instruction
  words into the C implementations.
- A path-splitting candidate is close but not byte-identical and is not counted.
  The verified local-source inventory now contains 57 entries; together with
  954 historical entries this provides independent source evidence for
  1,011/1,041 (97.12%). Thirty entries still require evidence. Canonical
  binary matching remains 1,041/1,041.

- Reconstructed three more complete frontend routines: C++ texture/font
  uploads (348 bytes, 39 relocations), C++ message sliding and exception
  cleanup (328 bytes, 24 relocations), and the S-DD1 pack loader (524
  bytes, 43 relocations). All bytes match after provider linking. The
  S-DD1 loader has a related historical Snes9x 1.41-1 implementation in
  `Win32.cpp`, but its PS2 file identity is not claimed.
- The local source ledger now covers 60 entries; 1,014/1,041 (97.41%)
  have historical or independently verified local source evidence, and
  27 still need further recovery. Binary matching remains 100%.

- Recovered and independently linked the INI reader (996 bytes), INI writer
  with adjacent clock helper (868 bytes), and memory-card icon creator
  (544 bytes). These include the actual C++ destructor cleanup and
  compiler-generated floating-point initialization code. The inventory
  now includes 63 local source entries and 954 historical entries:
  1,017/1,041 (97.69%), leaving 24 entries requiring source evidence.

### Frame presentation, panel and screen calibration

- Reconstructed the fixed frontend panel (808 bytes; 40 relocations),
  screen calibration UI (1,004 bytes; 58 relocations), and the emulation
  frame presentation plus adjacent VBlank interrupt routine (752 bytes;
  64 relocations). All 2,564 instruction bytes match the frozen target
  after provider linking with the historical compiler. The interrupt
  handler uses the EE `ei` instruction, not raw copied instruction words.
- The source ledger now covers 66 local entries plus 954 historical
  entries: 1,020/1,041 (97.98%). Twenty-one entries remain unverified
  at the source level. The canonical binary matching remains 100%.

### Device path splitting

- Recovered the full 464-byte device path splitter at `0x00105ae8`.
  All 15 relocations are resolved at their target providers; the linked
  SHA-256 equals the frozen complete code window. The C reconstruction
  uses four explicit EE byte-copy instructions to preserve the historical
  register allocation, not raw target words or an object-byte patch.
- Independent source evidence now covers 1,021/1,041 audited entries
  (98.08%): 954 historical entries and 67 local reconstructions.
  Twenty entries still need source evidence. Binary matching remains 100%.

### Graphics initialization, game calibration, INI methods and card validation

- Independently compiled and linked four additional source partitions:
  framebuffer/depth-buffer allocation and VBlank callback registration
  (632 bytes, 64 relocations); game display calibration (1,436 bytes,
  90 relocations); all three adjacent INI methods (1,408 bytes, 93
  relocations); and memory-card capacity/directory validation
  (816 bytes, 55 relocations). All 4,292 instruction bytes match
  their complete frozen windows without instruction-word injection.
- Independent source evidence covers 1,025/1,041 audited entries
  (98.46%): 954 historical entries and 71 verified local reconstructions.
  Sixteen remain unverified at the source level; canonical matching is 100%.

### C4 scale/rotate and line transformation

- Recovered the historical C4 algorithms with the PS2 unaligned read
  constraint and portable signed-right-shift fallback. The scale/rotate
  routine (1,208 bytes, 29 relocations) and line transformation routine
  (772 bytes, 46 relocations) both link to the complete frozen instruction
  windows. No copied instruction words or object-byte patches are used.
- Independent source evidence covers 1,027/1,041 audited entries
  (98.66%): 954 historical entries and 73 verified local reconstructions.
  Fourteen remain unverified at the source level; canonical matching is 100%.

### C4 OAM and command dispatch, audio mixers, ZSNES snapshot import

- Recovered C4 sprite-to-OAM conversion (952 bytes, 9 relocations)
  and C4 command dispatch plus the adjacent hexadecimal validator
  (2,912 bytes, 128 relocations). The latter uses historical GCC
  built-in floating-point square root and a signed-word promotion.
- Rebuilt the PS2-specific stereo (2,484 bytes, 47 relocations) and mono
  (2,244 bytes, 35 relocations) audio mixers, preserving the static
  stereo modulation buffer and original software-double conversion.
- Rebuilt ZSNES snapshot loading (4,944 bytes, 204 relocations), using
  native fileIO and the original unaligned word/dword read constraints.
  All 13,536 instruction bytes match the frozen linked code windows.
- Independent source evidence now covers 1,032/1,041 audited entries
  (99.14%): 954 historical entries and 78 verified local reconstructions.
  Nine remained unverified at this stage; canonical matching is 100%.

### Cross-translation-unit SPC700 aggregate

- Rebuilt the complete 28,088-byte inventory partition at 0x177e6c:
  the 656-byte PS2 S9xPlaySample adaptation (17 relocations) and the
  27,432-byte archived SPC700 interpreter prefix (2,411 relocations).
  Both are independently linked at their original addresses; their
  concatenation matches the frozen target SHA-256. The partition ends
  within Apu9F, and is deliberately not counted as 207 separate functions.
- Source evidence now covers 1,033/1,041 audited entries (99.23%):
  954 historical and 79 verified local entries. Eight remain.

### Display initialization scheduling candidate (not promoted)

- Recovered a readable GS display setup implementation for 0x10038c.
  The historical compiler produces the full 548-byte extent with all 47
  relocations resolved. The 68 differing bytes occupy 20 instruction
  positions, confined to four argument setup blocks.
- Independently compared each block's instruction multiset and symbolic
  register/stack state, including unconditional branch delay slots.
  The source candidate is retained in a separate nonmatching directory;
  the exact linked binary and 1,033/1,041 source count are unchanged.

### Frontend opening animation

- Recovered the four-stage opening animation at 0x101ef0 in C++,
  including the background and logo fades, panel movement, TV mode
  selection and graphics allocation. Independent loop counters reproduce
  the historical register allocation.
- All 2,772 linked instruction bytes and 145 relocation fields match
  the frozen target. Source evidence covers 1,034/1,041 entries (99.33%):
  954 historical entries and 80 verified local reconstructions.
  Seven remain; canonical binary matching is unchanged.

### Frontend options menu

- Reconstructed the controller-driven options routine at 0x103314, with
  configuration toggling, menu rendering and conditional saving. Explicit
  controller-release branching preserves the historical control flow.
- All 2,080 linked instruction bytes and 149 relocations match; both
  compiler-generated switch tables also match all 88 target data bytes.
- Source evidence now covers 1,035/1,041 entries (99.42%):
  954 historical and 81 verified local reconstructions. Six remain.

### In-game frontend menu

- Reconstructed the in-game menu at 0x100e78, including framebuffer drawing,
  controller edge detection, memory-card save and load operations, calibration
  and return to emulation. All 2,460 linked instruction bytes, 192 relocations
  and 56 bytes of both compiler-generated switch tables match the target.
- Source evidence now covers 1,036/1,041 entries (99.52%):
  954 historical and 82 verified local reconstructions.

### Memory-card browser

- Reconstructed the memory-card file browser at 0x106ca0 in C++, including
  directory enumeration, scrolling, file labels and confirmation before
  deletion. The historical compiler reproduces all 1,720 linked bytes
  and 75 relocation fields without instruction-byte injection.
- Both compiler-generated double constants (16 bytes at 0x1b1468) also
  match the target. Source evidence covers 1,037/1,041 entries (99.62%):
  954 historical and 83 verified local reconstructions.

### Top-level GUI candidate (not promoted)

- Rebuilt 2,148 bytes of the top-level file browser and resolved all 180
  relocation fields. All but four linked bytes match; the single differing
  instruction copies the already-known constant 1 rather than loading it
  directly. Both compiler-generated double constants match the original data.
- A reproducible candidate gate verifies the frozen linked hashes and this
  exact residual. The canonical implementation and source-proof count are
  unchanged pending an exact independent source match.

### Main emulator loop candidate (not promoted)

- Independently rebuilt the complete 1,944-byte main routine with 220
  resolved relocation fields. Six linked bytes differ in three settings
  store instructions; the block writes identical values to distinct offsets.
- A separate candidate gate checks the full frozen hashes, store effects and
  residual size. Canonical ownership and the exact source count are unchanged.

### Exact hybrid top-level GUI

- Preserved the top-level browser with one explicit EE constant-load
  instruction in C++ (no binary patching or raw instruction words).
  All 2,148 linked bytes, 180 relocations and the 16 generated constant
  bytes match the target. The separate compiler-only candidate is retained.
- Evidence type is explicitly `linked-target-hybrid`, not a claim of
  recovered historical source or a compiler-only C++ match. Source evidence
  covers 1,038/1,041 audited entries (99.71%), including this hybrid.

### Exact hybrid main emulator loop

- Preserved the full 1,944-byte main routine with 220 resolved
  relocations. Seven independent byte stores are explicitly ordered
  in EE assembly with C++ memory output operands for the named settings
  fields. The complete separately linked function matches the frozen
  target without binary patching.
- Retained the compiler-only candidate and identified the exact local
  implementation as `linked-target-hybrid`. Evidence now covers
  1,039/1,041 entries (99.81%), including the two hybrid reconstructions.

### Sound conversion candidate narrows the final mixer residual

The archived Snes9x 1.41 sound-conversion body and reconstructed PS2
output paths now compile to the original 5,360-byte extent. Selecting
the archived Settings.SoundPlaybackRate field restores the original
register allocation and global references. An independent linker script
resolves 216 relocations at the original address. The linked candidate
differs in only four bytes: the two same-value halfword stores at each
of the two mono echo exits exchange offsets, including one delay-slot
store in each pair. A frozen-hash and residual-effects gate checks
these differences while leaving the canonical provider untouched.
The exact source count is unchanged; this candidate is not promoted.

### Complete audited preservation coverage with mnemonic assembly

The two final compiler-scheduling residuals have explicit EE assembly
source representations derived from the retained C++ candidates. The
display file explicitly preserves the four PAL/NTSC argument schedules.
The audio file preserves the two mono echo halfword-store schedules,
including the original branch delay slots. Both files independently
assemble and link at their original target addresses.

- Video initialization: 548/548 identical bytes, 47 resolved relocations.
- Audio conversion: 5,360/5,360 identical bytes, 216 resolved relocations.
- Combined audited preservation evidence: 1,041/1,041 entries. This
  comprises 954 historical implementation-evidence entries, 85 previously
  verified local reconstructions, and two mnemonic assembly reconstructions.
- The two nonmatching C++ candidates, exact canonical assembly providers,
  historical archive files and original executable identity are unchanged.
  This is not a claim that every original C/C++ file has been recovered.

The local reconstruction gate checks both complete function hashes and
records `linked-target-mnemonic-assembly`; the inventory keeps a separate
`mnemonic-assembly-reconstruction-verified` evidence class.
