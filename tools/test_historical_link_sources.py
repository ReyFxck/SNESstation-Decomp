"""Public contract tests for the historical final-link replacement path."""
import json
import unittest
from unittest.mock import patch

import code_windows as gate
import historical_link_sources as historical


class HistoricalLinkSourcesTests(unittest.TestCase):
    def test_manifest_pins_archived_and_target_sources(self):
        historical.validate()
        report = historical.contract()
        self.assertEqual(len(report['producers']), 8)
        self.assertEqual(report['bytes'], 13592)
        self.assertEqual(report['relocations'], 428)
        self.assertFalse(report['whole_image_reverified'])
        for producer in report['producers']:
            self.assertEqual(historical.digest((historical.ROOT / producer['source']).read_bytes()),
                             producer['source_sha256'])
            self.assertEqual(historical.digest((historical.ROOT / producer['archived_source']).read_bytes()),
                             producer['archived_source_sha256'])

    def test_link_slots_preserve_frozen_roster(self):
        direct = {r[0]: (r[2], r[4]) for r in gate.DIRECT_RECOVERED_SOURCE_SLICES}
        for tag, producer in historical.DIRECT.items():
            self.assertEqual(direct[tag], (producer.address, producer.size))
        retired = set(direct.values())
        for key, _, obj, _ in gate.DIRECT_ASSEMBLY_GROUPS:
            if key not in historical.GROUPS:
                continue
            spans = {(a, s) for _, a, s in gate.selected_symbol_spans(historical.windows(), obj)} - retired
            for producer in historical.GROUPS[key]:
                self.assertIn((producer.address, producer.size), spans)

    def test_drift_is_rejected(self):
        document = json.loads(historical.MANIFEST.read_text())
        document['producers'][0]['raw_sha256'] = '0' * 64
        with patch.object(historical, 'contract', return_value=document):
            with self.assertRaisesRegex(ValueError, 'contract drift'):
                historical.validate()
