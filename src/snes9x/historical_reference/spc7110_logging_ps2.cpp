/* The PS2 port calls this Snes9x logging interface, but the target
 * implementation is an eight-byte no-op. Reconstructed disabled behavior,
 * not a copy of the original logging algorithm in spc7110.cpp.
 */
void Do7110Logging()
{
}
