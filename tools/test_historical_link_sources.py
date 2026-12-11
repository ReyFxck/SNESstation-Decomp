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
        self.assertEqual(len(report['producers']), 46)
        self.assertEqual(report['bytes'], 86864)
        self.assertEqual(report['relocations'], 5978)
        self.assertEqual(report['historical_bytes'], 53176)
        self.assertEqual(report['mixed_bytes'], 2912)
        self.assertEqual(report['local_bytes'], 30776)
        self.assertEqual(report['local_c_cpp_bytes'], 24868)
        self.assertEqual(report['local_mnemonic_bytes'], 5908)
        from collections import Counter
        self.assertEqual(Counter(p['lineage'] for p in report['producers']),
                         {'historical-verified': 20, 'mixed-historical-local': 1,
                          'local-c-cpp': 21, 'local-hybrid': 2, 'local-mnemonic': 2})
        self.assertEqual(report['live_relocations'], 5964)
        self.assertEqual(report['fixed_hi16'], 14)
        self.assertEqual([p['tag'] for p in report['producers'] if p['lineage'] == 'mixed-historical-local'], ['s9x-set-c4'])
        self.assertFalse(report['whole_image_reverified'])
        for producer in report['producers']:
            self.assertEqual(historical.digest((historical.ROOT / producer['source']).read_bytes()),
                             producer['source_sha256'])
            if producer['archived_source'] is not None:
                self.assertEqual(historical.digest((historical.ROOT / producer['archived_source']).read_bytes()),
                                 producer['archived_source_sha256'])
            else:
                self.assertTrue(producer['lineage'].startswith('local-'))
                self.assertIsNone(producer['archived_source_sha256'])

    def test_link_slots_preserve_frozen_roster(self):
        direct = {r[0]: (r[2], r[4]) for r in gate.DIRECT_RECOVERED_SOURCE_SLICES}
        for tag, producer in historical.DIRECT.items():
            self.assertEqual(direct[tag], (producer.address, producer.size))
        retired = set(direct.values())
        for key, _, obj, _ in gate.DIRECT_ASSEMBLY_GROUPS:
            if key not in historical.GROUPS:
                continue
            spans = {(a, s) for _, a, s in gate.selected_symbol_spans(historical.windows(), obj)} - retired
            replaced = {(address, sum(part.size for part in parts))
                        for address, parts in historical.slot_members(historical.GROUPS[key]).items()}
            self.assertEqual(replaced, spans)

    def test_multipart_and_raw_listing_contract(self):
        slots = historical.slot_members(historical.PRODUCERS)
        play, spc = slots[0x177e6c]
        self.assertEqual(play.address + play.size, spc.address)
        self.assertEqual(play.size + spc.size, 28088)
        self.assertEqual(spc.relocations, 2409)
        self.assertEqual(spc.live_relocations, 2402)
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, 'partition gap or overlap'):
            historical.slot_members([play, replace(spc, address=spc.address+4)])
        makepath, = historical.EVIDENCE
        self.assertEqual(makepath.raw_listing, 'analysis/functions/path_config_00105750.asm')
        self.assertEqual(makepath.relocation_addends, ((600, (0x38, 0xff20)),))
        report = historical.contract()
        self.assertEqual(sum(p['lineage_proof']=='normalized-target' for p in report['producers']), 3)

    def test_drift_is_rejected(self):
        document = json.loads(historical.MANIFEST.read_text())
        document['producers'][0]['raw_sha256'] = '0' * 64
        with patch.object(historical, 'contract', return_value=document):
            with self.assertRaisesRegex(ValueError, 'contract drift'):
                historical.validate()
