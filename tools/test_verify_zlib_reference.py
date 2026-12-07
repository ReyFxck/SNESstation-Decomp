import unittest

from verify_reference import UNPACKED_BASE
from verify_zlib_reference import RANGES, compare_extent


class ZlibReferenceTest(unittest.TestCase):
    def test_exact_match(self):
        compare_extent(b"abcdef", b"bcd", UNPACKED_BASE + 1, 3)

    def test_mismatch_reports_address(self):
        with self.assertRaisesRegex(ValueError, "first at 0x00100002"):
            compare_extent(b"abcdef", b"bXd", UNPACKED_BASE + 1, 3)

    def test_reject_truncated_output(self):
        with self.assertRaisesRegex(ValueError, "expected 3 bytes"):
            compare_extent(b"abcdef", b"bc", UNPACKED_BASE + 1, 3)

    def test_reject_out_of_range(self):
        for address in (UNPACKED_BASE - 1, UNPACKED_BASE + 5):
            with self.assertRaisesRegex(ValueError, "outside reference"):
                compare_extent(b"abcdef", b"bc", address, 2)

    def test_extents_do_not_overlap(self):
        spans = sorted((address, address + size) for _, _, address, size, _ in RANGES)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    def test_zlib_text_coverage_is_contiguous(self):
        spans = sorted((address, address + size) for _, _, address, size, kind in RANGES
                       if kind == "text")
        self.assertEqual(spans[0][0], 0x190700)
        self.assertEqual(spans[-1][1], 0x198C58)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertEqual(end, start)
