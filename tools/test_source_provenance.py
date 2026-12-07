import csv
import hashlib
import io
import unittest
from pathlib import Path
import source_provenance as gate

class SourceProvenanceTests(unittest.TestCase):
    def test_every_audited_address_is_unique_and_present(self):
        generated = gate.generate()
        rows = list(csv.DictReader(io.StringIO(generated[gate.OUT]), delimiter="\t"))
        expected = gate.read(gate.ROOT / "analysis/progress_targets.csv", ",")
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({r["address"] for r in rows}, {r["address"] for r in expected})
        self.assertTrue(all(r["source_status"] in gate.EVIDENCE_ORDER for r in rows))
        self.assertTrue(all(r["strongest_witnesses"] for r in rows if r["source_status"] != "review-needed"))

    def test_known_variants_not_pristine(self):
        rows = {r["address"]:r for r in csv.DictReader(io.StringIO(gate.generate()[gate.OUT]),delimiter="\t")}
        self.assertEqual(rows["0x001a0740"]["source_status"], "unchanged-upstream-linked")
        self.assertEqual(rows["0x001a8420"]["source_status"], "historical-variant-linked")
        self.assertEqual(rows["0x0018f010"]["source_status"], "unchanged-upstream-linked")
        self.assertEqual(rows["0x00193564"]["source_status"], "historical-variant-linked")

    def test_archive_hashes_and_pad_adaptation(self):
        gate.verify_archives()
        sdk = gate.REF / "ps2sdk-01d62501-runtime"
        mc = sdk / "ee/rpc/memorycard/src/libmc.c"
        pad = sdk / "ee/rpc/pad/src/libpad.c"
        self.assertEqual(gate.digest(mc), "b915d37eb9624421d41236331beea6935afa3530c05922ee8c129d22b55dff6a")
        self.assertEqual(gate.digest(pad), "4d714966fd10ffee85f0511305aa289152096bd782fa8d54c42dbc1471c44971")
        self.assertEqual(pad.read_bytes().replace(b"#define ROM_PADMAN 1", b"#define NEW_PADMAN 1",1),
                         (gate.ROOT / "matching/candidates/progress68/libpad-ps2lib-2004-newpadman.c.txt").read_bytes())
        script = gate.REF / "ps2toolchain-16a47184-recipe/toolchain.sh"
        self.assertEqual(gate.digest(script),"3962bf7c32209b84db543b59273dd46c78c49387397d88c625156aeba3a7b9ff")

    def test_generated_files_current(self):
        for path, text in gate.generate().items():
            self.assertEqual(path.read_text(), text)

if __name__ == "__main__":
    unittest.main()
