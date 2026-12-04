import csv
from pathlib import Path
from collections import defaultdict

DATA = Path("data")
TRADE_FILE = DATA / "backtest_trades_v2_5.csv"
INDICATOR_FILE = DATA / "sol_indicators_v2_5.csv"

OUTPUT = DATA / "strategy_diagnostics_v2_6.csv"


def load_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def number(row, key):
    try:
        value = float(row[key])
        if value != value or abs(value) == float("inf"):
            return None
        return value
    except (ValueError, TypeError, KeyError):
        return None


def classify(score, rsi, atr, ema9, ema21):
    if score < 70:
        strength = "65-69"
    elif score < 80:
        strength = "70-79"
    elif score < 90:
        strength = "80-89"
    else:
        strength = "90-100"

    if rsi < 30:
        rsi_group = "Below 30"
    elif rsi < 40:
        rsi_group = "30-39.99"
    elif rsi < 50:
        rsi_group = "40-49.99"
    elif rsi < 60:
        rsi_group = "50-59.99"
    elif rsi < 70:
        rsi_group = "60-69.99"
    else:
        rsi_group = "70+"

    if atr < 0.20:
        volatility = "Below 0.20%"
    elif atr < 0.40:
        volatility = "0.20-0.39%"
    elif atr < 0.60:
        volatility = "0.40-0.59%"
    else:
        volatility = "0.60%+"

    if ema9 > ema21:
        trend = "EMA9 above EMA21"
    elif ema9 < ema21:
        trend = "EMA9 below EMA21"
    else:
        trend = "EMA9 equals EMA21"

    return strength, rsi_group, volatility, trend


def main():
    trades = load_csv(TRADE_FILE)
    indicators = load_csv(INDICATOR_FILE)

    indicator_by_time = {
        row["timestamp_utc"]: row for row in indicators
    }

    groups = defaultdict(list)
    skipped = 0

    for trade in trades:
        indicator = indicator_by_time.get(trade["signal_time"])

        if indicator is None:
            skipped += 1
            continue

        rsi = number(indicator, "rsi14")
        atr = number(indicator, "atr_pct")
        ema9 = number(indicator, "ema9")
        ema21 = number(indicator, "ema21")

        score_key = (
            "buy_score" if trade["direction"] == "BUY"
            else "sell_score"
        )
        score = number(trade, score_key)
        gross = number(trade, "gross_return_pct")

        if any(v is None for v in [rsi, atr, ema9, ema21, score, gross]):
            skipped += 1
            continue

        strength, rsi_group, volatility, trend = classify(
            score, rsi, atr, ema9, ema21
        )

        dimensions = {
            "SIGNAL_STRENGTH": strength,
            "RSI": rsi_group,
            "VOLATILITY": volatility,
            "TREND": trend,
        }

        for dimension, category in dimensions.items():
            key = (
                trade["split"],
                trade["direction"],
                dimension,
                category,
            )
            groups[key].append(gross)

    output = []

    for key, returns in sorted(groups.items()):
        split, direction, dimension, category = key
        count = len(returns)
        wins = sum(x > 0 for x in returns)
        average = sum(returns) / count
        total = 1.0

        for value in returns:
            total *= 1 + value / 100

        output.append({
            "split": split,
            "direction": direction,
            "dimension": dimension,
            "category": category,
            "trades": count,
            "wins": wins,
            "win_rate_pct": round(wins / count * 100, 2),
            "average_gross_return_pct": round(average, 5),
            "compounded_gross_return_pct": round((total - 1) * 100, 5),
        })

    fields = [
        "split", "direction", "dimension", "category",
        "trades", "wins", "win_rate_pct",
        "average_gross_return_pct",
        "compounded_gross_return_pct",
    ]

    with OUTPUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)

    print("=" * 65)
    print("AFRIPLEX AUTOTRADER v2.6")
    print("STRATEGY DIAGNOSTICS")
    print("=" * 65)
    print("Backtest trades:", len(trades))
    print("Matched trades:", len(trades) - skipped)
    print("Skipped records:", skipped)
    print("Diagnostic groups:", len(output))
    print("Saved:", OUTPUT)
    print()
    print("Results are gross returns before assumed trading costs.")
    print("TRAIN and HOLDOUT are analyzed separately.")
    print("Small groups should not be treated as reliable evidence.")
    print("=" * 65)


if __name__ == "__main__":
    main()
