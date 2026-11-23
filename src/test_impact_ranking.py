"""Targeted test for impact ranking (review C3). Stdlib unittest only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from collector import impact_score, sort_by_impact  # noqa: E402


def entry(name, slope, ci, last_pop):
    return {
        "package": name,
        "slope": slope,
        "slope_ci95": ci,
        "slope_interval": [slope - ci, slope + ci],
        "last_pop": last_pop,
    }


class ImpactRanking(unittest.TestCase):
    def test_tiny_package_does_not_outrank_a_widely_used_one(self):
        tiny = entry("mangowc", 0.0083, 0.001, 0.06)
        big = entry("hyprland", 0.5, 0.08, 8.0)
        ranked = sort_by_impact([tiny, big])
        self.assertEqual(ranked[0]["package"], "hyprland")
        self.assertGreater(impact_score(big), impact_score(tiny))

    def test_insignificant_growth_sorts_below_significant_growth(self):
        noisy = entry("noisy", 0.05, 0.1, 50.0)
        solid = entry("solid", 0.02, 0.005, 1.0)
        self.assertEqual(impact_score(noisy), 0.0)
        self.assertEqual(sort_by_impact([noisy, solid])[0]["package"], "solid")

    def test_significant_decline_sorts_below_growth(self):
        decline = entry("falling", -0.12, 0.03, 10.14)
        growth = entry("rising", 0.01, 0.002, 0.5)
        self.assertLess(impact_score(decline), 0.0)
        self.assertEqual(sort_by_impact([decline, growth])[0]["package"], "rising")

    def test_ties_break_on_name(self):
        a = entry("aaa", 0.1, 0.01, 1.0)
        b = entry("bbb", 0.1, 0.01, 1.0)
        self.assertEqual([r["package"] for r in sort_by_impact([b, a])], ["aaa", "bbb"])


if __name__ == "__main__":
    unittest.main()
