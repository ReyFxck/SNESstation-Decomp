# Independently verified local frontend implementations

These direct-ABI C implementations originated in the project's V47 and V48
matching candidates, not an archived SNES Station source distribution. They
are separated from both historical references and canonical translation units
to avoid duplicate providers and preserve the existing executable build.

The historical EE GCC profiles in `tools/reconstructed_frontier.py` compile
them and compare each selected complete symbol's bytes and relocation count
to the frozen matching windows in `analysis/link_identity/code_windows.json`.
The exact source hashes and proof levels are recorded in
`analysis/functions/reconstructed_frontier_audit.tsv`.

Some historical behaviour is unsafe outside the original binary's calling
context: the path wrapper returns a pointer into its stack frame. It is
preserved solely for matching research, not recommended for modern use.
