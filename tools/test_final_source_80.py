import importlib.util
import unittest

import historical_sdd1_lineage as sdd
import historical_path_lineage as paths
import historical_pgen_loader as pgen
import source_provenance as gate

spec = importlib.util.spec_from_file_location("final80", gate.ROOT / "tools/audit-final-source-80.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class FinalSource80Tests(unittest.TestCase):
    def test_all_80_preserved_and_report_current(self):
        for path, content in audit.generate().items():
            self.assertEqual(path.read_text(), content)
        rows = gate.read(audit.REPORT)
        self.assertEqual(len(rows), 80)
        self.assertEqual(sum(int(r["size"]) for r in rows), 38028)
        self.assertEqual({r["address"] for r in rows if r["disposition"] == "historical-variant-verified"},
                         {"0x00105e48", "0x001059cc", "0x00105ae8", "0x00104e7c"})
        self.assertEqual({r["address"] for r in rows if "exact-mnemonic-retained" in r["disposition"]},
                         {"0x0010038c", "0x00176594"})

    def test_sdd1_original_comments_and_port_recipe(self):
        generated = sdd.regenerate()
        self.assertEqual(generated, sdd.OUTPUT.read_text())
        self.assertIn("12 bytes consisting of:", generated)
        self.assertIn("Snes9x - Portable Super Nintendo", generated)
        self.assertEqual(generated.count("fioLseek (fs"), 4)
        self.assertEqual(generated.count("fioRead (fs"), 2)
        self.assertNotIn("fopen (", generated)
        row = next(r for r in gate.read(gate.OUT) if r["address"] == "0x00105e48")
        self.assertEqual(row["source_status"], gate.ARCHIVED_VARIANT)

    def test_msdos_helpers_historical_variants(self):
        for path, content in paths.regenerate().items():
            self.assertEqual(path.read_text(), content)
            self.assertIn("Snes9x - Portable Super Nintendo", content)
        rows = {r["address"]: r for r in gate.read(gate.OUT)}
        for addr in ("0x001059cc", "0x00105ae8"):
            self.assertEqual(rows[addr]["source_status"], gate.ARCHIVED_VARIANT)

    def test_pgen_loader_lineage(self):
        pgen.verify_source()
        row = next(r for r in gate.read(gate.OUT) if r["address"] == "0x00104e7c")
        self.assertEqual(row["source_status"], gate.ARCHIVED_VARIANT)

    def test_archive_patch_rejects_ambiguous_context(self):
        with self.assertRaisesRegex(ValueError, "patch context drift"):
            sdd.once("old old", "old", "new")
