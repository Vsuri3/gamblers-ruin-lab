import unittest
from fractions import Fraction

from ruin import (Table, closed_form, growth, halve_before_double, kelly_fraction, next_bet,
                  solve, wilson_interval, z_score)

EVERY = ("flat", "martingale", "kelly", "kelly:0.5", "bold")


class Exact(unittest.TestCase):
    def test_flat_bets_match_the_textbook_formula(self):
        for win in (Fraction(18, 38), Fraction(1, 2), Fraction(13, 25)):
            with self.subTest(win=win):
                reach, _ = solve("flat", Table(win=float(win)))
                self.assertAlmostEqual(reach, float(closed_form(win, 20, 40)), places=10)

    def test_length_of_a_fair_game(self):
        """A fair walk takes (bets to ruin) x (bets to target) steps on average."""
        _, rounds = solve("flat", Table(win=0.5, start=600))
        self.assertAlmostEqual(rounds, 12 * 28, places=6)

    def test_no_system_beats_a_fair_game(self):
        for start in (300, 1000, 1450):
            for strategy in ("flat", "martingale", "bold"):
                with self.subTest(strategy=strategy, start=start):
                    reach, _ = solve(strategy, Table(win=0.5, start=start))
                    self.assertAlmostEqual(reach, start / 2000, places=10)

    def test_money_lost_is_edge_times_money_bet(self):
        """With flat $10 bets the average result must equal the edge x $10 x average bets."""
        table = Table(win=18 / 37, bet=10, start=200, target=400)
        reach, rounds = solve("flat", table)
        self.assertAlmostEqual(400 * reach - 200, 10 * rounds * (2 * table.win - 1), places=6)

    def test_bold_play(self):
        self.assertAlmostEqual(solve("bold", Table(win=18 / 38))[0], 18 / 38)
        # From $500 you must win twice in a row.
        self.assertAlmostEqual(solve("bold", Table(win=0.4, start=500))[0], 0.16)

    def test_bold_play_is_best_when_the_odds_are_bad(self):
        table = Table(win=18 / 38)
        best = solve("bold", table)[0]
        for strategy in ("flat", "martingale"):
            self.assertLess(solve(strategy, table)[0], best)

    def test_kelly(self):
        self.assertAlmostEqual(kelly_fraction(0.52), 0.04)
        self.assertEqual(kelly_fraction(0.4), 0)
        peak = growth(0.04, 0.52)
        self.assertGreater(peak, growth(0.039, 0.52))
        self.assertGreater(peak, growth(0.041, 0.52))
        self.assertLess(growth(0.08, 0.52), 0)
        self.assertAlmostEqual(halve_before_double(1), 1 / 3)
        self.assertAlmostEqual(halve_before_double(0.5), 1 / 9)
        self.assertAlmostEqual(halve_before_double(2), 1 / 2)

    def test_bets_never_pass_a_barrier(self):
        for win in (0.45, 0.52, 0.6):
            table = Table(win=win, ruin=100)
            for strategy in EVERY:
                for money in range(101, 2000, 7):
                    bet = next_bet(strategy, table, money, last_loss=400)
                    self.assertTrue(0 <= bet <= min(money - 100, 2000 - money))

    def test_unknown_strategy(self):
        with self.assertRaises(ValueError):
            next_bet("lucky", Table(), 1000)

    def test_statistics(self):
        low, high = wilson_interval(0, 1000)
        self.assertEqual(low, 0)
        self.assertTrue(0 < high < 0.01)
        self.assertAlmostEqual(z_score(520, 1000, 0.5), 1.2649, places=4)
        self.assertEqual(z_score(0, 100, 0), 0)


if __name__ == "__main__":
    unittest.main()
