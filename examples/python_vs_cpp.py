"""Time the C++ engine against the same experiment in plain Python.

Run from the project root:  PYTHONPATH=src .venv/bin/python examples/python_vs_cpp.py
"""

from random import Random
from time import perf_counter

from ruin import Table, next_bet, simulate, solve

STRATEGY, TABLE = "kelly", Table()


def in_python(paths):
    rng, reached, bets = Random(2026), 0, 0
    for _ in range(paths):
        money, last_loss = TABLE.start, 0
        while TABLE.ruin < money < TABLE.target:
            bet = next_bet(STRATEGY, TABLE, money, last_loss)
            won = rng.random() < TABLE.win
            money += bet if won else -bet
            last_loss = 0 if won else bet
            bets += 1
        reached += money >= TABLE.target
    return reached / paths, bets


if __name__ == "__main__":
    print(f"Chance that full Kelly reaches the target. Exact: {solve(STRATEGY, TABLE)[0]:.4f}\n")
    started = perf_counter()
    reached, bets = in_python(1_000)
    slow = bets / (perf_counter() - started)
    print(f"{'Python':<16}{reached:.4f}   {slow / 1e6:>8.1f} million bets per second")
    for threads, label in ((1, "C++, one core"), (0, "C++, all cores")):
        (result,), seconds = simulate([STRATEGY], TABLE, paths=200_000, threads=threads)
        fast = result.mean_rounds * result.paths / seconds
        print(f"{label:<16}{result.target / result.paths:.4f}   {fast / 1e6:>8.1f} million bets "
              f"per second ({fast / slow:,.0f}x)")
