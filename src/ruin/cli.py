"""Command line interface: ``python -m ruin <command>``."""

from __future__ import annotations

import argparse
from math import log
from pathlib import Path
from typing import Optional, Sequence

import numpy as np

from . import __version__
from .charts import kelly_sweep, write_figures
from .engine import play_one, simulate
from .exact import GAMES, Table, halve_before_double, kelly_fraction, solve
from .stats import wilson_interval, z_score

NAMES = {"flat": "Flat", "martingale": "Martingale", "kelly": "Full Kelly",
         "kelly:0.5": "Half Kelly", "bold": "Bold play"}
BARS = "▁▂▃▄▅▆▇█"


def _table(args: argparse.Namespace) -> Table:
    win = args.win if args.win is not None else GAMES[args.game]
    if not 0 < win < 1:
        raise ValueError("--win must be between 0 and 1")
    if not 0 <= args.ruin < args.start < args.target:
        raise ValueError("need 0 <= ruin < start < target")
    return Table(win, args.start, args.target, args.ruin, args.bet)


def _describe(table: Table) -> str:
    return (f"Start with ${table.start:,}. Stop at ${table.target:,} or ${table.ruin:,}. "
            f"Win chance {table.win:.2%}, even money.")


def _name(strategy: str) -> str:
    if strategy in NAMES:
        return NAMES[strategy]
    return f"{float(strategy.partition(':')[2]):g}x Kelly"


def _report(args: argparse.Namespace) -> None:
    table = _table(args)
    results, seconds = simulate(args.strategies, table, args.paths, args.seed)
    print(f"\n{_describe(table)}\n{args.paths:,} gamblers per strategy, seed {args.seed}.\n")
    header = (f"{'strategy':<12}{'exact':>8}{'simulated (95% CI)':>27}{'z':>7}"
              f"{'avg bets':>10}{'typical worst drop':>20}")
    print(header)
    print("-" * len(header))
    for result in results:
        if result.unfinished == args.paths and result.mean_rounds == 0:
            print(f"{_name(result.strategy):<12}{'-':>8}{'no edge, so it never bets':>27}")
            continue
        exact, _ = solve(result.strategy, table)
        low, high = wilson_interval(result.target, args.paths)
        measured = f"{result.target / args.paths:.4f} [{low:.4f}, {high:.4f}]"
        z = z_score(result.target, args.paths, exact)
        print(f"{_name(result.strategy):<12}{exact:>8.4f}{measured:>27}{z:>+7.2f}"
              f"{result.mean_rounds:>10,.1f}{result.drawdown_quantile(0.5):>19}%")
    print("\nThe exact and simulated columns are the chance of reaching the target.")
    print(f"The C++ engine took {seconds:.2f}s. z is the gap between the two in standard errors.")


def _spark(money: np.ndarray, table: Table, width: int = 56) -> str:
    picks = money[np.linspace(0, len(money) - 1, min(width, len(money))).round().astype(int)]
    heights = (picks - table.ruin) / (table.target - table.ruin) * (len(BARS) - 1)
    return "".join(BARS[int(h)] for h in heights.round())


def _race(args: argparse.Namespace) -> None:
    table = _table(args)
    results, seed = play_one(args.strategies, table, args.seed)
    print(f"\n{_describe(table)}\nSame coin flips for everybody (seed {seed}).\n")
    for result in results:
        money, name = result.traces[0], _name(result.strategy)
        if len(money) == 1:
            print(f"{name:<12}never bets, because there is no edge\n")
            continue
        end = "reached the target" if result.target else "went broke"
        bets = len(money) - 1
        print(f"{name:<12}{_spark(money, table)}")
        print(f"{'':<12}{end} after {bets:,} {'bet' if bets == 1 else 'bets'}\n")


def _kelly(args: argparse.Namespace) -> None:
    win = args.win
    print(f"\nWin chance {win:.2%}, so full Kelly bets {kelly_fraction(win):.1%} of your money.\n")
    header = (f"{'x Kelly':>7}{'bet':>8}{'growth per 1,000 bets':>24}{'measured':>10}"
              f"{'halve first':>13}{'measured':>10}")
    print(header)
    print("-" * len(header))
    for row in kelly_sweep(win, args.paths, args.seed):
        print(f"{row.multiple:>7.2f}{row.share:>8.1%}{1000 * row.growth:>24.3f}"
              f"{1000 * row.measured_growth:>10.3f}"
              f"{halve_before_double(row.multiple):>13.1%}{row.measured_halving:>10.1%}")
    print("\nGrowth is in units of ln(money), so 0.693 means doubling.")
    print(f"'Halve first' is the chance of losing half before doubling. ln 2 = {log(2):.3f}.")


def _figures(args: argparse.Namespace) -> None:
    for path in write_figures(args.out, args.seed):
        print(f"wrote {path}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ruin", description="Gambler's ruin: four ways to bet, exact and simulated.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    table = argparse.ArgumentParser(add_help=False)
    table.add_argument("strategies", nargs="*", metavar="strategy",
                       help="flat, martingale, bold, kelly or kelly:0.5 (any multiple)")
    table.add_argument("--game", choices=GAMES, default="edge")
    table.add_argument("--win", type=float, help="use your own win chance instead of a game")
    table.add_argument("--start", type=int, default=1000)
    table.add_argument("--target", type=int, default=2000)
    table.add_argument("--ruin", type=int, default=0)
    table.add_argument("--bet", type=int, default=50)

    report = commands.add_parser("report", parents=[table], help="compare theory and simulation")
    report.add_argument("--paths", type=int, default=50_000)
    report.add_argument("--seed", type=int, default=2026)
    report.set_defaults(run=_report)

    race = commands.add_parser("race", parents=[table], help="one game each, with the same luck")
    race.add_argument("--seed", type=int, help="leave out for different luck every time")
    race.set_defaults(run=_race)

    kelly = commands.add_parser("kelly", help="what happens as you bet more and more of Kelly")
    kelly.add_argument("--win", type=float, default=0.52)
    kelly.add_argument("--paths", type=int, default=20_000)
    kelly.add_argument("--seed", type=int, default=2026)
    kelly.set_defaults(run=_kelly)

    figures = commands.add_parser("figures", help="regenerate the SVG charts")
    figures.add_argument("--out", type=Path, default=Path("docs/figures"))
    figures.add_argument("--seed", type=int, default=2026)
    figures.set_defaults(run=_figures)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if getattr(args, "strategies", None) == []:
        args.strategies = list(NAMES)
    try:
        args.run(args)
    except ValueError as error:
        parser.error(str(error))
    except KeyboardInterrupt:
        print()
    return 0
