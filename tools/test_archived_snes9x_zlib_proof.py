import collections
import csv
import json
import runpy
import unittest

import source_provenance as gate
from preserved_snes9x import preserved_source


class ArchivedSourceProofTests(unittest.TestCase):
    def test_preserved_source_round_trips_to_archive(self):
        runner = runpy.run_path(str(gate.ROOT / "tools/run-archived-snes9x-proof.py"))
        units = runner["UNITS"]
        self.assertEqual(len(units), 38)
        for unit in units:
            with self.subTest(unit=unit):
                self.assertEqual(preserved_source(unit),
                                 (runner["CORE"] / unit).read_bytes())
        rows = gate.read(gate.ROOT / "analysis/functions/archived_snes9x_source_audit.tsv")
        self.assertTrue(all((gate.ROOT / row["source"]).name in units for row in rows))

    def test_snes9x_witnesses_are_frozen_and_address_keyed(self):
        rows = gate.read(gate.ROOT / "analysis/functions/archived_snes9x_source_audit.tsv")
        self.assertEqual(len(rows), 258)
        frozen = {r["address"]: r for r in json.loads(
            (gate.ROOT / "analysis/link_identity/code_windows.json").read_text()
        )["result"]["selected_sources"]}
        ledgers = {}
        for row in rows:
            if row["witness_proof"] == "frozen-code-window":
                old = frozen[int(row["address"], 16)]
                self.assertEqual(old["raw_sha256"], row["historical_raw_sha256"])
                self.assertEqual(old["symbol"], row["symbol"])
                self.assertEqual(str(old["size"]), row["size"])
                self.assertEqual(row["witness_linked_sha256"], "")
            else:
                path = row["witness"]
                if path not in ledgers:
                    ledgers[path] = gate.read(gate.ROOT / path)
                self.assertTrue(any(
                    old["address"] == row["address"] and old["size"] == row["size"]
                    and row["symbol"] in (old.get("symbol"), old.get("historical_symbol"), old.get("reference_symbol"))
                    and (old.get("historical_raw_sha256") or old.get("raw_sha256")) == row["historical_raw_sha256"]
                    and (old.get("target_sha256") or old.get("linked_sha256")) == row["witness_linked_sha256"]
                    and old["proof_level"] == row["witness_proof"]
                    for old in ledgers[path]))
            self.assertEqual(gate.digest(gate.ROOT / row["source"]), row["source_sha256"])

    def test_proof_categories_are_separate(self):
        rows = gate.read(gate.ROOT / "analysis/functions/archived_zlib_source_audit.tsv")
        self.assertEqual(collections.Counter(r["proof"] for r in rows), {
            "complete-linked-extent": 22, "frozen-object-and-listing": 48,
        })
        for row in rows:
            self.assertEqual(gate.digest(gate.ROOT / row["source"]), row["source_sha256"])
        inventory = gate.read(gate.OUT)
        counts = collections.Counter(r["source_status"] for r in inventory)
        self.assertEqual(counts["unchanged-upstream-linked"], 211)
        self.assertGreaterEqual(counts[gate.ARCHIVED_LINKED], 230)
        self.assertGreaterEqual(counts[gate.ARCHIVED_FROZEN], 76)
        self.assertEqual(sum(counts.values()), 1041)
