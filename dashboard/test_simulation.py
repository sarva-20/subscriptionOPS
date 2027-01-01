"""Tests for dashboard what-if calculations."""

import unittest

from dashboard.simulation import simulate_scenario


class SimulateScenarioTests(unittest.TestCase):
    def test_no_changes_match_baseline_projection(self):
        result = simulate_scenario(1000, 10, 0, 0)

        self.assertEqual(result.baseline_mrr, 900)
        self.assertEqual(result.projected_mrr, 900)
        self.assertEqual(result.mrr_change, 0)

    def test_price_and_churn_changes_are_applied_to_projection(self):
        result = simulate_scenario(1000, 10, 10, 20)

        self.assertAlmostEqual(result.projected_churn_rate_pct, 8)
        self.assertAlmostEqual(result.projected_mrr, 1012)
        self.assertAlmostEqual(result.mrr_change, 112)

    def test_rejects_out_of_range_scenario_inputs(self):
        with self.assertRaises(ValueError):
            simulate_scenario(1000, 101, 0, 0)


if __name__ == "__main__":
    unittest.main()
