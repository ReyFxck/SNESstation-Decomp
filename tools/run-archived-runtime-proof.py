#!/usr/bin/env python3
"""Rebuild the frozen PS2LIB member roster from locally preserved Git blobs."""
from __future__ import annotations
import argparse
import csv
import io
import re
from pathlib import Path
from types import SimpleNamespace

import runtime_members as rm

ROOT = rm.ROOT
BUILD = ROOT / "build/runtime-archived-proof"
OUT = ROOT / "analysis/functions/archived_runtime_source_audit.tsv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    compiler = rm.libgcc.resolve_tool(str(ROOT / "build/toolchains/ee-gcc-3.2.2-stage1/prefix/bin/ee-gcc"))
    for row in rm.validate_inputs(rm.DEFAULT_INPUTS):
        if row["revision"] != rm.GCC_INPUT:
            archive = ROOT / "third_party/historical_refs" / f"ps2sdk-{row['revision'][:8]}-runtime" / row["path"]
            rm.verify_payload(archive.read_bytes(), row["sha256"], str(archive))
    options = SimpleNamespace(inputs=rm.DEFAULT_INPUTS, compiler=str(compiler), ar=None,
                              source_cache=None, build_dir=BUILD)
    built, closures = rm.build_members(options)
    frozen = {r["member"]: r for r in rm.libgcc.read_table(rm.DEFAULT_OBJECTS, rm.OBJECT_FIELDS)}
    rows = []
    for member in rm.MEMBERS:
        elf = rm.ELFFile(built[member.key])
        image, masks, normalized = rm.libgcc.text_image(built[member.key])
        record = frozen[member.key]
        actual = dict(input_closure_sha256=closures[member.key], text_sha256=rm.digest(image),
                      normalized_sha256=rm.digest(normalized), symbols_sha256=rm.symbol_digest(elf))
        if (len(image), len(masks)) != (member.size, member.relocations) or any(record[k] != v for k,v in actual.items()):
            raise SystemExit(f"frozen runtime object differs: {member.key}")
        # No target bytes or relocation values are copied into source/object.
        # A zero-relocation member whose raw hash equals the frozen linked
        # target hash is already byte exact without any link-time fixups.
        exact = member.status == rm.EXACT
        raw = exact and rm.digest(image) == record["target_sha256"]
        rows.append(dict(member=member.key, source=(
            f"third_party/historical_refs/ps2sdk-{member.revision[:8]}-runtime/{member.source}"),
            define=member.define, address=f"0x{member.base:08x}" if exact else "",
            size=member.size, relocations=member.relocations, status=member.status,
            proof="raw-target-hash" if raw else "frozen-object-match" if exact else "rejected-candidate-rebuilt",
            text_sha256=actual["text_sha256"], target_sha256=record["target_sha256"]))
    # Link exact historical string/printf/loadfile wrappers with their recorded
    # external providers, independently validating the frozen target hashes.
    providers = {"strcat": {"strcpy": 0x19C528}, "strrchr": {"strchr": 0x19C610},
                 "vsprintf": {"vsnprintf": 0x19E2E0}, "printf": {"vprintf": 0x19FAA8},
                 "sprintf": {"vsprintf": 0x19E364},
                 "calloc": {"malloc": 0x19E4B4, "memset": 0x19C39C},
                 "SifLoadModule": {"_SifLoadModule": 0x19F7E8},
                 "SifLoadModuleBuffer": {"_SifLoadModuleBuffer": 0x19F8F4},
                 "SifIopReset": {"SifStopDma": 0x19F5D0, "memset": 0x19C39C,
                                 "strlen": 0x19C5E8, "strncpy": 0x19C550, "SifSetDma": 0x19CEE0,
                                 "SifSetReg": 0x19CEF0, "SifGetReg": 0x19CF00,
                                 "SifWriteBackDCache": 0x19CF10},
                 "fio_putc": {"fioWrite": 0x19D244}}
    for row in rows:
        stem = Path(row["member"]).stem
        if stem not in providers:
            continue
        script = BUILD / f"{stem}.ld"
        script.write_text("".join(f"PROVIDE({name} = {va:#x});\n" for name,va in providers[stem].items())
                          + f"SECTIONS {{ .text {row['address']} : {{ *(.text) }} "
                          + "/DISCARD/ : { *(.data) *(.bss*) *(COMMON) *(.rodata*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) } }\n")
        linked = BUILD / f"{stem}.elf"
        raw = BUILD / f"{stem}.text"
        rm.run([compiler.with_name("ee-ld"), "-EL", "-T", script, built[row["member"]], "-o", linked])
        rm.run([compiler.with_name("ee-objcopy"), "-j", ".text", "-O", "binary", linked, raw])
        if len(raw.read_bytes()) != row["size"] or rm.digest(raw.read_bytes()) != row["target_sha256"]:
            raise SystemExit(f"linked runtime target hash differs: {stem}")
        row["proof"] = "linked-target-hash"
    # Further selectors from the pristine string.c, not the adapted files
    # from src/ps2; compare all linked bytes to public instruction listings.
    inc = [f"-I{BUILD}/inputs/{rev}/{rel}" for rev,rel in rm.INCLUDE_DIRS]
    inc += ["-I" + str(rm.run([compiler, "-print-file-name=include"])).strip()]
    extra = (
        ("ctype", "F_ctype", 0x19EDAC, 616, {}, None),
        ("strcasecmp", "F_strcasecmp", 0x19E860, 132, {"tolower": 0x19EDAC}, None),
        ("strncasecmp", "F_strncasecmp", 0x19E8E4, 184, {"tolower": 0x19EDAC}, None),
        ("strtok", "F_strtok", 0x19E99C, 264, {"strchr": 0x19C610}, 0x445140),
        ("strstr", "F_strstr", 0x19EAF8, 136, {"strlen": 0x19C5E8, "strncmp": 0x19C410}, None),
        ("strncmp", "", 0x19C410, 72, {}, None),
    )
    words = {}
    for name in ("libc_text_0019e860.asm", "libkernel_strings_0019c364.asm"):
        for line in (ROOT / "analysis/functions" / name).read_text().splitlines():
            m = re.match(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", line, re.I)
            if m:
                address = int(m[1], 16)
                data = bytes.fromhex(m[2])
                if address in words and words[address] != data:
                    raise SystemExit(f"conflicting listing at {address:#x}")
                words[address] = data
    for stem, define, base, size, provision, bss in extra:
        path = "ee/libc/src/strncmp.S" if stem == "strncmp" else "ee/libc/src/string.c"
        source = ROOT / "third_party/historical_refs/ps2sdk-694100b7-runtime" / path
        if stem == "strncmp":
            rm.verify_payload(source.read_bytes(), "6e41c9ea954ff0fc742fb11a82a9303040a1674353bf50abb42ebf3f60b09a84", str(source))
        obj = BUILD / f"extra-{stem}.o"
        rm.run([compiler, *rm.FLAGS, *inc, *(["-D"+define] if define else []), "-c", source, "-o", obj])
        script = BUILD / f"extra-{stem}.ld"
        script.write_text("".join(f"PROVIDE({n} = {v:#x});\n" for n,v in provision.items())
                          + f"SECTIONS {{ .text {base:#x} : {{ *(.text) }} "
                          + (f".bss {bss:#x} (NOLOAD) : {{ *(.bss) *(COMMON) }} " if bss else "")
                          + "/DISCARD/ : { *(.data) *(.bss*) *(COMMON) *(.rodata*) *(.reginfo) *(.pdr) *(.mdebug*) *(.comment) *(.note*) } }\n")
        elf, raw = BUILD / f"extra-{stem}.elf", BUILD / f"extra-{stem}.text"
        rm.run([compiler.with_name("ee-ld"), "-EL", "-T", script, obj, "-o", elf])
        rm.run([compiler.with_name("ee-objcopy"), "-j", ".text", "-O", "binary", elf, raw])
        target = b"".join(words[a] for a in range(base, base+size, 4))
        if raw.read_bytes() != target:
            raise SystemExit(f"archived {stem} linked listing differs")
        image, masks, _ = rm.libgcc.text_image(obj)
        rows.append(dict(member=f"extra/{stem}.o", source=source.relative_to(ROOT).as_posix(),
                         define=define, address=f"0x{base:08x}", size=size, relocations=len(masks),
                         status=rm.EXACT, proof="linked-target-hash", text_sha256=rm.digest(image),
                         target_sha256=rm.digest(target)))
    # Link original selectors in their observed archive order. These scripts
    # are recovery scaffolding, copied from the established raw link gates.
    groups = (
        ("sifrpc", rm.APR18, "ee/kernel/src/sifrpc.c",
         (("SifBindRpc", "F_SifBindRpc", 0x19C688, 296),
          ("SifCallRpc", "F_SifCallRpc", 0x19C7B0, 432),
          ("SifRpcMain", "F_SifRpcMain", 0x19C960, 1040),
          ("_rpc_get_packet", "F__rpc_get_packet", 0x19CD70, 188),
          ("_rpc_get_fpacket", "F__rpc_get_fpacket", 0x19CE2C, 48)),
         (("text", 0x19C688, 0x19CE5C, "sifrpc_0019c688.asm"),)),
        ("sifcmd", rm.APR18, "ee/kernel/src/sifcmd.c",
         (("sif_cmd_send", "F_sif_cmd_send", 0x19F138, 420),
          ("sif_cmd_main", "F_sif_cmd_main", 0x19F2DC, 616),
          ("sif_cmd_addhandler", "F_sif_cmd_addhandler", 0x19F544, 56),
          ("sif_sreg_get", "F_sif_sreg_get", 0x19F57C, 24),
          ("_sif_cmd_int_handler", "F__sif_cmd_int_handler", 0x19FBF0, 224)),
         (("text.cmd", 0x19F138, 0x19F594, "sifcmd_0019f138.asm"),
          ("text.irq", 0x19FBF0, 0x19FCD0, "sifcmd_irq_0019fb00.asm"))),
        ("fileio", rm.APR18, "ee/kernel/src/fileio.c",
         (("fio_open", "F_fio_open", 0x19CFC0, 208),
          ("fio_close", "F_fio_close", 0x19D090, 144),
          ("fio_read", "F_fio_read", 0x19D120, 292),
          ("fio_write", "F_fio_write", 0x19D244, 284),
          ("fio_lseek", "F_fio_lseek", 0x19D360, 176),
          ("fio_mkdir", "F_fio_mkdir", 0x19D410, 160),
          ("_fio_read_intr", "F__fio_read_intr", 0x19D4B0, 132),
          ("fio_putc", "F_fio_putc", 0x19D534, 36),
          ("fio_gets", "F_fio_gets", 0x19D558, 168)),
         (("text", 0x19CFC0, 0x19D600, "fileio_0019cfc0.asm"),)),
        ("alloc", rm.APR15, "ee/libc/src/alloc.c",
         (("malloc", "F_malloc", 0x19E474, 468),
          ("calloc", "F_calloc", 0x19E648, 80),
          ("memalign", "F_memalign", 0x19E698, 236),
          ("free", "F_free", 0x19E784, 220)),
         (("text", 0x19E474, 0x19E860, "libkernel_heap_0019e474.asm"),)),
    )
    for group, revision, path, members, sections in groups:
        directory = BUILD / f"group-{group}"
        directory.mkdir(exist_ok=True)
        source = BUILD / "inputs" / revision / path
        archived_source = f"third_party/historical_refs/ps2sdk-{revision[:8]}-runtime/{path}"
        for stem, define, address, size in members:
            rm.run([compiler, *rm.FLAGS, *inc, "-D"+define, "-c", source, "-o", directory / f"{stem}.o"])
        script = ROOT / "matching/ee_abi_compat/archived-runtime" / f"{group}.ld"
        rm.run([compiler.with_name("ee-ld"), "-EL", "-T", script,
                *(f"{m[0]}.o" for m in members), "-o", "linked.elf"], cwd=directory)
        linked = {}
        target = {}
        for section, base, end, listing in sections:
            rm.run([compiler.with_name("ee-objcopy"), "-j", "."+section, "-O", "binary",
                    "linked.elf", section+".bin"], cwd=directory)
            payload = (directory / (section+".bin")).read_bytes()
            linked.update({base+i:payload[i:i+4] for i in range(0,len(payload),4)})
            for line in (ROOT / "analysis/functions" / listing).read_text().splitlines():
                match = re.match(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+){3}[0-9a-f]{2})(?:\s|$)", line, re.I)
                if match:
                    a = int(match[1],16)
                    if base <= a < end:
                        target[a] = bytes.fromhex(match[2])
        for stem, define, address, size in members:
            image, masks, _ = rm.libgcc.text_image(directory / f"{stem}.o")
            expected = b"".join(target[a] for a in range(address,address+size,4))
            actual = b"".join(linked[a] for a in range(address,address+size,4))
            if stem == "fio_gets":
                if len(image) != 172 or actual == expected:
                    raise SystemExit("historical fio_gets rejection drift")
                proof = "rejected-target-variant"
                status = rm.BLOCKED
            else:
                if len(image) != size or actual != expected:
                    raise SystemExit(f"archived group member linked mismatch: {stem}")
                proof = "linked-target-hash"
                status = rm.EXACT
            existing = next((r for r in rows if r["source"] == archived_source and r["define"] == define),None)
            if existing:
                if existing["target_sha256"] != rm.digest(expected):
                    raise SystemExit(f"frozen group target hash mismatch: {stem}")
                existing["proof"] = proof
            else:
                rows.append(dict(member=f"extra/{stem}.o", source=archived_source, define=define,
                                 address=f"0x{address:08x}", size=size, relocations=len(masks),
                                 status=status, proof=proof, text_sha256=rm.digest(image),
                                 target_sha256=rm.digest(expected)))
    rows.sort(key=lambda r:r["member"])
    f = io.StringIO(newline="")
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.check:
        if OUT.read_text() != f.getvalue():
            raise SystemExit("archived runtime proof ledger drift")
    else:
        OUT.write_text(f.getvalue())
    from collections import Counter
    print(dict(Counter(r["proof"] for r in rows)))
    print(f"PASS: {len(rows)} pinned original-source objects rebuilt")


if __name__ == "__main__":
    main()
