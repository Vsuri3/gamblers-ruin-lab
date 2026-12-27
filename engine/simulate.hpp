// Plays many gamblers at once. Threads take blocks of gamblers from a shared counter, and
// each gambler writes only to their own slot, so there are no locks and nothing to merge.
#pragma once

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <thread>
#include <vector>

#include "rng.hpp"
#include "strategy.hpp"

namespace ruin {

enum class End : std::uint8_t { target, ruin, unfinished };

struct Life {
    std::uint32_t rounds = 0;
    float drawdown = 0;  // worst fall from a peak, as a share of that peak
    End end = End::unfinished;
};

struct Plan {
    std::uint64_t paths = 50'000;
    std::uint64_t seed = 2026;
    std::uint32_t max_rounds = 1'000'000;
    unsigned threads = 0;           // 0 means one per core
    std::uint32_t every = 0;        // rounds between snapshots, 0 for none
    std::uint32_t snapshots = 120;  // how many snapshots to keep
    std::uint64_t traces = 0;       // gamblers whose whole story is kept
};

struct Outcome {
    std::vector<Life> lives;
    std::vector<std::int32_t> snapshots;  // one row of paths for each checkpoint
    std::vector<std::vector<Money>> traces;
};

// One gambler, from sitting down to walking away.
template <Rule rule, class Watch>
Life play(const Table& table, const Strategy& strategy, const Coin& coin, Xoshiro256 rng,
          std::uint32_t max_rounds, Watch&& watch) {
    Bettor<rule> bettor(table, strategy.multiple);
    Money money = table.start, peak = money, worst_fall = 0, worst_peak = 1;
    Life life;
    watch(0, money);
    while (life.rounds < max_rounds) {
        const Money stake = bettor.bet(money);
        if (stake <= 0) break;
        const bool won = coin(rng);
        money += won ? stake : -stake;
        bettor.settle(stake, won);
        watch(++life.rounds, money);
        if (won) {
            peak = std::max(peak, money);
            if (money >= table.target) { life.end = End::target; break; }
        } else {
            // Compare the two fractions by cross-multiplying, which avoids a division.
            if ((peak - money) * worst_peak > worst_fall * peak) {
                worst_fall = peak - money;
                worst_peak = peak;
            }
            if (money <= table.ruin) { life.end = End::ruin; break; }
        }
    }
    life.drawdown = static_cast<float>(static_cast<double>(worst_fall) / worst_peak);
    return life;
}

template <Rule rule>
Outcome run(const Table& table, const Strategy& strategy, const Plan& plan) {
    constexpr std::uint64_t block = 512;
    Outcome out;
    out.lives.resize(plan.paths);
    if (plan.every) out.snapshots.resize(plan.paths * plan.snapshots);
    out.traces.resize(std::min(plan.traces, plan.paths));

    const Coin coin(table.win);
    std::atomic<std::uint64_t> next{0};
    auto work = [&] {
        for (std::uint64_t first; (first = next.fetch_add(block)) < plan.paths;) {
            const std::uint64_t last = std::min(first + block, plan.paths);
            for (std::uint64_t i = first; i < last; ++i) {
                // The strategy is left out of the seed on purpose: gambler i sees the same
                // flips whatever they do with them.
                const Xoshiro256 rng(plan.seed, i);
                if (!plan.every && i >= out.traces.size()) {
                    out.lives[i] = play<rule>(table, strategy, coin, rng, plan.max_rounds,
                                              [](std::uint32_t, Money) {});
                    continue;
                }
                std::uint32_t kept = 0;
                Money latest = table.start;
                out.lives[i] = play<rule>(table, strategy, coin, rng, plan.max_rounds,
                    [&](std::uint32_t round, Money money) {
                        latest = money;
                        if (i < out.traces.size()) out.traces[i].push_back(money);
                        if (plan.every && kept < plan.snapshots && round == kept * plan.every)
                            out.snapshots[kept++ * plan.paths + i] = static_cast<std::int32_t>(money);
                    });
                // Finished gamblers stay where they stopped.
                if (plan.every)
                    for (; kept < plan.snapshots; ++kept)
                        out.snapshots[kept * plan.paths + i] = static_cast<std::int32_t>(latest);
            }
        }
    };

    unsigned threads = plan.threads ? plan.threads : std::thread::hardware_concurrency();
    std::vector<std::thread> crew;
    for (unsigned t = 1; t < threads; ++t) crew.emplace_back(work);
    work();
    for (auto& member : crew) member.join();
    return out;
}

inline Outcome simulate(const Table& table, const Strategy& strategy, const Plan& plan) {
    switch (strategy.rule) {
        case Rule::flat: return run<Rule::flat>(table, strategy, plan);
        case Rule::martingale: return run<Rule::martingale>(table, strategy, plan);
        case Rule::kelly: return run<Rule::kelly>(table, strategy, plan);
        case Rule::bold: return run<Rule::bold>(table, strategy, plan);
    }
    return {};
}

}  // namespace ruin
