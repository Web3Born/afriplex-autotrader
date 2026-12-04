import csv
from pathlib import Path

BASE = Path("data")
CANDLE_FILE = BASE / "sol_market_candles_v2_1.csv"
INDICATOR_FILE = BASE / "sol_indicators_v2_2.csv"
TRADE_FILE = BASE / "backtest_trades_v2_4.csv"
SUMMARY_FILE = BASE / "backtest_summary_v2_4.csv"

HOLD_BARS = 3
COST_SCENARIOS_BPS = [0, 10, 25, 50]

def load_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def num(row, key):
    try:
        value = float(row[key])
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return value
    except (ValueError, TypeError, KeyError):
        return None

def calculate_scores(row, previous):
    close = num(row, "close")
    ema9 = num(row, "ema9")
    ema21 = num(row, "ema21")
    sma20 = num(row, "sma20")
    rsi = num(row, "rsi14")
    mom5 = num(row, "momentum_5_pct")
    mom12 = num(row, "momentum_12_pct")
    prev_high = num(previous, "high20")
    prev_low = num(previous, "low20")

    values = [close, ema9, ema21, sma20, rsi,
              mom5, mom12, prev_high, prev_low]

    if any(v is None for v in values):
        return None

    buy = 0
    sell = 0

    if ema9 > ema21:
        buy += 12
    elif ema9 < ema21:
        sell += 12

    if close > sma20:
        buy += 8
    elif close < sma20:
        sell += 8

    if 52 <= rsi <= 68:
        buy += 8
    elif 32 <= rsi <= 48:
        sell += 8

    if mom12 > 0:
        buy += 7
    elif mom12 < 0:
        sell += 7

    if close > prev_high:
        buy += 20
    elif close < prev_low:
        sell += 20

    if mom5 > 0 and close > prev_high:
        buy += 5
    elif mom5 < 0 and close < prev_low:
        sell += 5

    if rsi < 30 and close < sma20:
        buy += 20
    elif rsi > 70 and close > sma20:
        sell += 20

    buy_score = min(100, buy / 80 * 100)
    sell_score = min(100, sell / 80 * 100)

    if buy_score >= 65 and buy_score - sell_score >= 15:
        signal = "BUY"
    elif sell_score >= 65 and sell_score - buy_score >= 15:
        signal = "SELL"
    else:
        signal = "WAIT"

    return buy_score, sell_score, signal

print("Part 1 saved.")

def max_drawdown(returns):
    equity = 1.0
    peak = 1.0
    worst = 0.0

    for ret in returns:
        equity *= 1 + ret / 100
        peak = max(peak, equity)

        if peak > 0:
            drawdown = (equity / peak - 1) * 100
            worst = min(worst, drawdown)

    return worst


def run_backtest(rows):
    trades = []
    i = 1

    while i + HOLD_BARS < len(rows):
        candle, indicator = rows[i]
        previous = rows[i - 1][1]

        result = calculate_scores(indicator, previous)

        if result is None:
            i += 1
            continue

        buy_score, sell_score, signal = result

        if signal == "WAIT":
            i += 1
            continue

        entry_candle = rows[i + 1][0]
        exit_candle = rows[i + HOLD_BARS][0]

        entry = num(entry_candle, "open")
        exit_price = num(exit_candle, "close")

        if entry is None or exit_price is None or entry <= 0 or exit_price <= 0:
            i += 1
            continue

        if signal == "BUY":
            gross = (exit_price / entry - 1) * 100
        else:
            gross = (entry / exit_price - 1) * 100

        trades.append({
            "signal_time": indicator["timestamp_utc"],
            "direction": signal,
            "buy_score": round(buy_score, 2),
            "sell_score": round(sell_score, 2),
            "entry_time": entry_candle["open_time"],
            "entry_price": entry,
            "exit_time": exit_candle["open_time"],
            "exit_price": exit_price,
            "gross_return_pct": gross
        })

        # Prevent overlapping positions.
        i += HOLD_BARS

    return trades


print("Backtesting functions saved.")


def main():
    print("=" * 50)
    print("AFRIPLEX AUTOTRADER v2.4")
    print("HISTORICAL PAPER BACKTEST")
    print("=" * 50)

    candles = load_csv(CANDLE_FILE)
    indicators = load_csv(INDICATOR_FILE)

    candle_map = {r["open_time"]: r for r in candles}
    indicator_map = {r["open_time"]: r for r in indicators}

    timestamps = sorted(
        set(candle_map) & set(indicator_map),
        key=int
    )

    rows = [
        (candle_map[t], indicator_map[t])
        for t in timestamps
    ]

    print("Matched candles:", len(rows))

    if len(rows) < 100:
        raise ValueError("Insufficient historical data")

    trades = run_backtest(rows)

    print("Completed paper trades:", len(trades))

    trade_fields = [
        "signal_time", "direction", "buy_score", "sell_score",
        "entry_time", "entry_price", "exit_time", "exit_price",
        "gross_return_pct"
    ]

    with TRADE_FILE.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=trade_fields)
        writer.writeheader()
        writer.writerows(trades)

    summary = []

    for cost_bps in COST_SCENARIOS_BPS:
        cost_pct = cost_bps / 100

        for direction in ["BUY", "SELL"]:
            selected = [
                t for t in trades
                if t["direction"] == direction
            ]

            returns = [
                t["gross_return_pct"] - cost_pct
                for t in selected
            ]

            count = len(returns)
            wins = sum(r > 0 for r in returns)
            losses = sum(r < 0 for r in returns)

            equity = 1.0
            for ret in returns:
                equity *= 1 + ret / 100

            profit = sum(r for r in returns if r > 0)
            loss = abs(sum(r for r in returns if r < 0))

            summary.append({
                "direction": direction,
                "cost_bps_round_trip": cost_bps,
                "trades": count,
                "wins": wins,
                "losses": losses,
                "win_rate_pct": round(
                    wins / count * 100, 2
                ) if count else 0,
                "average_net_return_pct": round(
                    sum(returns) / count, 5
                ) if count else 0,
                "total_compounded_return_pct": round(
                    (equity - 1) * 100, 5
                ),
                "max_drawdown_pct": round(
                    max_drawdown(returns), 5
                ),
                "profit_factor": round(
                    profit / loss, 3
                ) if loss else 0
            })

    with SUMMARY_FILE.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(summary[0].keys())
        )
        writer.writeheader()
        writer.writerows(summary)

    print("\nBACKTEST RESULTS")
    print("-" * 65)

    for row in summary:
        print(
            f'{row["direction"]:4} | '
            f'Cost {row["cost_bps_round_trip"]:2} bps | '
            f'Trades {row["trades"]:3} | '
            f'Win {row["win_rate_pct"]:6.2f}% | '
            f'Net {row["total_compounded_return_pct"]:8.4f}% | '
            f'MDD {row["max_drawdown_pct"]:8.4f}%'
        )

    print("-" * 65)
    print("Trade report:", TRADE_FILE)
    print("Summary report:", SUMMARY_FILE)
    print("Research only. No wallet connected. No trades executed.")


if __name__ == "__main__":
    main()
