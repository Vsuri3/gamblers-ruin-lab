// Command line front end. Reads the options, runs each strategy and prints JSON for Python.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <exception>
#include <functional>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

#include "simulate.hpp"

using namespace ruin;

namespace {

const char* const usage =
    "usage: ruin [options] strategy...\n\n"
    "strategies: flat, martingale, bold, kelly, kelly:0.5 (any multiple)\n\n"
    "  --win P         chance of winning each even-money bet (0.52)\n"
    "  --start N       starting money (1000)\n"
    "  --target N      stop when you reach this (2000)\n"
    "  --ruin N        stop when you fall to this (0)\n"
    "  --bet N         flat bet and first Martingale bet (50)\n"
    "  --minimum N     smallest bet allowed (10)\n"
    "  --paths N       gamblers per strategy (50000)\n"
    "  --seed N        same seed, same flips (2026)\n"
    "  --max-rounds N  give up after this many bets (1000000)\n"
    "  --threads N     0 uses every core (0)\n"
    "  --every N       record everybody's money every N rounds (off)\n"
    "  --traces N      print the full history of the first N gamblers (0)\n";

template <class Values>
void print_list(const char* key, const Values& values) {
    std::printf("\"%s\":[", key);
    const char* comma = "";
    for (const auto& value : values) {
        std::printf("%s%lld", comma, static_cast<long long>(value));
        comma = ",";
    }
    std::printf("]");
}

template <class T>
T quantile(std::vector<T>& values, double q) {
    const auto at = values.begin() + static_cast<std::ptrdiff_t>(q * (values.size() - 1) + 0.5);
    std::nth_element(values.begin(), at, values.end());
    return *at;
}

void print_outcome(const Strategy& strategy, const Plan& plan, const Outcome& out) {
    std::uint64_t ends[3] = {};
    std::vector<std::uint64_t> falls(101);  // worst drawdown in 1% steps
    std::vector<std::uint32_t> rounds;
    double total = 0, squares = 0;
    rounds.reserve(out.lives.size());
    for (const Life& life : out.lives) {
        ++ends[static_cast<int>(life.end)];
        ++falls[static_cast<std::size_t>(life.drawdown * 100 + 1e-4)];
        rounds.push_back(life.rounds);
        total += life.rounds;
        squares += static_cast<double>(life.rounds) * life.rounds;
    }
    const double n = static_cast<double>(out.lives.size()), mean = total / n;
    std::printf("{\"name\":\"%s\",\"target\":%llu,\"ruin\":%llu,\"unfinished\":%llu,",
                strategy.name.c_str(), static_cast<unsigned long long>(ends[0]),
                static_cast<unsigned long long>(ends[1]), static_cast<unsigned long long>(ends[2]));
    std::printf("\"mean_rounds\":%.6f,\"sd_rounds\":%.6f,", mean,
                std::sqrt(std::max(0.0, squares / n - mean * mean)));
    const std::vector<double> cuts = {0.05, 0.25, 0.5, 0.75, 0.95};
    std::vector<std::uint32_t> spread;
    for (double q : cuts) spread.push_back(quantile(rounds, q));
    print_list("rounds", spread);
    std::printf(",");
    print_list("drawdown", falls);

    std::printf(",\"bands\":[");
    if (plan.every) {
        for (std::size_t c = 0; c < cuts.size(); ++c) {
            std::vector<std::int32_t> band;
            for (std::uint32_t k = 0; k < plan.snapshots; ++k) {
                const auto row = out.snapshots.begin() + static_cast<std::ptrdiff_t>(k * plan.paths);
                std::vector<std::int32_t> money(row, row + static_cast<std::ptrdiff_t>(plan.paths));
                band.push_back(quantile(money, cuts[c]));
            }
            std::printf(c ? ",{" : "{");
            print_list("money", band);
            std::printf("}");
        }
    }
    std::printf("],\"traces\":[");
    for (std::size_t i = 0; i < out.traces.size(); ++i) {
        std::printf(i ? ",{" : "{");
        print_list("money", out.traces[i]);
        std::printf("}");
    }
    std::printf("]}");
}

template <class T>
T whole(const std::string& text) {
    std::size_t used = 0;
    const long long value = std::stoll(text, &used);
    if (used != text.size() || value < 0) throw std::invalid_argument(text);
    return static_cast<T>(value);
}

}  // namespace

int main(int argc, char** argv) try {
    Table table;
    Plan plan;
    std::vector<Strategy> strategies;
    const std::map<std::string, std::function<void(const std::string&)>> options = {
        {"--win", [&](const std::string& v) { table.win = std::stod(v); }},
        {"--start", [&](const std::string& v) { table.start = whole<Money>(v); }},
        {"--target", [&](const std::string& v) { table.target = whole<Money>(v); }},
        {"--ruin", [&](const std::string& v) { table.ruin = whole<Money>(v); }},
        {"--bet", [&](const std::string& v) { table.bet = whole<Money>(v); }},
        {"--minimum", [&](const std::string& v) { table.minimum = whole<Money>(v); }},
        {"--paths", [&](const std::string& v) { plan.paths = whole<std::uint64_t>(v); }},
        {"--seed", [&](const std::string& v) { plan.seed = whole<std::uint64_t>(v); }},
        {"--max-rounds", [&](const std::string& v) { plan.max_rounds = whole<std::uint32_t>(v); }},
        {"--threads", [&](const std::string& v) { plan.threads = whole<unsigned>(v); }},
        {"--every", [&](const std::string& v) { plan.every = whole<std::uint32_t>(v); }},
        {"--traces", [&](const std::string& v) { plan.traces = whole<std::uint64_t>(v); }},
    };
    for (int i = 1; i < argc; ++i) {
        const std::string word = argv[i];
        if (word == "--help" || word == "-h") { std::cout << usage; return 0; }
        const auto option = options.find(word);
        if (option == options.end()) {
            strategies.push_back(Strategy::parse(word));
            continue;
        }
        if (++i == argc) throw std::invalid_argument(word + " needs a value");
        try {
            option->second(argv[i]);
        } catch (const std::exception&) {
            throw std::invalid_argument(word + " cannot be '" + argv[i] + "'");
        }
    }
    table.check();
    if (strategies.empty()) throw std::invalid_argument("name at least one strategy");
    if (plan.paths < 1 || plan.max_rounds < 1) throw std::invalid_argument("nothing to simulate");

    std::printf("{\"strategies\":[");
    double seconds = 0;
    for (std::size_t s = 0; s < strategies.size(); ++s) {
        const auto began = std::chrono::steady_clock::now();
        const Outcome out = simulate(table, strategies[s], plan);
        seconds += std::chrono::duration<double>(std::chrono::steady_clock::now() - began).count();
        if (s) std::printf(",");
        print_outcome(strategies[s], plan, out);
    }
    std::printf("],\"seconds\":%.6f}\n", seconds);
    return 0;
} catch (const std::exception& error) {
    std::cerr << "ruin: " << error.what() << "\n";
    return 2;
}
