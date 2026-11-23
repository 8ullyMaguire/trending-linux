"""Targeted test for dated report snapshots (review C6). Stdlib unittest only."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from collector import dated_snapshot_path, write_report  # noqa: E402


class SnapshotHistory(unittest.TestCase):
    def test_path_is_dated_and_not_the_live_report(self):
        path = dated_snapshot_path("out", 202611)
        self.assertEqual(os.path.normpath(path), os.path.normpath("out/snapshots/TRENDING-2026-11.md"))
        self.assertNotEqual(os.path.basename(path), "TRENDING.md")

    def test_write_report_keeps_live_and_snapshot_identical(self):
        with tempfile.TemporaryDirectory() as out:
            live, snap = write_report("# report\n", out, 202611)
            self.assertEqual(Path(live).read_text(), "# report\n")
            self.assertEqual(Path(snap).read_text(), "# report\n")
            self.assertNotEqual(live, snap)

    def test_same_month_overwrites_its_own_snapshot_not_another_month(self):
        with tempfile.TemporaryDirectory() as out:
            _, first = write_report("# one\n", out, 202611)
            _, second = write_report("# two\n", out, 202612)
            self.assertNotEqual(first, second)
            write_report("# three\n", out, 202611)
            self.assertEqual(Path(first).read_text(), "# three\n")
            self.assertEqual(Path(second).read_text(), "# two\n")


if __name__ == "__main__":
    unittest.main()
