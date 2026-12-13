from statistics import fmean
import unittest

from wikinav.budgets import TABLE, load_runs, sustained


class BudgetTests(unittest.TestCase):
    def test_later_dip_invalidates_first_crossing(self):
        self.assertEqual(sustained({2: .89, 3: .90, 1: .91}, .90), 3)
        self.assertIsNone(sustained({1: .90, 2: .88}, .90))

    def test_frontier_thresholds(self):
        series = load_runs(TABLE, "2026-07", "closed")
        for name, values in {"train_popularity": (75000, 100000, 250000),
                             "observed_inlinks": (175000, 200000, 250000),
                             "bfs": (275000, 300000, 325000),
                             "random_frontier": (375000, 400000, 425000)}.items():
            means = {k: fmean(v.values()) for k, v in series[name].items()}
            minima = {k: min(v.values()) for k, v in series[name].items()}
            self.assertEqual((sustained(means, .90), sustained(minima, .90),
                              sustained(means, .95)), values)

    def test_direct_selection_requires_open_destinations(self):
        for mode, ratio in [("closed", .8114), ("open", .9668)]:
            scores = load_runs(TABLE, "2026-07", mode)["direct_out"][42238]
            self.assertAlmostEqual(fmean(scores.values()), ratio, places=4)
