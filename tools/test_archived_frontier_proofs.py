import collections
import unittest

import source_provenance as gate


class ArchivedFrontierProofTests(unittest.TestCase):
    def test_frozen_ledgers_and_source_hashes(self):
        for file, total in (
            ("archived_gcc_runtime_source_audit.tsv", 157),
            ("archived_snes9x_frontier_audit.tsv", 51),
            ("archived_rpc_frontier_audit.tsv", 17),
            ("archived_xprintf_source_audit.tsv", 11),
            ("archived_gslib_frontier_audit.tsv", 9),
            ("archived_ps2_startup_audit.tsv", 7),
            ("archived_libc_mtap_audit.tsv", 3),
            ("archived_kernel_extra_audit.tsv", 3),
            ("archived_unzip_frontier_audit.tsv", 9),
            ("archived_c4_math_audit.tsv", 5),
            ("archived_snes9x_window_audit.tsv", 8),
            ("archived_snes9x_variant_audit.tsv", 13),
            ("archived_final_frontier_audit.tsv", 38),
        ):
            rows = gate.read(gate.ROOT / "analysis/functions" / file)
            self.assertEqual(len(rows), total)
            self.assertEqual(len({r["address"] for r in rows}), total)
            for row in rows:
                self.assertEqual(gate.digest(gate.ROOT / row["source"]), row["source_sha256"])
                if row["proof"] in ("raw-target", "linked-target"):
                    self.assertEqual(row["raw_sha256"], row["target_sha256"])
                elif row["proof"] == "normalized-target":
                    self.assertEqual(len(row["target_sha256"]), 64)
                elif row["proof"] == "frozen-object":
                    self.assertEqual(row["target_sha256"], "")
    def test_complete_inventory_and_remaining_queue(self):
        rows = gate.read(gate.OUT)
        counts = collections.Counter(r["source_status"] for r in rows)
        self.assertEqual(sum(counts.values()), 1041)
        self.assertEqual(sum(counts[k] for k in gate.UPSTREAM_CLASSES), 806)
        self.assertEqual(sum(counts[k] for k in gate.VARIANT_CLASSES), 117)
        queue = gate.read(gate.QUEUE)
        self.assertEqual(len(queue), 118)
        self.assertEqual({r["address"] for r in queue}, {
            r["address"] for r in rows
            if r["source_status"] not in (*gate.UPSTREAM_CLASSES, *gate.VARIANT_CLASSES)
        })
        self.assertEqual(counts["review-needed"], 10)

    def test_reviewed_frontier_scope(self):
        scope = gate.read(gate.ROOT / "analysis/source_tree/frontier_156_scope.tsv")
        review = gate.read(gate.ROOT / "analysis/source_tree/frontier_156_review.tsv")
        self.assertEqual(len(scope), 156)
        self.assertEqual([r["address"] for r in scope], [r["address"] for r in review])
        self.assertTrue(all(r["source_model_hashes"] and r["binary_window_witnesses"] for r in review))
        self.assertEqual(sum(r["disposition"] == "historical-source-evidence-verified" for r in review), 38)
