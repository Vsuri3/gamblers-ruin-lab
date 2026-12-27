import unittest
from xml.etree import ElementTree

import numpy as np

from ruin import (GAMES, Table, growth, halve_before_double, next_bet, simulate, solve, z_score)
from ruin.charts import drawdown_chart, equity_chart, kelly_chart, kelly_sweep, odds_chart

EVERY = ["flat", "martingale", "kelly", "kelly:0.5", "bold"]


class Simulation(unittest.TestCase):
    def test_engine_agrees_with_theory(self):
        """Within 4 standard errors. The seed is fixed, so it is never flaky."""
        tables = [Table(win=win) for win in GAMES.values()] + [Table(ruin=500), Table(start=300)]
        for table in tables:
            for result in simulate(EVERY, table)[0]:
                with self.subTest(strategy=result.strategy, table=table):
                    reach, rounds = solve(result.strategy, table)
                    self.assertLess(abs(z_score(result.target, result.paths, reach)), 4)
                    error = result.sd_rounds / np.sqrt(result.paths)
                    self.assertLessEqual(abs(result.mean_rounds - rounds), 4 * error + 1e-9)

    def test_both_languages_bet_the_same(self):
        """Replay C++ games in Python and check every single bet."""
        table = Table(start=900, ruin=50)
        for result in simulate(EVERY, table, paths=300, traces=300)[0]:
            for money in result.traces:
                last_loss = 0
                for before, after in zip(money[:-1].tolist(), money[1:].tolist()):
                    bet = next_bet(result.strategy, table, before, last_loss)
                    self.assertEqual(abs(after - before), bet)
                    last_loss = bet if after < before and result.strategy == "martingale" else 0
                self.assertIn(money[-1], (50, 2000))

    def test_everybody_gets_the_same_luck(self):
        flat, kelly = simulate(["flat", "kelly"], paths=50, traces=50)[0]
        for a, b in zip(flat.traces, kelly.traces):
            both = min(len(a), len(b)) - 1
            wins_a, wins_b = np.diff(a)[:both] > 0, np.diff(b)[:both] > 0
            self.assertTrue(np.array_equal(wins_a, wins_b))

    def test_threads_and_seeds(self):
        def fingerprint(**options):
            result = simulate(["flat"], paths=3000, **options)[0][0]
            return result.target, result.mean_rounds, result.drawdown.tolist()

        self.assertEqual(fingerprint(threads=1), fingerprint(threads=5))
        self.assertNotEqual(fingerprint(seed=1), fingerprint(seed=2))

    def test_kelly_sweep_matches_theory(self):
        for row in kelly_sweep(paths=100_000, multiples=(0.5, 1, 2, 3)):
            with self.subTest(multiple=row.multiple):
                self.assertAlmostEqual(1000 * row.measured_growth, 1000 * growth(row.share, 0.52),
                                       delta=0.08)
                self.assertAlmostEqual(row.measured_halving, halve_before_double(row.multiple),
                                       delta=0.01)

    def test_every_gambler_is_counted(self):
        for result in simulate(EVERY, paths=4000, every=5)[0]:
            self.assertEqual(result.target + result.ruin + result.unfinished, 4000)
            self.assertEqual(result.drawdown.sum(), 4000)
            self.assertTrue(np.all(np.diff(result.bands, axis=0) >= 0))
            # Going broke means losing 100% of the peak.
            self.assertEqual(result.drawdown[100], result.ruin)

    def test_engine_rejects_bad_input(self):
        for options in ({"strategies": ["lucky"]}, {"strategies": ["kelly:-1"]},
                        {"strategies": ["flat"], "table": Table(win=1.5)},
                        {"strategies": ["flat"], "table": Table(start=5000)}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                simulate(**options)

    def test_charts_are_valid_svg(self):
        for draw in (odds_chart, equity_chart, drawdown_chart, kelly_chart):
            with self.subTest(chart=draw.__name__):
                ElementTree.fromstring(draw(paths=500))


if __name__ == "__main__":
    unittest.main()
