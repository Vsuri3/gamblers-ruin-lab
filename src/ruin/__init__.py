"""Gambler's ruin and bankroll sizing: solved exactly in Python, simulated in C++."""

from .engine import Result, simulate
from .exact import (GAMES, Table, closed_form, growth, halve_before_double, kelly_fraction,
                    next_bet, solve)
from .stats import wilson_interval, z_score

__version__ = "1.0.0"

__all__ = ["GAMES", "Result", "Table", "closed_form", "growth", "halve_before_double",
           "kelly_fraction", "next_bet", "simulate", "solve", "wilson_interval", "z_score"]
