# Snes9x 1.41-1 Unix peer ports

Original files from the release archive
https://www.lysator.liu.se/snes9x/1.41-1/snes9x-1.41-1-src.tar.gz
(SHA-256 `5e8b72c88c889464746e2f2f10449b9b324451c095a343081057f8f7ceb8378b`),
at `snes9x-1.41-1-src/snes9x/unix/svga.cpp` and `xf86.cpp`.
Raw bytes, comments and license retained. XFree86 is byte-identical to the
archived 1.42 file. Both releases contain the same disabled-input callback
bodies and independently reproduce the target code after adding C linkage.
This is peer-port evidence, not proof of the original PS2 author unit.
