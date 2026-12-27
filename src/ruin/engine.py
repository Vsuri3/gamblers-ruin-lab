"""Runs the C++ engine and turns what it prints into Python objects."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .exact import Table

BINARY = Path(__file__).resolve().parents[2] / "build" / "ruin"


@dataclass(frozen=True)
class Result:
    strategy: str
    paths: int
    target: int            # how many reached the target
    ruin: int              # how many went broke
    unfinished: int        # how many never got there (or never sat down)
    mean_rounds: float
    sd_rounds: float
    rounds: Tuple[int, ...]    # 5, 25, 50, 75 and 95% points of the length of a game
    drawdown: np.ndarray       # gamblers by worst drawdown, in 1% steps
    bands: np.ndarray          # the same five points of money, at every snapshot
    traces: List[np.ndarray]   # full histories of the first few gamblers

    def drawdown_quantile(self, q: float) -> int:
        """Worst drawdown in percent that a share ``q`` of gamblers stayed at or under."""
        return int(np.searchsorted(np.cumsum(self.drawdown), q * self.paths))


def simulate(strategies: Sequence[str], table: Table = Table(), paths: int = 50_000,
             seed: int = 2026, threads: int = 0, every: int = 0, traces: int = 0,
             max_rounds: int = 1_000_000) -> Tuple[List[Result], float]:
    """Play every strategy with the same coin flips. Returns the results and seconds taken."""
    if not BINARY.exists():
        raise ValueError("the C++ engine is not built yet, run `make` first")
    options = {"win": repr(table.win), "start": table.start, "target": table.target,
               "ruin": table.ruin, "bet": table.bet, "minimum": table.minimum, "paths": paths,
               "seed": seed, "threads": threads, "every": every, "traces": traces,
               "max-rounds": max_rounds}
    command = [str(BINARY), *strategies]
    for name, value in options.items():
        command += [f"--{name}", str(value)]
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if done.returncode:
        raise ValueError(done.stderr.strip().replace("ruin: ", "", 1) or "the engine crashed")
    printed = json.loads(done.stdout)
    return [_result(item, paths) for item in printed["strategies"]], printed["seconds"]


def _result(item: dict, paths: int) -> Result:
    return Result(
        strategy=item["name"], paths=paths, target=item["target"], ruin=item["ruin"],
        unfinished=item["unfinished"], mean_rounds=item["mean_rounds"],
        sd_rounds=item["sd_rounds"], rounds=tuple(item["rounds"]),
        drawdown=np.array(item["drawdown"]),
        bands=np.array([band["money"] for band in item["bands"]]),
        traces=[np.array(trace["money"]) for trace in item["traces"]],
    )


def random_seed() -> int:
    return int(np.random.SeedSequence().entropy % 2**32)


def play_one(strategies: Sequence[str], table: Table, seed: Optional[int] = None):
    """One gambler per strategy, all with the same luck."""
    seed = random_seed() if seed is None else seed
    results, _ = simulate(strategies, table, paths=1, seed=seed, traces=1)
    return results, seed
