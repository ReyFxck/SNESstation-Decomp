import importlib.util
from pathlib import Path
import unittest


class SounduxScheduleProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "schedule_probe", Path(__file__).with_name("probe-soundux-samples-schedule.py"))
        cls.probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.probe)

    def test_variant_suites_have_complete_unique_rosters(self):
        for name, count in (("basic",192),("volatile",552),("barrier",504),("combined",630)):
            with self.subTest(suite=name):
                variants = list(self.probe.expressions() if name=="basic" else self.probe.extended_expressions(name))
                self.assertEqual(len(variants), count)
                self.assertEqual(len(set(variants)), count)
