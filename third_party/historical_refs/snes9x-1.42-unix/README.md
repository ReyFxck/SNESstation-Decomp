# Snes9x 1.42 Unix controller callbacks

Original source blobs from https://github.com/neozeed/snes9x-1.42 at
commit `b7a06f5e2a01e2e3143cb073ebc900cc9517dff5`:

- `snes9x/unix/svga.cpp`: Git blob `bdf511de2accbad44d80ac41f8821652f5a98bd3`
- `snes9x/unix/xf86.cpp`: Git blob `1be4ea1eb25fcdf0a4ea2f6b5fcad4ec248d1b8e`

The Snes9x 1.42 release archive is dated 2003-12-04
(https://www.lysator.liu.se/snes9x/1.42/), before the target's 2004-01-24
date. These independent peer ports contain the disabled mouse and Super
Scope callback bodies. Their original license and comments are preserved.
The common eight-byte return-zero code is not sufficient evidence to infer
which author file was used by the PS2 port.
