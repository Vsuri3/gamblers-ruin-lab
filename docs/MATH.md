# The mathematics

This page derives every number the code produces, starting from the assumptions.

**Contents:** [The game](#1-the-game) · [Ruin formula](#2-the-ruin-formula) · [Fair games](#3-no-system-beats-a-fair-game) · [Bad odds](#4-bad-odds-bet-big-or-not-at-all) · [Martingale](#5-why-the-martingale-breaks) · [Kelly](#6-where-kelly-comes-from) · [Exact solver](#7-solving-any-strategy-exactly) · [Simulation](#8-how-far-to-trust-the-simulation) · [Limits](#9-what-this-does-not-model)

## 1. The game

You start with $S$ dollars and make even-money bets. You win each one with chance $p$ and lose with chance $q = 1 - p$, independently of everything before. You stop at a target $T$ or at a ruin line $R$. Unless it says otherwise, $S = 1000$, $T = 2000$ and $R = 0$.

No strategy bets more than it has or more than it needs, so every game ends *exactly* on $T$ or $R$. That one detail makes most of this page work.

## 2. The ruin formula

Bet a fixed amount $b$ every time. Count money in bets: you start $i = (S-R)/b$ bets above ruin, and the target is $N = (T-R)/b$ bets above it. Let $h_i$ be the chance of reaching the target from $i$. Looking one bet ahead,

$$h_i = p\thinspace h_{i+1} + q\thinspace h_{i-1}, \qquad h_0 = 0,\quad h_N = 1.$$

Rearranged, $h_{i+1} - h_i = \frac qp (h_i - h_{i-1})$, so each step up is worth $r = q/p$ times the one before. Adding up a geometric series gives

$$h_i = \frac{1 - r^i}{1 - r^N} \quad (p \ne \tfrac12), \qquad h_i = \frac iN \quad (p = \tfrac12).$$

For $p = 0.52$ and \$50 bets, $i = 20$ and $N = 40$, so $h = 1/(1 + r^{20}) = 0.8321$.

**Why small edges matter so much.** Starting halfway, the odds of success are $(p/q)^{i}$. The edge is raised to the power of the number of bets you can afford to lose. On a single-zero wheel $p = 18/37$ and $r = 19/18$. With \$50 bets the chance is 25.3%. With \$10 bets the exponent goes from 20 to 100, and the chance falls to 0.4%.

**How long it takes.** The same argument for the average number of bets gives $i(N-i)$ when the game is fair, which is 400 bets here.

## 3. No system beats a fair game

Let $M_n$ be your money after $n$ bets, with any rule at all for choosing the next bet from what has happened so far. If $p = 1/2$, a bet of $b$ changes your money by $+b$ or $-b$ with equal chance, so

$$E[M_{n+1} \mid \text{everything so far}] = M_n.$$

Your money is a martingale in the mathematical sense (which is where the word is confusing, because the betting system has the same name). Money stays between $R$ and $T$ and every bet is at least a dollar, so the game is certain to end. The optional stopping theorem then says the average at the end equals the start:

$$S = T \cdot P(\text{target}) + R \cdot \big(1 - P(\text{target})\big) \quad\Longrightarrow\quad P(\text{target}) = \frac{S - R}{T - R}.$$

The betting rule does not appear anywhere. Flat bets, the Martingale and bold play all give exactly 50%. That is the point where the lines cross in the chart, and a test checks it to ten decimal places from three different starting amounts.

![All strategies cross at 50%](figures/odds.svg)

## 4. Bad odds: bet big, or not at all

If $p < 1/2$, every dollar bet loses $q - p$ dollars on average. Following section 3 with that drift included,

$$S - E[\text{final money}] = (q - p)\thinspace E[\text{total money bet}].$$

So the less you bet in total, the better you do. Not playing is best. If you *must* try to reach the target, you want to get there with as little betting as possible, which means bold play: bet everything, or just enough to finish. Dubins and Savage proved that this is optimal for games like this one.

From \$1,000 bold play is a single bet, so the chance is $p$. The solver confirms the order for roulette: bold play 48.6%, Martingale 44.6%, flat \$50 bets 25.3%.

## 5. Why the Martingale breaks

Start at $b$ and double after every loss. After $k$ losses in a row you have lost

$$b + 2b + 4b + \dots + 2^{k-1}b = (2^k - 1)\thinspace b,$$

and the next win gets it all back, plus $b$. The cost grows exponentially while the reward stays at $b$.

With \$1,000 and \$50 bets, four losses cost \$750. The next bet should be \$800, but only \$250 is left. A fifth loss ends the game. With a fair coin that is a 1 in 32 chance for each new sequence, which sounds safe, but doubling \$1,000 takes about 20 successful sequences:

$$\left(1 - \tfrac1{32}\right)^{20} \approx 0.53.$$

That is close to 50%, as section 3 says it has to be. The system swaps many small losses for a rare huge one. It does not remove any.

## 6. Where Kelly comes from

Bet a fixed share $f$ of your money. A win multiplies it by $1 + f$ and a loss by $1 - f$. Money multiplies, so the thing that adds up is its logarithm. The average growth of $\ln(\text{money})$ per bet is

$$g(f) = p \ln(1 + f) + q \ln(1 - f).$$

Setting $g'(f) = \frac{p}{1+f} - \frac{q}{1-f} = 0$ gives

$$f^* = p - q.$$

At $p = 0.52$ that is 4%. By the law of large numbers, after many bets the money is close to $S e^{n g(f)}$, so nothing beats $f^*$ in the long run.

**Twice Kelly is worthless.** For small $f$, $\ln(1 \pm f) \approx \pm f - f^2/2$, so

$$g(f) \approx (p - q) f - \tfrac12 f^2.$$

This is a parabola with its peak at $f^*$ and zeros at $0$ and $2f^*$. Betting double the right amount grows your money about as fast as not betting. The second term is the cost of ups and downs: after losing 50%, you need to win 100% to get back.

**Half Kelly.** Putting $f = k f^*$ into the parabola gives $g(kf^*)/g(f^*) = 2k - k^2$. For $k = 1/2$ that is 3/4 of the growth.

**Risk.** With small bets, $\ln(\text{money})$ behaves like a random walk with drift $\mu = (k - k^2/2)f^{*2}$ and variance $\sigma^2 = k^2 f^{*2}$ per bet. Its ruin formula has the shape of section 2, with $\theta = 2\mu/\sigma^2 = 2/k - 1$. The chance of falling to $aS$ before rising to $cS$ is

$$1 - \frac{1 - a^{\theta}}{1 - (a/c)^{\theta}}.$$

Losing half before doubling ($a = 1/2$, $c = 2$) has chance 1/3 with full Kelly and 1/9 with half Kelly. Without a target, the chance of ever falling to a share $a$ of your money is $a^\theta$, so a full Kelly bettor has a 50% chance of being halved at some point. The size of the edge has cancelled out, so a better edge makes the money come faster but does not make this ride any smoother.

**Measuring growth.** The simulation stops at random times, so dividing the average growth by a fixed number of bets would be wrong. Wald's identity fixes that: $E[\ln(M_\text{end}/S)] = g \cdot E[\text{bets}]$. The dots in the left panel are the ratio of those two averages.

![Growth and risk by multiple of Kelly](figures/kelly.svg)

| Multiple | Bet | Growth per 1,000 bets | Halve before doubling |
|---|---|---|---|
| 0.5 | 2% | 0.600 | 11.1% |
| 1 | 4% | 0.800 | 33.3% |
| 2 | 8% | −0.003 | 50.0% |
| 3 | 12% | −2.429 | 55.8% |

## 7. Solving any strategy exactly

Section 2 only covers flat bets. For the others, notice that the next bet depends on very little: the money you have and, for the Martingale, the bet you just lost. Money is in whole dollars, so there are finitely many situations, and the game is a finite Markov chain.

[`solve()`](../src/ruin/exact.py) starts from $(S, \text{no loss yet})$ and follows both results of every bet until no new states turn up. With states numbered $1, \dots, m$ and $P$ the matrix of chances of moving between unfinished states,

$$(I - P)\thinspace h = t, \qquad (I - P)\thinspace d = \mathbf 1,$$

where $t_i$ is the chance that the next bet reaches the target, $h$ is the chance of getting there and $d$ is the average number of bets. Both come from one call to `np.linalg.solve`.

There is no simulation and no approximation here, apart from floating-point rounding. For flat bets it agrees with section 2 to ten decimal places.

**Rounding is part of the rules.** Kelly bets are rounded to whole dollars and never go below the \$10 minimum. Both languages do this with integers, so they round the same way every time. The minimum is also why full Kelly can go broke at all: 4% of \$100 is \$4, but it has to bet \$10.

## 8. How far to trust the simulation

If $n$ gamblers each succeed with chance $h$, the measured rate has standard error $\sqrt{h(1-h)/n}$. With 50,000 gamblers and $h$ near 1/2 that is 0.22 percentage points. The intervals are Wilson intervals, which still work when almost everybody succeeds.

**The strategies share their luck.** Gambler $i$ gets the same flips in every strategy. That makes comparisons sharper, because the luck cancels. It also means the rows of a report are not independent: if this seed is unkind to full Kelly, it is probably unkind to flat bets too.

**A suspicious result.** With the default seed, full Kelly comes out at $z = -2.86$. That should happen about once in 240 tries, so I checked whether the engine was biased:

- With 3 million gamblers on the same seed, $z = -1.26$. A real bias would have *grown* with more gamblers.
- On 30 other seeds with 50,000 gamblers each, $z$ ran from $-2.1$ to $+2.5$, which is what luck looks like.

So it is an unlucky seed. I kept it, because picking a seed that gives prettier numbers would defeat the point of checking.

**What a simulation can prove.** Agreement shows that the program matches the algebra, not that a real casino or market behaves like this. That is why the two sides share no code.

**Drawdowns** have no exact answer here, only simulation. The C++ tests check them against a slower version that compares every peak with every later low.

![Worst drawdown for each strategy](figures/drawdown.svg)

## 9. What this does not model

- **Not knowing your edge.** This is the big one. Here $p$ is given. In real life you estimate it, and overestimating it means overbetting.
- **Uneven payouts.** For odds of $b$ to 1, Kelly becomes $f^* = p - q/b$, and a win can jump past the target.
- **Table limits.** Casinos cap bets, which breaks the Martingale sooner.
- **Several bets at once.** Kelly for a portfolio needs the correlations between bets.
- **People.** A strategy with a 48% typical drawdown only works if you can sit through it.

This is maths about coin flips, not advice about money.

## Further reading

- J. L. Kelly Jr., "A New Interpretation of Information Rate", *Bell System Technical Journal* 35(4), 1956. The original.
- L. E. Dubins and L. J. Savage, *How to Gamble If You Must*, McGraw-Hill, 1965. Bold play.
- W. Feller, *An Introduction to Probability Theory and Its Applications*, Volume 1, Wiley. The chapter on random walk and ruin problems.
- E. O. Thorp, "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market", 2006. Fractional Kelly in practice.
- D. Blackman and S. Vigna, "Scrambled Linear Pseudorandom Number Generators", *ACM Transactions on Mathematical Software* 47(4), 2021. Where xoshiro256++ comes from.
