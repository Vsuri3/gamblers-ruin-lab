// The four ways to choose a bet. All money is whole dollars, so there is no rounding drift
// and the solver in Python can check every number exactly.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <string>

namespace ruin {

using Money = std::int64_t;

struct Table {
    double win = 0.52;     // chance of winning an even-money bet
    Money start = 1000;    // money you sit down with
    Money target = 2000;   // walk away happy
    Money ruin = 0;        // walk away broke
    Money bet = 50;        // flat bet, and the first Martingale bet
    Money minimum = 10;    // smallest bet the table accepts

    void check() const {
        if (!(win > 0 && win < 1)) throw std::invalid_argument("--win must be between 0 and 1");
        if (ruin < 0 || start <= ruin || target <= start)
            throw std::invalid_argument("need 0 <= ruin < start < target");
        if (bet < 1 || minimum < 1) throw std::invalid_argument("bets must be at least 1");
        if (target > 1'000'000'000) throw std::invalid_argument("--target is too large");
    }
};

enum class Rule { flat, martingale, kelly, bold };

struct Strategy {
    std::string name;
    Rule rule = Rule::flat;
    double multiple = 1;  // Kelly only: 1 is full Kelly, 0.5 is half Kelly

    // Accepts "flat", "martingale", "bold", "kelly" and "kelly:0.5".
    static Strategy parse(const std::string& text) {
        if (text == "flat") return {text, Rule::flat, 1};
        if (text == "martingale") return {text, Rule::martingale, 1};
        if (text == "bold") return {text, Rule::bold, 1};
        if (text == "kelly") return {text, Rule::kelly, 1};
        if (text.rfind("kelly:", 0) == 0) {
            std::size_t used = 0;
            const std::string number = text.substr(6);
            double multiple = 0;
            try { multiple = std::stod(number, &used); } catch (const std::exception&) { used = 0; }
            if (used == number.size() && used > 0 && multiple > 0 && multiple <= 100)
                return {text, Rule::kelly, multiple};
        }
        throw std::invalid_argument("unknown strategy '" + text + "'");
    }
};

// Decides the next bet. The rule is a template argument, so the choice between strategies
// is made once per run and not once per flip.
template <Rule rule>
class Bettor {
public:
    Bettor(const Table& table, double multiple)
        : table_(table),
          wanted_(table.bet),
          // For even money the Kelly fraction is p - q. It is stored in millionths.
          millionths_(std::llround(multiple * (2 * table.win - 1) * 1e6)) {}

    // Never bets past either barrier, so every game ends exactly on one of them.
    Money bet(Money money) const {
        return std::min({wish(money), money - table_.ruin, table_.target - money});
    }

    void settle(Money staked, bool won) {
        if constexpr (rule == Rule::martingale) wanted_ = won ? table_.bet : 2 * staked;
    }

private:
    Money wish(Money money) const {
        if constexpr (rule == Rule::flat) return table_.bet;
        if constexpr (rule == Rule::martingale) return wanted_;
        if constexpr (rule == Rule::bold) return money;
        if constexpr (rule == Rule::kelly) {
            if (millionths_ <= 0) return 0;  // no edge, no bet
            return std::max(table_.minimum, (millionths_ * money + 500'000) / 1'000'000);
        }
    }

    const Table& table_;
    Money wanted_;
    Money millionths_;
};

}  // namespace ruin
