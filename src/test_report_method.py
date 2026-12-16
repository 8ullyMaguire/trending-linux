"""The generated report must carry its method and its opt-in caveat (review i39/i63)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from collector import format_markdown  # noqa: E402


class ReportMethod(unittest.TestCase):
    def test_header_names_method_interval_impact_and_limit(self):
        md = format_markdown([], 202611)
        for phrase in (
            "OLS regression over >=4 monthly pkgstats popularity points",
            "two-sided 95% confidence interval",
            "Impact = slope x current population when the 95% interval excludes zero",
            "pkgstats is opt-in",
            "not all Arch installs",
            "absence is not evidence of no use",
        ):
            self.assertIn(phrase, md)


if __name__ == "__main__":
    unittest.main()
