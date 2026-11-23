"""Targeted test for slope uncertainty (review C2). Stdlib unittest only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from collector import compute_slope  # noqa: E402


def series(values):
    return [{"startMonth": f"2026-{i+1:02d}", "popularity": v} for i, v in enumerate(values)]


class SlopeInterval(unittest.TestCase):
    def test_interval_is_centred_on_the_slope_and_nonzero_for_noisy_data(self):
        trend = compute_slope(series([10.0, 10.2, 9.8, 10.3, 10.1, 10.4]))
        self.assertIsNotNone(trend)
        assert trend is not None
        lo, hi = trend["slope_interval"]
        self.assertLess(lo, trend["slope"])
        self.assertGreater(hi, trend["slope"])
        self.assertAlmostEqual(lo, round(trend["slope"] - trend["slope_ci95"], 4), places=3)
        self.assertAlmostEqual(hi, round(trend["slope"] + trend["slope_ci95"], 4), places=3)
        self.assertIn("r_squared", trend)

    def test_flat_noisy_series_interval_includes_zero_even_if_fit_is_high(self):
        trend = compute_slope(series([10.0, 10.1, 9.9, 10.0, 10.1, 9.9]))
        self.assertIsNotNone(trend)
        assert trend is not None
        lo, hi = trend["slope_interval"]
        self.assertLessEqual(lo, 0.0)
        self.assertGreaterEqual(hi, 0.0)

    def test_exact_line_has_zero_width_interval(self):
        trend = compute_slope(series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0]))
        self.assertIsNotNone(trend)
        assert trend is not None
        self.assertEqual(trend["slope_se"], 0)
        self.assertEqual(trend["slope_ci95"], 0)
        self.assertEqual(trend["slope_interval"], [1.0, 1.0])

    def test_short_series_still_returns_none(self):
        self.assertIsNone(compute_slope(series([1.0, 2.0, 3.0])))


if __name__ == "__main__":
    unittest.main()
