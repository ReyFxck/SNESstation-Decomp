#!/usr/bin/env python3
"""Build a conservative, address-keyed inventory; never infer source identity from matching alone."""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis/source_tree/source_provenance.tsv"
SCRIPTS = ROOT / "analysis/source_tree/historical_scripts.tsv"
REPORT = ROOT / "docs/status/SOURCE_PROVENANCE.generated.md"
QUEUE = ROOT / "analysis/source_tree/remaining_source_review.tsv"
REF = ROOT / "third_party/historical_refs"
HIST = ("snes9x-", "ps2sdk-", "ps2dev-", "ps2lib-", "pgen-", "gcc-", "ee-gcc-",
        "newlib-", "gslib-", "historical-zlib-", "zlib-1.1.3-", "p60-ps2dev-")
LEVELS = ("unchanged-upstream-linked", "historical-variant-linked",
          "source-proof-adaptation-unclassified", "historical-match-recorded",
          "object-match-source-unclassified", "reconstruction-reviewed", "review-needed")
ARCHIVED_LINKED = "archived-upstream-prior-link-proof"
ARCHIVED_FROZEN = "archived-upstream-frozen-object-proof"
ARCHIVED_RAW = "archived-upstream-raw-target-proof"
ARCHIVED_NORMALIZED = "archived-upstream-normalized-target-proof"
ARCHIVED_VARIANT = "archived-implementation-variant-proof"
UPSTREAM_CLASSES = (LEVELS[0], ARCHIVED_RAW, ARCHIVED_LINKED, ARCHIVED_NORMALIZED, ARCHIVED_FROZEN)
VARIANT_CLASSES = (LEVELS[1], ARCHIVED_VARIANT)
RECONSTRUCTED_VERIFIED = "reconstructed-source-verified"
MNEMONIC_VERIFIED = "mnemonic-assembly-reconstruction-verified"
EVIDENCE_ORDER = (LEVELS[0], ARCHIVED_RAW, LEVELS[1], ARCHIVED_LINKED, ARCHIVED_NORMALIZED, ARCHIVED_FROZEN, ARCHIVED_VARIANT, RECONSTRUCTED_VERIFIED, MNEMONIC_VERIFIED, *LEVELS[2:])
# Recorded successful full linked extent proofs, not claims about original file identity.
RANGES = (
    (0x18EA58, 0x18F010, LEVELS[0], "third_party/historical_refs/pgen-403f1710-unzip/unshrink.c", "tools/run-pgen-unzip-source-recovery.py"),
    (0x18F010, 0x190700, LEVELS[0], "third_party/historical_refs/pgen-403f1710-unzip/unzip.c", "tools/run-pgen-unzip-source-recovery.py"),
    (0x190700, 0x193290, LEVELS[2], "third_party/historical_refs/snes9x-1.41-1-zlib", "tools/verify_zlib_reference.py"),
    (0x193290, 0x194628, LEVELS[1], "third_party/historical_refs/pgen-403f1710-gzio/gzio.c", "tools/run-zlib-gzio-source-recovery.py"),
    (0x194628, 0x198C58, LEVELS[2], "third_party/historical_refs/zlib-1.1.3", "tools/verify_zlib_reference.py"),
    (0x1A0740, 0x1A1AF4, LEVELS[0], "third_party/historical_refs/ps2sdk-01d62501-runtime/ee/rpc/memorycard/src/libmc.c", "tools/run-ps2sdk-archived-rpc-source-recovery.py"),
    (0x1A8420, 0x1A90F8, LEVELS[1], "third_party/historical_refs/ps2sdk-01d62501-runtime/ee/rpc/pad/src/libpad.c", "tools/run-ps2sdk-archived-rpc-source-recovery.py"),
    *((start, start+size, LEVELS[1], "third_party/historical_refs/ps2lib-kernel-lineage", "tools/verify_libkernel_reference.py")
      for start, size in ((0x19FCD0,80),(0x19CE60,176),(0x19F5D0,48),(0x19F018,96),(0x19F5C0,16),(0x19E474,64))),
)
PROOF_LEVELS = {"linked-historical-reference", "provider-linked-target", "historical-object",
                "provider-linked", "complete-frozen-linked-target"}

def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path: Path, delimiter="\t"):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))

def verify_archives():
    """All manifested historical archive files must remain unchanged."""
    for manifest in sorted(REF.glob("*/SOURCE.sha256")):
        seen = set()
        for line in manifest.read_text().splitlines():
            sha, name = line.split(maxsplit=1)
            path = manifest.parent / name
            if (name in seen or not path.resolve().is_relative_to(manifest.parent.resolve())
                    or not path.is_file() or digest(path) != sha):
                raise ValueError(f"historical archive drift: {rel(path)}")
            seen.add(name)

