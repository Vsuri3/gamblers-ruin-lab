"""SVG charts, drawn from scratch.

Every number here comes straight from the solver or the C++ engine, so running
``python -m ruin figures`` regenerates the README images.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import log
from pathlib import Path
from typing import List, Sequence, Tuple
from xml.sax.saxutils import escape

import numpy as np

from .engine import simulate
from .exact import Table, growth, halve_before_double, kelly_fraction, solve

SURFACE, INK, MUTED = "#ffffff", "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
# One colour per strategy in every chart, checked for the common kinds of colour blindness.
COLOURS = {"flat": "#257de0", "martingale": "#d2540a", "kelly": "#0f8a5f",
           "kelly:0.5": "#0f8a5f", "bold": "#8a1f6e"}
TITLES = {"flat": "Flat bets", "martingale": "Martingale", "kelly": "Full Kelly",
          "kelly:0.5": "Half Kelly", "bold": "Bold play"}

Point = Tuple[float, float]


class Canvas:
    """A minimal SVG builder: just the marks these charts need."""

    def __init__(self, width: int, height: int, title: str, subtitle: str) -> None:
        self.width, self.height, self.title = width, height, title
        self.parts: List[str] = []
        self.text(32, 40, title, size=19, weight=600)
        self.text(32, 63, subtitle, size=13, fill=MUTED)

    def text(self, x: float, y: float, body: str, size: int = 12, fill: str = INK,
             anchor: str = "start", weight: int = 400) -> None:
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(body)}</text>'
        )

    def line(self, a: Point, b: Point, stroke: str = GRID, width: float = 1,
             dash: str = "") -> None:
        dashed = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{stroke}" stroke-width="{width}"{dashed}/>'
        )

    def path(self, points: Sequence[Point], stroke: str, width: float = 2,
             opacity: float = 1) -> None:
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-opacity="{opacity}" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def area(self, points: Sequence[Point], fill: str, opacity: float) -> None:
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(f'<polygon points="{d}" fill="{fill}" fill-opacity="{opacity}"/>')

    def rect(self, x: float, y: float, w: float, h: float, fill: str, radius: int = 0) -> None:
        self.parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" rx="{radius}"/>'
        )

    def dot(self, x: float, y: float, fill: str) -> None:
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{fill}" '
            f'stroke="{SURFACE}" stroke-width="2"/>'
        )

    def render(self) -> str:
        body = "\n  ".join(self.parts)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'role="img" aria-label="{escape(self.title)}" '
            'font-family="system-ui, -apple-system, Segoe UI, sans-serif">\n'
            f'  <rect width="{self.width}" height="{self.height}" fill="{SURFACE}"/>\n'
            f"  {body}\n</svg>\n"
        )


def odds_chart(paths: int = 50_000, seed: int = 2026) -> str:
    """Chance of doubling up against the win chance. Every strategy crosses at the same point."""
    c = Canvas(860, 480, "In a fair game, every strategy has the same chance",
               "Chance of turning $1,000 into $2,000 before going broke. "
               f"Lines: exact. Dots: {paths:,} simulated gamblers.")
    left, right, top, bottom, low, high = 72, 700, 92, 416, 0.44, 0.56

    def x(p: float) -> float:
        return left + (right - left) * (p - low) / (high - low)

    def y(p: float) -> float:
        return bottom - (bottom - top) * p

    for tick in (0, 0.25, 0.5, 0.75, 1):
        c.line((left, y(tick)), (right, y(tick)), AXIS if tick == 0 else GRID)
        c.text(left - 10, y(tick) + 4, f"{tick:.0%}", fill=MUTED, anchor="end")
    for p in np.arange(0.44, 0.561, 0.02):
        c.text(x(p), bottom + 22, f"{p:.0%}", fill=MUTED, anchor="middle")
    c.text((left + right) / 2, bottom + 46, "Chance of winning each bet", fill=MUTED,
           anchor="middle")
    c.line((x(0.5), bottom), (x(0.5), top), MUTED, 1.5, "6 4")

    # Kelly only plays with an edge, so its line starts to the right of the middle.
    label_shift = {"kelly:0.5": -8, "flat": 12, "martingale": 5, "bold": 5}
    for strategy, shift in label_shift.items():
        begin = 0.505 if strategy.startswith("kelly") else low
        chances = np.linspace(begin, high, 49)
        c.path([(x(p), y(solve(strategy, Table(win=p))[0])) for p in chances],
               COLOURS[strategy])
        for p in (0.45, 0.47, 0.49, 0.51, 0.53, 0.55):
            if p < begin:
                continue
            (result,), _ = simulate([strategy], Table(win=p), paths, seed)
            c.dot(x(p), y(result.target / paths), COLOURS[strategy])
        c.text(right + 12, y(solve(strategy, Table(win=high))[0]) + shift, TITLES[strategy],
               size=14, weight=600)
    c.text(x(0.5) - 10, y(0.93), "Fair coin: 50%", size=14, weight=600, anchor="end")
    c.text(x(0.5) - 10, y(0.93) + 18, "whatever you do", fill=MUTED, anchor="end")
    return c.render()


def equity_chart(paths: int = 50_000, seed: int = 2026) -> str:
    """Money over time as a fan: the middle half, the middle 90% and a few real gamblers."""
    c = Canvas(860, 640, "Four ways to spend the same luck",
               "Money after each bet with a 52% win chance. Dark band: middle half of "
               f"{paths:,} gamblers. Light band: middle 90%.")
    strategies, every = ("flat", "martingale", "kelly", "kelly:0.5"), 10
    results, _ = simulate(strategies, Table(), paths, seed, every=every, traces=6)
    span = 600
    for i, result in enumerate(results):
        left, top = 72 + (i % 2) * 400, 116 + (i // 2) * 262
        width, height = 356, 180

        def x(bets: float) -> float:
            return left + width * bets / span

        def y(money: float) -> float:
            return top + height * (1 - money / 2000)

        colour = COLOURS[result.strategy]
        bands = result.bands[:, :span // every + 1]
        steps = [x(k * every) for k in range(bands.shape[1])]
        c.text(left, top - 12, TITLES[result.strategy], size=14, weight=600)
        c.text(left + width, top - 12, f"{result.target / paths:.1%} double up", size=13,
               fill=MUTED, anchor="end")
        for money in (0, 1000, 2000):
            c.line((left, y(money)), (left + width, y(money)), GRID if money else AXIS)
            if i % 2 == 0:
                c.text(left - 10, y(money) + 4, f"${money:,}", fill=MUTED, anchor="end")
        for low, high, opacity in ((0, 4, 0.13), (1, 3, 0.22)):
            edge = [(px, y(m)) for px, m in zip(steps, bands[high])]
            edge += [(px, y(m)) for px, m in zip(steps[::-1], bands[low][::-1])]
            c.area(edge, colour, opacity)
        for trace in result.traces:
            shown = trace[:span + 1]
            keep = np.arange(0, len(shown), 2 if len(shown) > 120 else 1)
            c.path([(x(k), y(shown[k])) for k in np.append(keep, len(shown) - 1)], colour, 0.9,
                   0.45)
        c.path([(px, y(m)) for px, m in zip(steps, bands[2])], colour, 2.5)
        for bets in range(0, span + 1, 200):
            c.text(x(bets), top + height + 18, str(bets), fill=MUTED, anchor="middle")
    c.text(430, 626, "Bets made. Thick line: the typical (median) gambler. "
           "Thin lines: the same six gamblers in every panel.", fill=MUTED, anchor="middle")
    return c.render()


def drawdown_chart(paths: int = 50_000, seed: int = 2026) -> str:
    """How far each gambler fell from their best moment, whether or not they won in the end."""
    c = Canvas(860, 600, "The ride is rougher than the result",
               "Worst fall from a peak during the game, as a share of that peak. "
               f"{paths:,} gamblers each, 52% win chance.")
    strategies = ("flat", "martingale", "kelly", "kelly:0.5")
    results, _ = simulate(strategies, Table(), paths, seed)
    left, right, height = 150, 690, 88
    shares = [np.append(r.drawdown[:100].reshape(20, 5).sum(axis=1), r.drawdown[100]) / paths
              for r in results]
    tallest = max(s.max() for s in shares)
    slot = (right - left) / 21
    for i, (result, share) in enumerate(zip(results, shares)):
        base, colour = 190 + i * 112, COLOURS[result.strategy]
        c.text(left - 14, base - 30, TITLES[result.strategy], size=14, weight=600, anchor="end")
        c.line((left, base), (right, base), AXIS)
        for b, value in enumerate(share):
            tall = height * value / tallest
            if tall > 0.4:
                c.rect(left + b * slot + 1, base - tall, slot - 2, tall, colour, 2)
        middle = result.drawdown_quantile(0.5)
        at = left + (middle / 5 + 0.1) * slot
        c.line((at, base), (at, base - height), INK, 1.5, "4 3")
        c.text(right + 16, base - 38, f"typical: {middle}%", size=14, weight=600)
        c.text(right + 16, base - 19, f"{share[-1]:.1%} lose it all", size=13, fill=MUTED)
    for tick in range(0, 101, 20):
        c.text(left + (tick / 5 + (0.5 if tick == 100 else 0)) * slot, 548, f"{tick}%",
               fill=MUTED, anchor="middle")
    c.text((left + right) / 2, 574, "Worst drawdown. Dashed line: half of the gamblers did worse.",
           fill=MUTED, anchor="middle")
    return c.render()


@dataclass(frozen=True)
class SweepRow:
    multiple: float
    share: float
    growth: float
    measured_growth: float
    measured_halving: float


def kelly_sweep(win: float = 0.52, paths: int = 20_000, seed: int = 2026,
                multiples: Sequence[float] = (0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 2.5, 3),
                ) -> List[SweepRow]:
    """Bet more and more of Kelly, and measure both the growth and the pain.

    Growth per bet comes from Wald's identity: the average total growth of ln(money) is the
    growth per bet times the average number of bets. The amounts are large so that rounding
    to whole dollars does not matter.
    """
    if kelly_fraction(win) <= 0:
        raise ValueError("Kelly needs an edge, so --win has to be above 0.5")
    if max(multiples) * kelly_fraction(win) >= 1:
        raise ValueError("--win is too high for this sweep, 3x Kelly would bet everything")
    names = [f"kelly:{m}" for m in multiples]
    table = Table(win=win, start=1_000_000, target=4_000_000, ruin=250_000, minimum=1)
    wide, _ = simulate(names, table, paths, seed)
    halving, _ = simulate(names, replace(table, target=2_000_000, ruin=500_000), paths, seed)
    rows = []
    for multiple, long, short in zip(multiples, wide, halving):
        share = multiple * kelly_fraction(win)
        total = log(4) * (long.target - long.ruin) / paths
        rows.append(SweepRow(multiple, share, growth(share, win), total / long.mean_rounds,
                             short.ruin / paths))
    return rows


def kelly_chart(paths: int = 50_000, seed: int = 2026) -> str:
    """Growth peaks at full Kelly while the risk only ever goes up."""
    win = 0.52
    rows = kelly_sweep(win, paths, seed)
    c = Canvas(860, 440, "Betting twice the Kelly amount wipes out your edge",
               f"52% win chance, so full Kelly bets 4%. Lines: theory. Dots: {paths:,} gamblers.")
    top, bottom, width = 128, 366, 330

    def panel(left: float, heading: str) -> None:
        c.text(left, top - 22, heading, size=14, weight=600)
        for m in range(4):
            c.text(left + width * m / 3, bottom + 22, f"{m}x", fill=MUTED, anchor="middle")
        c.text(left + width / 2, bottom + 46, "Bet size, in multiples of Kelly", fill=MUTED,
               anchor="middle")

    def growth_y(g: float) -> float:
        return bottom - (bottom - top) * (1000 * g + 3) / 4

    panel(80, "Growth of ln(money) per 1,000 bets")
    for tick in range(-3, 2):
        c.line((80, growth_y(tick / 1000)), (80 + width, growth_y(tick / 1000)),
               AXIS if tick == 0 else GRID)
        c.text(70, growth_y(tick / 1000) + 4, f"{tick:+d}" if tick else "0", fill=MUTED,
               anchor="end")
    curve = np.linspace(0, 3, 61)
    c.path([(80 + width * m / 3, growth_y(growth(m * 0.04, win))) for m in curve],
           COLOURS["kelly"])
    c.line((80 + width / 3, growth_y(0.0008)), (80 + width / 3, bottom), MUTED, 1.5, "6 4")
    c.text(80 + width / 3 - 8, bottom - 12, "full Kelly", fill=MUTED, anchor="end")

    def chance_y(p: float) -> float:
        return bottom - (bottom - top) * p / 0.8

    panel(490, "Chance of losing half before doubling")
    for tick in (0, 0.2, 0.4, 0.6, 0.8):
        c.line((490, chance_y(tick)), (490 + width, chance_y(tick)), GRID if tick else AXIS)
        c.text(480, chance_y(tick) + 4, f"{tick:.0%}", fill=MUTED, anchor="end")
    c.path([(490 + width * m / 3, chance_y(halve_before_double(m))) for m in curve[2:]],
           COLOURS["martingale"])
    for row in rows:
        c.dot(80 + width * row.multiple / 3, growth_y(row.measured_growth), COLOURS["kelly"])
        c.dot(490 + width * row.multiple / 3, chance_y(row.measured_halving),
              COLOURS["martingale"])
        if row.multiple in (0.5, 1, 2):
            c.text(490 + width * row.multiple / 3 + 10, chance_y(row.measured_halving) + 18,
                   f"{row.measured_halving:.0%}", size=13, weight=600)
    return c.render()


def write_figures(folder: Path, seed: int = 2026) -> List[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    figures = {"odds.svg": odds_chart(seed=seed), "equity.svg": equity_chart(seed=seed),
               "drawdown.svg": drawdown_chart(seed=seed), "kelly.svg": kelly_chart(seed=seed)}
    written = []
    for name, svg in figures.items():
        path = folder / name
        path.write_text(svg, encoding="utf-8")
        written.append(path)
    return written
