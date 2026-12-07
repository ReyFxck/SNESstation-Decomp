"""Host-only checks for preservation of the original runtime inputs."""
import csv
import unittest
from collections import Counter
from pathlib import Path

import runtime_members as rm


class ArchivedRuntimeTests(unittest.TestCase):
    def test_all_pinned_non_compiler_inputs_are_archived(self):
        rows = rm.validate_inputs(rm.DEFAULT_INPUTS)
        for row in rows:
            if row["revision"] == rm.GCC_INPUT:
                continue
            with self.subTest(revision=row["revision"], path=row["path"]):
                archive = rm.ROOT / "third_party/historical_refs" / (
                    f"ps2sdk-{row['revision'][:8]}-runtime"
                ) / row["path"]
                self.assertEqual(rm.digest(archive.read_bytes()), row["sha256"])

    def test_archived_proof_ledger_keeps_rejections_separate(self):
        path = rm.ROOT / "analysis/functions/archived_runtime_source_audit.tsv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual(Counter(row["proof"] for row in rows), {
            "linked-target-hash": 36, "raw-target-hash": 11,
            "frozen-object-match": 7, "rejected-candidate-rebuilt": 2,
            "rejected-target-variant": 1,
        })
        for row in rows:
            self.assertTrue((rm.ROOT / row["source"]).is_file())
            if row["proof"].startswith("rejected"):
                self.assertNotEqual(row["status"], rm.EXACT)
            elif row["proof"] == "raw-target-hash":
                self.assertEqual(row["text_sha256"], row["target_sha256"])