def historical(provenance: str) -> bool:
    return (provenance.startswith(HIST) and "target-authoritative" not in provenance
            and "prototype-model" not in provenance and "prebuilt" not in provenance
            and "libgs-a" not in provenance and "libgcc-a" not in provenance
            and provenance != "historical-zlib-object")

def generate():
    target = read(ROOT / "analysis/progress_targets.csv", ",")
    models = {int(row["address"],16): row for row in read(ROOT / "analysis/source_readiness.csv", ",")}
    addresses = {int(row["address"],16) for row in target}
    if len(addresses) != len(target) or addresses != models.keys():
        raise ValueError("function inventory addresses differ")
    evidence = collections.defaultdict(list)
    def register(address, level, source, witness):
        if address in addresses:
            evidence[address].append((level, source, witness))
    for path in sorted((ROOT / "analysis/matching").glob("*validated*.tsv")):
        for row in read(path):
            if row.get("result") != "MATCH" or row.get("differing_bytes") != "0":
                continue
            if row.get("unknown_relocations", "").strip() or row.get("normalized_equal") != "True":
                continue
            source, prov = row.get("source", ""), row.get("provenance", "")
            if source.startswith(("/root/", "/mnt/", "/workspace/")):
                source = row.get("object", "")
            if historical(prov):
                level = LEVELS[3]
            elif prov.startswith(("cached-", "historical-")) or "prebuilt" in prov or "libgs-a" in prov or "libgcc-a" in prov:
                level = LEVELS[4]
            elif "recovered" in prov or "reconstruction" in prov:
                level = LEVELS[5]
            else:
                continue
            register(int(row["address"],16), level, source, rel(path))
    # The pinned gsLib archive and independently rebuilt ZIP source objects.
    path = ROOT / "analysis/functions/gslib_legacy_zip_audit.tsv"
    for row in read(path):
        if row["result"] == "MATCH" and row["differing_bytes"] == "0":
            level = LEVELS[3] if row["kind"] == "historical-source" else LEVELS[4]
            if row["linked_listing_equal"] == "True" and row["kind"] == "historical-source":
                level = LEVELS[0]
            source = row["source"]
            if row["kind"] == "historical-object":
                member = source.rsplit("(", 1)[1].removesuffix(")")
                filename = {"gsDriver.o": "gsDriver.cpp", "gsPipe.o": "gsPipe.cpp",
                            "gsFont.o": "gsFont.cpp", "hw.o": "hw.c"}[member]
                # The original official distribution contains the identical archive,
                # not just a coincidentally named source file.
                register(int(row["address"], 16), level,
                         f"third_party/historical_refs/gslib-0.51-20050702/source/{filename}",
                         rel(path))
            register(int(row["address"], 16), level, source, rel(path))
        elif row["linked_listing_equal"] == "INCOMPLETE" and row["kind"] == "historical-source":
            register(int(row["address"], 16), LEVELS[4], row["source"], rel(path))
    # The separately emitted weak inline is not part of the contiguous listing.
    # Its prior private-target archive-symbol proof is preserved and the new
    # source gate regenerates its COMDAT section bit-for-bit.
    register(0x1B0790, LEVELS[3],
             "third_party/historical_refs/gslib-0.51-20050702/source/gsDriver.h",
             "tools/run-gslib-legacy-zip-audit.py;analysis/matching/hunt1041-v49-validated-20.tsv")
    # Rebuilt complete historical archive members. Group proofs compare
    # independently linked bytes; frozen-object matches retain the weaker class.
    path = ROOT / "analysis/functions/archived_runtime_source_audit.tsv"
    for row in read(path):
        if row["status"] != "MEMBER_TEXT_EXACT":
            continue
        start = int(row["address"], 16)
        end = start + int(row["size"])
        level = LEVELS[0] if row["proof"] in ("linked-target-hash", "raw-target-hash") else ARCHIVED_FROZEN
        for address in addresses:
            if start <= address < end:
                register(address, level, row["source"], rel(path))
    # Pristine implementation TUs rebuilt with documented ABI headers, matching
    # prior complete proof hashes. Frozen object evidence is kept separate from
    # a verified linked target. Neither proves original SNES Station file identity.
    for filename in ("archived_snes9x_source_audit.tsv", "archived_zlib_source_audit.tsv"):
        path = ROOT / "analysis/functions" / filename
        seen = set()
        for row in read(path):
            address = int(row["address"], 16)
            source = ROOT / row["source"]
            if (address not in addresses or address in seen
                    or not source.resolve().is_relative_to(REF.resolve())
                    or not source.is_file() or digest(source) != row["source_sha256"]):
                raise ValueError(f"invalid archived source evidence: {filename} {address:#x}")
            seen.add(address)
            if filename.startswith("archived_snes9x"):
                if row["status"] != "ARCHIVED_IMPLEMENTATION_REBUILT":
                    raise ValueError("unexpected Snes9x proof status")
                level = ARCHIVED_LINKED if row["witness_linked_sha256"] else ARCHIVED_FROZEN
                if level == ARCHIVED_LINKED and row["witness_proof"] not in PROOF_LEVELS:
                    raise ValueError("unknown linked witness")
                if level == ARCHIVED_FROZEN and row["witness_proof"] != "frozen-code-window":
                    raise ValueError("unknown frozen witness")
            elif row["proof"] == "complete-linked-extent":
                level = LEVELS[0]
            elif row["proof"] == "frozen-object-and-listing":
                level = ARCHIVED_FROZEN
            else:
                raise ValueError("unknown zlib source proof")
            register(address, level, row["source"], rel(path))
    for filename in ("archived_gcc_runtime_source_audit.tsv", "archived_snes9x_frontier_audit.tsv",
                     "archived_rpc_frontier_audit.tsv", "archived_xprintf_source_audit.tsv",
                     "archived_gslib_frontier_audit.tsv", "archived_ps2_startup_audit.tsv", "archived_libc_mtap_audit.tsv",
                     "archived_kernel_extra_audit.tsv", "archived_unzip_frontier_audit.tsv", "archived_c4_math_audit.tsv", "archived_snes9x_window_audit.tsv",
                     "archived_snes9x_variant_audit.tsv", "archived_final_frontier_audit.tsv"):
        path = ROOT / "analysis/functions" / filename
        seen = set()
        for row in read(path):
            address = int(row["address"], 16)
            source = ROOT / row["source"]
            if (address not in addresses or address in seen or not source.is_file()
                    or not source.resolve().is_relative_to(REF.resolve())
                    or digest(source) != row["source_sha256"]):
                raise ValueError(f"invalid archived frontier evidence: {filename} {address:#x}")
            seen.add(address)
            level = {"raw-target": ARCHIVED_RAW, "linked-target": ARCHIVED_RAW, "normalized-target": ARCHIVED_NORMALIZED,
                     "prior-linked-proof": ARCHIVED_LINKED, "frozen-object": ARCHIVED_FROZEN}[row["proof"]]
            if row.get("implementation_sha256", row["source_sha256"]) != row["source_sha256"]:
                level = ARCHIVED_VARIANT
            register(address, level, row["source"], rel(path))
    # Local source is tested against target bytes or frozen source objects,
    # independently of whether its original historical implementation is known.
    path = ROOT / "analysis/functions/reconstructed_frontier_audit.tsv"
    seen = set()
    for row in read(path):
        address = int(row["address"], 16)
        source = ROOT / row["source"]
        if (address not in addresses or address in seen or not source.is_file()
                or not source.resolve().is_relative_to((ROOT / "src").resolve())
                or digest(source) != row["source_sha256"]
                or row["proof"] not in ("linked-target", "linked-target-hybrid", "linked-target-mnemonic-assembly", "raw-target", "frozen-object")
                or len(row["raw_sha256"]) != 64):
            raise ValueError(f"invalid reconstructed source evidence: {address:#x}")
        seen.add(address)
        register(address, MNEMONIC_VERIFIED if row["proof"] == "linked-target-mnemonic-assembly"
                 else RECONSTRUCTED_VERIFIED, row["source"], rel(path))
    for path in sorted((ROOT / "analysis/functions").glob("*exact*.tsv")):
        for row in read(path):
            if row.get("address") and row.get("proof_level") in PROOF_LEVELS:
                register(int(row["address"],16), LEVELS[2], row.get("source_file", ""), rel(path))
    path = ROOT / "analysis/functions/native_pending_target_relations.tsv"
    for row in read(path):
        register(int(row["target_address"],16),
                 LEVELS[2] if row["relation"] in ("exact-linked-target", "exact-normalized-target") else LEVELS[5],
                 "src/snes9x/historical_reference", rel(path))
    for start, end, level, source, witness in RANGES:
        for address in addresses:
            if start <= address < end:
                register(address, level, source, witness)
    rows = []
    for row in sorted(target, key=lambda x: int(x["address"],16)):
        address = int(row["address"],16)
        ev = sorted(set(evidence[address]), key=lambda x: (EVIDENCE_ORDER.index(x[0]),x[1],x[2]))
        level = ev[0][0] if ev else LEVELS[-1]
        strongest = [e for e in ev if e[0] == level]
        rows.append(dict(address=row["address"], name=row["name"], area=row["area"],
                         binary_status=row["status"], source_form=models[address]["source_form"],
                         source_status=level,
                         current_models=models[address]["source_files"],
                         candidate_sources=";".join(sorted({e[1] for e in strongest if e[1]})),
                         strongest_witnesses=";".join(sorted({e[2] for e in strongest})),
                         other_witnesses=";".join(sorted({e[2] for e in ev if e[0]!=level})),
                         next_action=("retain-and-audit-file-identity" if level in (*UPSTREAM_CLASSES, *VARIANT_CLASSES, LEVELS[2]) else
                                      "rebuild-from-pinned-source" if level in LEVELS[3:5] else
                                      "retain-verified-local-source; investigate-original-provenance" if level == RECONSTRUCTED_VERIFIED else
                                      "retain-exact-mnemonic-source; investigate-C++-and-original-provenance" if level == MNEMONIC_VERIFIED else
                                      "identify-upstream-or-document-local-code")))
    scripts = []
    for manifest in sorted(REF.glob("*/SOURCE.sha256")):
        for line in manifest.read_text().splitlines():
            sha, name = line.split(maxsplit=1)
            if (Path(name).name.startswith("Makefile") or Path(name).name in ("configure", "configure.in", "dependencies", "xenofarm_gdb_cmd")
                    or name.lower().endswith((".sh", ".ld", ".mak", ".make", ".bat", ".am")) or Path(name).name in ("t-elf", "t-mips")):
                scripts.append(dict(path=rel(manifest.parent/name), sha256=sha,
                                    status="upstream-exact-target-identity-unproved",
                                    provenance=rel(manifest.parent/"PROVENANCE.txt")))
    for file in sorted((ROOT/"third_party/toolchain").rglob("*.patch")):
        scripts.append(dict(path=rel(file), sha256=digest(file), status="historical-toolchain-patch",
                            provenance="tools/fetch_ee_toolchain_recipe.py"))
    rows_count = collections.Counter(r["source_status"] for r in rows)
    report = ["# Source provenance inventory", "", "> Generated by `tools/source_provenance.py`.",
              "", f"Scope: {len(rows)} audited entries (not a count of every compiler-created function).",
              "Binary matching, original-source provenance, source adaptation and canonical ownership are separate.",
              "", "| Evidence class | Entries | Percent |", "|---|---:|---:|"]
    for level in EVIDENCE_ORDER:
        count = rows_count[level]
        report.append(f"| `{level}` | {count} | {100*count/len(rows):.2f}% |")
    upstream_count = sum(rows_count[level] for level in UPSTREAM_CLASSES)
    variant_count = sum(rows_count[level] for level in VARIANT_CLASSES)
    report += ["", f"Upstream implementation evidence: {upstream_count}/{len(rows)} ({100*upstream_count/len(rows):.2f}%).",
               f"Historical variants: {variant_count}; combined: {upstream_count+variant_count}/{len(rows)}.",
               f"Historical plus verified local reconstruction evidence (excluding the separate mnemonic assembly class): {upstream_count+variant_count+rows_count[RECONSTRUCTED_VERIFIED]}/{len(rows)}.",
               f"Readable mnemonic assembly reconstructions: {rows_count[MNEMONIC_VERIFIED]}; combined preservation evidence: {upstream_count+variant_count+rows_count[RECONSTRUCTED_VERIFIED]+rows_count[MNEMONIC_VERIFIED]}/{len(rows)}. This does not establish original C/C++ source identity.",
               "", "The official gsLib 0.51 source distribution is now archived and independently recompiled. "
               "All four historical implementation files reproduce their bundled code, data and relocations; 67 complete target extents have exact linked listing matches. "
               "Eight other extents have incomplete public listings.", "",
               "The three preserved 2004 PS2SDK runtime revisions reproduce 47 complete linked or raw target member hashes; seven more reproduce frozen objects and three candidates remain rejected. The portable Snes9x 1.41-1 archive is now independently rebuilt: 230 audited symbols reproduce prior linked proof inputs, 28 reproduce frozen object windows. The associated zlib gates add 22 complete linked extents and 48 frozen-object/listing proofs. The PS2 header profile is reconstructed; the archived implementation units are not edited.", "",
               "The latest GCC and RPC passes add 157 and 17 identified target entries respectively. The Snes9x frontier adds 51 entries, 34 from unchanged implementation units and 17 requiring V52 source variants. The historical xprintf source is directly linked against all five published extents, excluding the divergent puts override. Five gsLib routines formerly missing listing words now reproduce complete target spans using the independently hash-pinned residual evidence. Four additional gsLib methods reproduce three frozen object windows and one complete raw target hash. The C4 math gate rebuilds all six bodies from a pinned source adaptation; five audited entries and one auxiliary companion are linked exactly. The explicit Snes9x windows and variant gates verify eight and thirteen further entries respectively. The final-frontier gate adds 69 further entries from complete module partitions, original inline implementations, zlib linked bytes, original PS2DEV/PS2SDK sources, and documented port variants (including five DSP1 functions and the fioGets and puts runtime adaptations, four Newlib math functions and the Snes9x IPS patch loader, and three SPC7110 pack/cache partitions). Seven additional entries from archived C4 sprite/scale/line bodies, the ZSNES snapshot importer, stereo/mono mixers and the playback/SPC700 partition now have independently regenerated linked evidence. The S-DD1 pack loader now independently regenerates from the archived Win32 source with PS2 fileIO and device path changes while preserving the original index-format comments. Two PS2 device-path helpers now independently regenerate from a contemporary Snes9x 1.42 MS-DOS source witness with explicitly documented device-prefix and separator adaptations; the splitter retains four EE byte-copy instructions. The archived 2004 PGEN module-loader body reproduces all 156 linked target bytes after adapting the return handling and C declarations; the canonical object remains unchanged. The mixed S9xSetC4/is_hex partition is retained as a reconstruction, despite verified S9xSetC4 lineage. Every entry of the preceding 156-address queue is audited in analysis/source_tree/frontier_156_review.tsv; unresolved provenance is retained in analysis/source_tree/remaining_source_review.tsv.", "",
               "Even the first class proves an unchanged **upstream** file reproduces the target; it does not prove the original SNES Station file was identical.",
               f"{rows_count[RECONSTRUCTED_VERIFIED]} separate local reconstructions are verified against target bytes or complete frozen objects; they are not included in historical provenance. An object match may be historical or reconstructed; its implementation provenance is not classified here. A review-needed entry may have prior investigations not encoded in these ledgers.",
               "The source-proof class includes reviewed adaptations and is not a claim of pristine source. Within the local reconstructions, linked-target-hybrid explicitly identifies C/C++ with nonempty assembly for exact linked code; it does not claim a compiler-only C/C++ match. The mnemonic assembly class independently assembles and links explicit MIPS instructions and symbolic providers; its two C++ candidates remain nonmatching and are not promoted. The archived-upstream classes distinguish raw target bytes, relocation-normalized target bytes, prior linked proof inputs and frozen object evidence. Reconstructed headers remain separate. The archived implementation variant class explicitly requires implementation modifications.", "",
               f"Historical script/patch rows: {len(scripts)}. No archived build script is asserted to be the original SNES Station script.",
               "", "## Review queue by area", "", "| Area | Entries needing source-level review |", "|---|---:|"]
    queue = collections.Counter(r["area"] for r in rows if r["source_status"] not in (*UPSTREAM_CLASSES, *VARIANT_CLASSES))
    report.extend(f"| {area} | {count} |" for area,count in sorted(queue.items(), key=lambda x:(-x[1],x[0])))
    remaining = []
    for row in rows:
        if row["source_status"] in (*UPSTREAM_CLASSES, *VARIANT_CLASSES):
            continue
        remaining.append(dict(address=row["address"], name=row["name"], area=row["area"],
                              source_status=row["source_status"], candidate_sources=row["candidate_sources"],
                              current_models=row["current_models"], strongest_witnesses=row["strongest_witnesses"],
                              next_action=row["next_action"]))
    return {OUT: tsv(rows), SCRIPTS: tsv(scripts), REPORT: "\n".join(report)+"\n",
            QUEUE: tsv(remaining)}

def tsv(rows):
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf, fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    return buf.getvalue()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    verify_archives()
    for path, data in generate().items():
        if args.check:
            if not path.is_file() or path.read_text()!=data:
                raise SystemExit(f"stale {rel(path)}; run python3 tools/source_provenance.py")
        else:
            path.write_text(data,encoding="utf-8")
    print("source provenance inventory: OK")
if __name__=="__main__":
    main()
