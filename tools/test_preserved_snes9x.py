import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import preserved_snes9x as preserved


class PreservedSnes9xTests(unittest.TestCase):
    def test_all_source_copies_and_layout_match_original_bytes(self):
        self.assertEqual(len(preserved.UNITS), 39)
        self.assertEqual(len(preserved.HEADERS), 41)
        self.assertEqual(len(set(preserved.FILES)), 80)
        self.assertEqual(set(preserved.HEADERS),
                         {p.name for p in preserved.CORE.iterdir()
                          if p.suffix.lower() == ".h"})
        with tempfile.TemporaryDirectory() as tmp:
            layout = Path(tmp) / "layout"
            preserved.stage_layout(preserved.CORE, layout)
            originals = {p.relative_to(preserved.CORE): p.read_bytes()
                         for p in preserved.CORE.rglob("*") if p.is_file()}
            staged = {p.relative_to(layout): p.read_bytes()
                      for p in layout.rglob("*") if p.is_file()}
            self.assertEqual(staged, originals)

    def test_changed_src_fails_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copytree(preserved.PRESERVED, tmp / "src")
            p = tmp / "src" / "CPU.CPP"
            p.write_bytes(p.read_bytes() + b"\n// changed\n")
            with patch.object(preserved, "PRESERVED", tmp / "src"):
                with self.assertRaisesRegex(ValueError, "preserved source differs"):
                    preserved.stage_layout(preserved.CORE, tmp / "layout")
            self.assertFalse((tmp / "layout").exists())

    def test_changed_extracted_archive_fails_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copytree(preserved.CORE, tmp / "archive")
            p = tmp / "archive" / "CPU.CPP"
            p.write_bytes(p.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "extracted historical archive differs"):
                preserved.stage_layout(tmp / "archive", tmp / "layout")
            self.assertFalse((tmp / "layout").exists())

    def test_changed_src_header_fails_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copytree(preserved.PRESERVED, tmp / "src")
            p = tmp / "src" / "getset.h"
            p.write_bytes(p.read_bytes() + b"\n// changed\n")
            with patch.object(preserved, "PRESERVED", tmp / "src"):
                with self.assertRaisesRegex(ValueError, "preserved source differs"):
                    preserved.stage_layout(preserved.CORE, tmp / "layout")
            self.assertFalse((tmp / "layout").exists())

    def test_pristine_stage_keeps_extracted_bytes_and_rejects_reference_path(self):
        with self.assertRaisesRegex(ValueError, "extracted build directory"):
            preserved.stage_pristine(preserved.CORE)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            layout = root / "build" / "extraction"
            shutil.copytree(preserved.CORE, layout)
            with patch.object(preserved, "ROOT", root):
                before = {p.relative_to(layout): p.read_bytes()
                          for p in layout.rglob("*") if p.is_file()}
                preserved.stage_pristine(layout)
                after = {p.relative_to(layout): p.read_bytes()
                         for p in layout.rglob("*") if p.is_file()}
                self.assertEqual(before, after)
