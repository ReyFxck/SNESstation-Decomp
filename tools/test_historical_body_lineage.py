import unittest
import hashlib

import historical_c4_lineage as c4
import historical_sound_snapshot_lineage as audio
import source_provenance as gate
from preserved_snes9x import preserved_source


class HistoricalBodyLineageTests(unittest.TestCase):
    def test_c4_bodies_round_trip_and_reject_changes(self):
        upstream = preserved_source("c4emu.cpp").decode("latin-1")
        for stem, name, *_ in c4.TASKS:
            local = (c4.ROOT / f"src/ps2/reconstructed_reference/frontend_c4{stem}.cpp").read_text()
            self.assertEqual(c4.regenerate(stem, name, upstream, local), local)
            content = c4.body(local, name)
            changed = local.replace(content, content.replace("{", "{ /* changed */", 1), 1)
            with self.assertRaisesRegex(ValueError, "body or comments differ"):
                c4.regenerate(stem, name, upstream, changed)

    def test_audio_and_snapshot_round_trip_and_reject_changes(self):
        for stem, name in (("soundux_mix", "MixStereo"), ("soundux_play", "S9xPlaySample"),
                           ("snapshot_zsnes", "S9xUnfreezeZSNES")):
            local = (audio.ROOT / f"src/snes9x/historical_reference/{stem}_ps2.cpp").read_text()
            self.assertEqual(audio.regenerate(stem, local), local)
            content = audio.body(local, name)
            changed = local.replace(content, content.replace("{", "{ /* changed */", 1), 1)
            with self.assertRaisesRegex(ValueError, "body or comment drift"):
                audio.regenerate(stem, changed)

    def test_promoted_partitions_and_mixed_partition(self):
        historical = {r["address"]: r for r in gate.read(gate.ROOT / "analysis/functions/archived_final_frontier_audit.tsv")}
        local = {r["address"]: r for r in gate.read(gate.ROOT / "analysis/functions/reconstructed_frontier_audit.tsv")}
        inventory = {r["address"]: r for r in gate.read(gate.OUT)}
        for address, source in (
            (0x10c340, "frontend_c4conv.cpp"), (0x10c6f8, "frontend_c4scale.cpp"),
            (0x10cfa4, "frontend_c4transform.cpp"), (0x1728d4, "snapshot_zsnes_ps2.cpp"),
            (0x175300, "soundux_mix_ps2.cpp"), (0x175cb4, "soundux_mix_ps2.cpp"),
            (0x177e6c, "soundux_play_ps2.cpp"),
        ):
            key = f"0x{address:08x}"
            self.assertEqual(inventory[key]["source_status"], gate.ARCHIVED_VARIANT)
            self.assertTrue(local[key]["source"].endswith(source))
            self.assertEqual(historical[key]["raw_sha256"], local[key]["raw_sha256"])
            self.assertEqual(historical[key]["size"], local[key]["size"])
            self.assertEqual(historical[key]["implementation_sha256"],
                             hashlib.sha256((gate.ROOT / local[key]["source"]).read_bytes()).hexdigest())
        self.assertIn("SPC700.CPP", historical["0x00177e6c"]["witness"])
        self.assertNotIn("0x0010d7dc", historical)
        self.assertEqual(inventory["0x0010d7dc"]["source_status"], gate.RECONSTRUCTED_VERIFIED)
