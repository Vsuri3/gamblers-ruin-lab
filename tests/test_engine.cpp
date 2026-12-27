// Checks the parts of the engine that Python cannot see. No test framework needed.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

#include "simulate.hpp"

using namespace ruin;

static int failures = 0;

#define CHECK(condition)                                                    \
    do {                                                                    \
        if (!(condition)) {                                                 \
            std::printf("FAILED line %d: %s\n", __LINE__, #condition);      \
            ++failures;                                                     \
        }                                                                   \
    } while (false)

static void generators_match_published_values() {
    SplitMix64 mix(1234567);
    CHECK(mix() == 6457827717110365317ULL);
    CHECK(mix() == 3203168211198807973ULL);
    CHECK(mix() == 9817491932198370423ULL);

    Xoshiro256 rng({1, 2, 3, 4});
    CHECK(rng() == 41943041ULL);
    CHECK(rng() == 58720359ULL);
    CHECK(rng() == 3588806011781223ULL);
}

static void coin_is_fair() {
    Xoshiro256 rng(7, 0);
    const Coin coin(0.52);
    int wins = 0;
    for (int i = 0; i < 4'000'000; ++i) wins += coin(rng);
    CHECK(std::abs(wins / 4e6 - 0.52) < 4 * 0.00025);
}

static void bets_follow_the_rules() {
    Table table;
    CHECK((Bettor<Rule::flat>(table, 1).bet(1000) == 50));
    CHECK((Bettor<Rule::flat>(table, 1).bet(30) == 30));    // cannot bet what you don't have
    CHECK((Bettor<Rule::flat>(table, 1).bet(1980) == 20));  // no need to overshoot
    CHECK((Bettor<Rule::bold>(table, 1).bet(700) == 700));
    CHECK((Bettor<Rule::bold>(table, 1).bet(1200) == 800));
    CHECK((Bettor<Rule::kelly>(table, 1).bet(1000) == 40));
    CHECK((Bettor<Rule::kelly>(table, 0.5).bet(1000) == 20));
    CHECK((Bettor<Rule::kelly>(table, 1).bet(100) == 10));  // table minimum

    Bettor<Rule::martingale> doubler(table, 1);
    CHECK(doubler.bet(1000) == 50);
    doubler.settle(50, false);
    CHECK(doubler.bet(950) == 100);
    doubler.settle(100, false);
    CHECK(doubler.bet(850) == 200);
    doubler.settle(200, true);
    CHECK(doubler.bet(1050) == 50);

    table.win = 0.5;
    CHECK((Bettor<Rule::kelly>(table, 1).bet(1000) == 0));  // no edge, no bet
}

static void drawdown_matches_the_long_way() {
    Table table;
    const Coin coin(table.win);
    const Strategy strategy = Strategy::parse("kelly");
    for (std::uint64_t i = 0; i < 200; ++i) {
        std::vector<Money> seen;
        const Life life = play<Rule::kelly>(table, strategy, coin, Xoshiro256(1, i), 1'000'000,
                                            [&](std::uint32_t, Money m) { seen.push_back(m); });
        double worst = 0;
        for (std::size_t a = 0; a < seen.size(); ++a)
            for (std::size_t b = a; b < seen.size() && b < a + 4000; ++b)
                worst = std::max(worst, 1 - static_cast<double>(seen[b]) / seen[a]);
        CHECK(std::abs(worst - life.drawdown) < 1e-6);
        CHECK(life.rounds + 1 == seen.size());
    }
}

static void threads_do_not_change_anything() {
    Plan one, many;
    one.paths = many.paths = 5000;
    one.threads = 1;
    many.threads = 7;
    const Strategy strategy = Strategy::parse("martingale");
    const Outcome a = simulate(Table{}, strategy, one), b = simulate(Table{}, strategy, many);
    bool same = true;
    for (std::size_t i = 0; i < a.lives.size(); ++i)
        same = same && a.lives[i].rounds == b.lives[i].rounds && a.lives[i].end == b.lives[i].end;
    CHECK(same);
}

int main() {
    generators_match_published_values();
    coin_is_fair();
    bets_follow_the_rules();
    drawdown_matches_the_long_way();
    threads_do_not_change_anything();
    std::printf(failures ? "engine: %d checks failed\n" : "engine: all checks passed\n", failures);
    return failures != 0;
}
