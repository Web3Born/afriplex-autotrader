import csv
import os
from datetime import datetime, timezone

INDICATOR_FILE = "data/sol_indicators_v2_2.csv"
POOL_FILE = "data/sol_pool_snapshots_v2_1.csv"
OUTPUT_FILE = "data/hybrid_signals_v2_3.csv"


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def number(row, key):
    value = row.get(key, "")
    return float(value) if value not in ("", None) else None


def clamp(value):
    return max(0, min(100, value))


def main():
    if not os.path.exists(INDICATOR_FILE):
        raise FileNotFoundError(INDICATOR_FILE)

    if not os.path.exists(POOL_FILE):
        raise FileNotFoundError(POOL_FILE)

    indicators = read_csv(INDICATOR_FILE)
    pools = read_csv(POOL_FILE)

    if len(indicators) < 55:
        raise ValueError("Insufficient indicator history")

    latest = indicators[-1]
    previous = indicators[-2]

    close = number(latest, "close")
    ema9 = number(latest, "ema9")
    ema21 = number(latest, "ema21")
    sma20 = number(latest, "sma20")
    rsi = number(latest, "rsi14")
    momentum5 = number(latest, "momentum_5_pct")
    momentum12 = number(latest, "momentum_12_pct")
    atr_pct = number(latest, "atr_pct")

    previous_high = number(previous, "high20")
    previous_low = number(previous, "low20")

    required = [
        close, ema9, ema21, sma20, rsi,
        momentum5, momentum12, atr_pct,
        previous_high, previous_low
    ]

    if any(value is None for value in required):
        raise ValueError("Missing required indicator values")

    buy = 0
    sell = 0

    # 1. MOMENTUM MODULE: maximum 35 points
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

    if momentum12 > 0:
        buy += 7
    elif momentum12 < 0:
        sell += 7

    # 2. BREAKOUT MODULE: maximum 25 points
    if close > previous_high:
        buy += 20
    elif close < previous_low:
        sell += 20

    if momentum5 > 0 and close > previous_high:
        buy += 5
    elif momentum5 < 0 and close < previous_low:
        sell += 5

    # 3. MEAN REVERSION MODULE: maximum 20 points
    if rsi < 30 and close < sma20:
        buy += 20
    elif rsi > 70 and close > sma20:
        sell += 20

    # 4. LIQUIDITY INTELLIGENCE
    # Use the latest snapshot, not the sum of potentially
    # overlapping pools.
    latest_pool_time = max(
        row["timestamp_utc"] for row in pools
    )

    latest_pools = [
        row for row in pools
        if row["timestamp_utc"] == latest_pool_time
    ]

    liquidities = [
        float(row["liquidity_usd"])
        for row in latest_pools
    ]

    max_liquidity = max(liquidities, default=0)
    pool_count = len(latest_pools)

    if max_liquidity >= 1_000_000:
        liquidity_quality = "STRONG"
        liquidity_points = 20
    elif max_liquidity >= 250_000:
        liquidity_quality = "MODERATE"
        liquidity_points = 12
    elif max_liquidity >= 100_000:
        liquidity_quality = "WEAK"
        liquidity_points = 5
    else:
        liquidity_quality = "LOW"
        liquidity_points = 0

    # Liquidity is context, not directional evidence.
    buy_score = clamp(buy / 80 * 100)
    sell_score = clamp(sell / 80 * 100)

    if max_liquidity < 100_000:
        signal = "REJECT"
        reason = "Insufficient reported pool liquidity"
    elif buy_score >= 65 and buy_score - sell_score >= 15:
        signal = "BUY WATCH"
        reason = "Bullish evidence is stronger"
    elif sell_score >= 65 and sell_score - buy_score >= 15:
        signal = "SELL WATCH"
        reason = "Bearish evidence is stronger"
    else:
        signal = "WAIT"
        reason = "No sufficiently strong directional agreement"

    # Volatility warning; this does not change the score.
    volatility_warning = (
        "HIGH" if atr_pct >= 1.0 else
        "ELEVATED" if atr_pct >= 0.6 else
        "NORMAL"
    )

    timestamp = datetime.now(timezone.utc).isoformat()

    output_fields = [
        "analysis_time_utc", "candle_time_utc",
        "close", "buy_score", "sell_score",
        "signal", "reason", "rsi14",
        "momentum5_pct", "momentum12_pct",
        "atr_pct", "volatility",
        "max_pool_liquidity_usd", "pool_count",
        "liquidity_quality"
    ]

    record = {
        "analysis_time_utc": timestamp,
        "candle_time_utc": latest["timestamp_utc"],
        "close": close,
        "buy_score": buy_score,
        "sell_score": sell_score,
        "signal": signal,
        "reason": reason,
        "rsi14": rsi,
        "momentum5_pct": momentum5,
        "momentum12_pct": momentum12,
        "atr_pct": atr_pct,
        "volatility": volatility_warning,
        "max_pool_liquidity_usd": max_liquidity,
        "pool_count": pool_count,
        "liquidity_quality": liquidity_quality
    }

    exists = os.path.exists(OUTPUT_FILE)

    with open(OUTPUT_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fields)

        if not exists:
            writer.writeheader()

        writer.writerow(record)

    print("=" * 48)
    print("AFRIPLEX AUTOTRADER v2.3")
    print("HYBRID SIGNAL ENGINE")
    print("=" * 48)
    print(f"SOL price: ${close:.4f}")
    print(f"BUY score: {buy_score}/100")
    print(f"SELL score: {sell_score}/100")
    print(f"RSI: {rsi:.2f}")
    print(f"5-candle momentum: {momentum5:.4f}%")
    print(f"12-candle momentum: {momentum12:.4f}%")
    print(f"ATR: {atr_pct:.4f}%")
    print(f"Volatility: {volatility_warning}")
    print(f"Best pool liquidity: ${max_liquidity:,.2f}")
    print(f"Pools in latest snapshot: {pool_count}")
    print(f"Liquidity quality: {liquidity_quality}")
    print("-" * 48)
    print("PAPER SIGNAL:", signal)
    print("Reason:", reason)
    print("-" * 48)
    print("Saved:", OUTPUT_FILE)
    print("Research score only; not a probability of profit.")
    print("No wallet connected. No trades executed.")
    print("=" * 48)


if __name__ == "__main__":
    main()
