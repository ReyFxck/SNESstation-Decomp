# Clean private-reference replay after historical source substitutions

The revision `bf5b80763f678f458a79146909a7f0f45ebd8c40` was cloned into a
clean checkout, the pinned EE GCC 3.2.2 C/C++ toolchains were rebuilt, and
the original private reference was verified before building. The complete
Stage-3P and outer ELF chain was replayed on 2026-12-11. This verifies the
46 source substitutions (86,864 linked bytes) already in that revision.
The fresh-checkout verification uses the pinned archived PS2SDK `sbrk.c`
instead of an optional research cache; its expected hash is unchanged.

| Gate | Result |
|---|---|
| Stage-3P code windows | 51/51 exact; 720,620 source bytes; zero residual/different bytes |
| Unpacked layout | 3,304,936 bytes; SHA-256 `739e058834564ba81c2d8fc61fd9977502e9714c7eaafdd3a4ce3ec546fad71b` |
| SjCRUNCH blocks | 13/13 exact; liblzo 2.10 level 8 |
| Compressed container | 714,268/714,268 exact; SHA-256 `597bdcee162d4f197154eaa58131799643ab2c061bb127bf4c9b7c91e9cce078` |
| Outer ELF | 726,968/726,968 exact; zero differing bytes |
| Original/rebuilt SHA-256 | `4e7e2e22f7b4da9b861b884471f6343086765810581a4c00e96d0dce6754f487` |
| Independent file comparison | `cmp original/SNES_EMU.ELF build/SNES_EMU.rebuilt.ELF`: exit 0 |

Reproduction: with the private original under `original/`, the historical
toolchains built and a compatible liblzo2 installed, run
`make sjcrunch-outer-elf-check layout-oracle-check` and the independent
`cmp` above. Set `SNESSTATION_LZO_LIBRARY` if necessary.

The separate public source-object proof remains a public proof, not a
whole-file revalidation; its claim fields are intentionally unchanged.
The private original and rebuilt binaries are not committed.

The official Snes9x 1.41-1 archive independently confirms both previously
preserved disabled-input callback bodies in the Unix SVGA and XFree86
ports. The full MS-DOS source is identical to the preserved 1.42 file,
strengthening provenance of the two path helpers. See the archived
reference directories for the original files and hashes. The alternate
September 2003 EE compiler experiment remains a nonmatching candidate;
no source or compiler substitution is promoted from it.

Binary identity is established independently of historical author-source
identity: function closure remains 1,041/1,041, historical-source evidence
964/1,041, and original-source provenance unresolved 77/1,041.
