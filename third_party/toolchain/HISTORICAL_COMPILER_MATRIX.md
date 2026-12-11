# Historical EE compiler matrix

| Candidate | Date | Repository role | Confidence |
|---|---|---|---|
| `archive/ee-gcc3.2-030210-beta2.tar.gz` | 2003-02-10 | older control/fingerprint | historical candidate |
| `archive/ee-gcc3.2-030926.tar.gz` | 2003-09-26 | strongest pre-target compiler fingerprint candidate | candidate, bytes must decide |
| GCC 3.2.2 + vendored PS2DEV patch | patch labels itself BETA 3, 2004-02-14 | reproducible source build used by current stage-one bootstrap | proven useful, globally newer than target |

Target date: January 24, 2004.

The archived decomp.me compiler bundles are preserved as historical compiler
artifacts. They may be host-platform binaries and are not assumed to execute
natively on ARM64 DroidSpaces. Their primary purpose in this repository is
provenance/fingerprint preservation; execution compatibility is a separate
question.

No compiler is considered the exact global SNES Station compiler solely from
its date. Function bytes are the gate.

## Executed September 2003 compiler control

The archived Linux i386 compiler runs under QEMU user mode with 32-bit glibc.
The archive contains the original compiler and assembler but not internal
headers or a linker. The control uses the ordinary pinned stage-one GCC
internal headers and the native binutils 2.14 linker for placement. The
explicit endian/non-PIC flags rejected by the older compiler are omitted;
its default output is little-endian EE code.

| Existing C++ candidate | 030926 linked bytes | Target bytes | Exact |
|---|---:|---:|---|
| `S9xMixSamplesO` | 5,176 | 5,360 | No |
| `init_display` | 532 | 548 | No |
| `top_level_gui` | 2,132 | 2,148 | No |
| `main_candidate` | 1,948 | 1,944 | No |

All four target slice hashes were independently checked against the original
unpacked January 2004 image. This is a control of the **existing source
candidates with their existing optimization profiles**, not an assertion
that the archived compiler could never match with different source or flags.
No canonical source or producer was promoted. The detailed public hash-only
[report](../../analysis/matching/archived-ee-030926-probe.json) can be
reproduced with:

```sh
make bootstrap-ee-stage1
python3 tools/probe-archived-ee-030926.py --qemu /path/to/qemu-i386 \
    --libc32 /path/to/32bit/glibc --check
```

Pass the directory containing `ld-linux.so.2` and `libc.so.6`.
The historical compiler and assembler remain unchanged in the committed
archive, and extracted files stay in ignored build output.
