"""Public contract for the optional 2003 compiler experiment."""
import importlib.util
import json
from pathlib import Path
import unittest


class ArchivedCompilerProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("probe-archived-ee-030926.py")
        spec=importlib.util.spec_from_file_location("archived_ee_030926_probe",path)
        cls.gate=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def test_source_and_target_hashes_remain_pinned(self):
        gate=self.gate
        report=json.loads(gate.REPORT.read_text())
        self.assertEqual(report["archive_sha256"],gate.ARCHIVE_SHA)
        self.assertEqual(gate.digest(gate.ARCHIVE.read_bytes()),gate.ARCHIVE_SHA)
        self.assertEqual(len(report["results"]),len(gate.CANDIDATES))
        for (name,mod,_,group,_),row in zip(gate.CANDIDATES,report["results"]):
            with self.subTest(name=name):
                self.assertEqual(name,row["name"])
                self.assertEqual(row["source_sha256"],gate.digest((gate.ROOT/mod.SOURCE).read_bytes()))
                target=gate.target_span(mod.BASE,group)
                self.assertEqual(len(target),row["target_bytes"])
                self.assertEqual(gate.digest(target),row["target_sha256"])
                self.assertFalse(row["exact"])
                self.assertNotEqual(row["candidate_bytes"],row["target_bytes"])
