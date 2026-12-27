<p align="center"><img src="docs/figures/banner.svg" alt="Gambler's Ruin Lab. Three betting systems get the same coin flips. Two double their money and one goes broke." width="100%"></p>

[![tests](https://github.com/Vsuri3/gamblers-ruin-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Vsuri3/gamblers-ruin-lab/actions/workflows/ci.yml)

You have $1,000. You bet on coin flips until you either double it or lose it all. **Does it matter how you bet?**

In a fair game, not at all: every system doubles your money exactly **50%** of the time. Tilt the coin by 2 points and it matters enormously. With a 52% coin, doubling your bet after every loss works **58%** of the time, and betting 2% of your money each time works **99.7%** of the time.

This project plays out the game with a **multithreaded C++ engine** that handles almost a billion bets a second. Then **Python** solves the same game exactly, without any random numbers, and the tests fail if the two disagree.

![Chance of doubling your money against the chance of winning each bet, for four strategies](docs/figures/odds.svg)

## Try it

You need a C++17 compiler, `make` and Python 3.9 or newer.

```bash
git clone https://github.com/Vsuri3/gamblers-ruin-lab.git
cd gamblers-ruin-lab
make report
```

```text
Start with $1,000. Stop at $2,000 or $0. Win chance 52.00%, even money.
50,000 gamblers per strategy, seed 2026.

strategy       exact         simulated (95% CI)      z  avg bets  typical worst drop
------------------------------------------------------------------------------------
Flat          0.8321    0.8297 [0.8264, 0.8330]  -1.46     332.8                 50%
Martingale    0.5777    0.5791 [0.5748, 0.5834]  +0.66      33.6                 60%
Full Kelly    0.9693    0.9671 [0.9655, 0.9687]  -2.86     709.0                 48%
Half Kelly    0.9974    0.9974 [0.9969, 0.9978]  +0.13   1,136.2                 36%
Bold play     0.5200    0.5204 [0.5160, 0.5248]  +0.17       1.0                  0%
```

`z` is the gap between theory and simulation in standard errors. Full Kelly's -2.86 is bad luck and not a bug, and [the maths page](docs/MATH.md#8-how-far-to-trust-the-simulation) shows how I checked.

| Command | What it does |
|---|---|
| `make report` | Compare theory and simulation for every strategy |
| `make race` | One game each, with the same coin flips for everybody |
| `make kelly` | What happens as you bet more and more of Kelly |
| `make figures` | Rebuild every chart in this README |
| `make test` | Run the C++ and Python tests |

For your own numbers, call it directly:

```bash
export PYTHONPATH=src
.venv/bin/python -m ruin report --game american
.venv/bin/python -m ruin report --win 0.55 --start 500 --target 3000 flat kelly:0.25
```

There is also a **playable version**, where you bet against the systems: open [`docs/index.html`](docs/index.html) in a browser after cloning, or [play it on my website](https://vanshsuri.tech/gamblers-ruin.html).

## The strategies

| Strategy | Rule |
|---|---|
| **Flat** | Bet $50 every time |
| **Martingale** | Bet $50, double after every loss, go back to $50 after a win |
| **Kelly** | Bet a share of your money equal to your edge, which is p − q at even money. Half Kelly bets half of that |
| **Bold play** | Bet everything, or just enough to reach the target |

## The reasoning in one minute

1. **Fair game.** No bet changes your average money, so it is still $1,000 at the end. The only endings are $0 and $2,000, so you must reach $2,000 exactly half the time. No system can escape that.
2. **Bad odds.** Every dollar you bet costs you a little on average. Betting $10 at a time on roulette means thousands of bets, and the house takes its cut from each one. One big bet pays it once.
3. **Good odds.** Now every bet is worth a little, so you want to make lots of them without going broke first. That means small bets.

The same roulette wheel, with only the size of a flat bet changing:

| Bet | Chance of doubling $1,000 |
|---|---|
| $10 | 0.4% |
| $50 | 25.3% |
| $100 | 36.8% |
| $500 | 47.3% |
| $1,000 | 48.6% |

## Same luck, different bets

Gambler 7 gets the same coin flips in every strategy, so any difference comes from the betting and not from luck.

![Money over time for flat bets, Martingale, full Kelly and half Kelly](docs/figures/equity.svg)

The Martingale climbs the fastest of the four, and then falls off a cliff. After four losses in a row it is down $750, needs to bet $800 and has $250.

## The ride is rougher than the result

A drawdown is how far you have fallen from your best moment. Full Kelly nearly always wins in the end, but the typical gambler still watches **48%** of their money disappear on the way. Half Kelly cuts that to 36%.

![Worst drawdown for each strategy](docs/figures/drawdown.svg)

## Betting too much ruins a good bet

Kelly is the bet size that grows your money fastest. Bet twice as much and the growth drops to about zero. Bet more than that and you go broke, with the odds on your side the whole time.

![Growth and risk against bet size in multiples of Kelly](docs/figures/kelly.svg)

Half Kelly keeps about three quarters of the growth and cuts the chance of losing half your money before doubling it from 1 in 3 to 1 in 9.

## Assumptions, and what breaks without them

| Assumption | If it fails |
|---|---|
| You know your real chance of winning | Kelly overbets if you think your edge is bigger than it is. That is a good reason to use half |
| Every flip is independent | Losing streaks could be longer, which hurts the Martingale most |
| Bets pay even money | Kelly becomes edge divided by odds, and a win can overshoot the target |
| You can bet any whole dollar amount from $10 | A table limit breaks the Martingale even sooner |
| You stop at the target | Keep playing a fair or losing game and you go broke for certain |

[**docs/MATH.md**](docs/MATH.md) has the full derivations: the ruin formula, why no system beats a fair game, where Kelly comes from, why twice Kelly is worthless and how the exact solver works.

## How it works

```text
engine/
├── rng.hpp        xoshiro256++, with a private generator for each gambler
├── strategy.hpp   the four betting rules, in whole dollars
├── simulate.hpp   the game loop and the threads
└── main.cpp       options in, JSON out
src/ruin/
├── exact.py       every strategy as a Markov chain, solved with linear algebra
├── engine.py      runs the C++ engine and reads its results
├── charts.py      draws the SVG charts from scratch
├── stats.py       Wilson intervals and z-scores
└── cli.py         command line interface
```

**Two independent routes to each answer.** The betting rules are written twice, once in C++ and once in Python. The solver never makes a random number and the engine never sees a formula. A test also replays C++ games in Python and checks every single bet.

**The same answer on any computer.** Each gambler's generator is made from the seed and their own number, not from the thread they landed on. One thread and eight give identical results, and a test checks it.

**No locks.** Threads take blocks of 512 gamblers from an atomic counter and write only to their own slots, so there is nothing to wait for and nothing to merge:

```cpp
for (std::uint64_t first; (first = next.fetch_add(block)) < plan.paths;) {
    const std::uint64_t last = std::min(first + block, plan.paths);
    for (std::uint64_t i = first; i < last; ++i) {
        const Xoshiro256 rng(plan.seed, i);  // same flips for every strategy
        out.lives[i] = play<rule>(table, strategy, coin, rng, plan.max_rounds, watch);
    }
}
```

**No branching on the strategy.** The rule is a template argument, so the compiler builds a separate game loop for each one. The coin is a single integer comparison, and the worst drawdown is tracked without any division.

**How fast.** On my laptop (M1 Pro, 8 cores), playing full Kelly:

| | Bets per second | |
|---|---|---|
| Plain Python | 0.6 million | |
| C++, one core | 137 million | about 220 times faster |
| C++, all cores | 980 million | about 1,500 times faster |

[`examples/python_vs_cpp.py`](examples/python_vs_cpp.py) times it on yours.

## Tests

```bash
make test
```

They check the solver against the textbook formula, the engine against the solver, the random numbers against published values, and that every strategy scores exactly 50% in a fair game.

In VS Code, <kbd>Cmd/Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>B</kbd> builds the engine and runs the report, and *Tasks: Run Task* lists the rest.

## License

[MIT](LICENSE)
