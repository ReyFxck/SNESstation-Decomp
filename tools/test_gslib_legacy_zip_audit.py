import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("gslib_audit", Path(__file__).with_name("run-gslib-legacy-zip-audit.py"))
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


class GsLibLegacyZipAuditTests(unittest.TestCase):
    def test_missing_words_are_not_filled_without_explicit_ellipsis(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "listing.asm"
            path.write_text("  100: 01 02 03 04\n  108: 00 00 00 00\n ...\n  114: 01 02 03 04\n")
            words = gate.listing_words([path])
            self.assertNotIn(0x104, words)
            self.assertEqual(words[0x10c], bytes(4))
            self.assertEqual(words[0x110], bytes(4))

    def test_pinned_release_roster_and_headers(self):
        gate.verify_sources(gate.GS_SOURCE)
        self.assertEqual(len((gate.GS_SOURCE / "SOURCE.sha256").read_text().splitlines()), 50)
        for h in ("gsDefs.h", "gsDriver.h", "gsFont.h", "gsPipe.h", "hw.h"):
            self.assertEqual((gate.GS_SOURCE / "source" / h).read_bytes(),
                             (gate.GS / "lib/gslib051/include" / h).read_bytes())

    def test_complete_link_evidence_is_not_inflated(self):
        with gate.OUT.open() as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        linked = [r for r in rows if r["linked_listing_equal"] == "True"]
        self.assertEqual(len(linked), 67)
        self.assertEqual(len({r["address"] for r in linked}), 67)
        self.assertTrue(all(r["result"] == "MATCH" and r["differing_bytes"] == "0" for r in linked))
        self.assertEqual(sum(int(r["target_size"]) for r in linked), 11576)
        self.assertEqual(sum(r["linked_listing_equal"] == "INCOMPLETE" for r in rows), 8)

    def test_unmangled_c_symbols_are_preserved(self):
        self.assertEqual(gate.gslib_name("ClearVRcount", "ClearVRcount()"), "ClearVRcount")
        self.assertEqual(gate.gslib_name("_ZN6gsPipeC2ERKS_", "gsPipe::gsPipe(gsPipe const&)"), "gsPipe_copy_ctor_A")


if __name__ == "__main__":
    unittest.main()
