"""Exact answers, with no random numbers anywhere.

Money is whole dollars and every bet is decided by the money in hand (plus the last bet, for
Martingale), so each strategy is a Markov chain with a finite list of states. The chance of
reaching the target and the average length of a game are then two sets of linear equations.

The betting rules are written out again here instead of being shared with the C++ engine, so
a mistake in either one shows up as a disagreement.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, log, log1p
from typing import Tuple

import numpy as np

GAMES = {"edge": 0.52, "fair": 0.5, "european": 18 / 37, "american": 18 / 38}

MAX_STATES = 12_000


@dataclass(frozen=True)
class Table:
    win: float = 0.52
    start: int = 1000
    target: int = 2000
    ruin: int = 0
    bet: int = 50
    minimum: int = 10


def kelly_fraction(win: float) -> float:
    """The share of your money that grows it fastest at even money: p - q."""
    return max(0.0, 2 * win - 1)


def _millionths(strategy: str, win: float) -> int:
    multiple = float(strategy.partition(":")[2] or 1)
    return int(np.floor(multiple * (2 * win - 1) * 1e6 + 0.5))


def next_bet(strategy: str, table: Table, money: int, last_loss: int = 0) -> int:
    """The bet a strategy makes. ``last_loss`` is the bet just lost, or 0 after a win."""
    if strategy == "flat":
        wish = table.bet
    elif strategy == "martingale":
        wish = 2 * last_loss or table.bet
    elif strategy == "bold":
        wish = money
    elif strategy.partition(":")[0] == "kelly":
        share = _millionths(strategy, table.win)
        wish = max(table.minimum, (share * money + 500_000) // 1_000_000) if share > 0 else 0
    else:
        raise ValueError(f"unknown strategy {strategy!r}")
    return min(wish, money - table.ruin, table.target - money)


def solve(strategy: str, table: Table) -> Tuple[float, float]:
    """Chance of reaching the target before ruin, and the average number of bets."""
    first = (table.start, 0)
    if next_bet(strategy, table, *first) <= 0:
        return 0.0, 0.0  # Kelly refuses to play without an edge

    # Walk through every state the game can get to and number them as they turn up.
    number, queue, moves = {first: 0}, [first], []
    for money, last_loss in queue:
        bet = next_bet(strategy, table, money, last_loss)
        won = (money + bet, 0)
        lost = (money - bet, bet if strategy == "martingale" else 0)
        for state in (won, lost):
            if table.ruin < state[0] < table.target and state not in number:
                number[state] = len(queue)
                queue.append(state)
        moves.append((won, lost))
        if len(queue) > MAX_STATES:
            raise ValueError("too many states to solve exactly, try smaller amounts of money")

    # value = P(win) * value after a win + P(loss) * value after a loss
    size = len(queue)
    matrix, reach = np.eye(size), np.zeros(size)
    for row, (won, lost) in enumerate(moves):
        for state, chance in ((won, table.win), (lost, 1 - table.win)):
            if state in number:
                matrix[row, number[state]] -= chance
            elif state[0] >= table.target:
                reach[row] += chance
    target, rounds = np.linalg.solve(matrix, np.column_stack([reach, np.ones(size)]))[0]
    return float(target), float(rounds)


def closed_form(win, below: int, total: int):
    """The textbook answer for flat bets, ``below`` bets above ruin with ``total`` to cross."""
    if 2 * win == 1:
        return type(win)(below) / total
    ratio = (1 - win) / win
    return (1 - ratio ** below) / (1 - ratio ** total)


def growth(share: float, win: float) -> float:
    """Average growth of ln(money) per bet when you always stake this share of it."""
    return win * log1p(share) + (1 - win) * log1p(-share)


def halve_before_double(multiple: float) -> float:
    """Chance of losing half before doubling with this multiple of Kelly, for small bets."""
    theta = 2 / multiple - 1
    if abs(theta) < 1e-9:
        return 0.5
    return 1 - (1 - exp(-theta * log(2))) / (1 - exp(-theta * log(4)))
