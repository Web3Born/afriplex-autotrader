import csv
import os
from datetime import datetime, timezone

INDICATOR_FILE = "data/sol_indicators_v2_5.csv"
POOL_FILE = "data/sol_pool_snapshots_v2_5.csv"
OUTPUT_FILE = "data/hybrid_signals_v2_5.csv"

MAX_CANDLE_AGE_MINUTES = 15
MAX_POOL_AGE_MINUTES = 30


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def number(row, key):
    value = row.get(key, "")
    return float(value) if value not in ("", None) else None


def parse_time(value):
    if not value:
        raise ValueError("Missing timestamp")

    result = datetime.fromisoformat(value.replace("Z", "+00:00"))

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result.astimezone(timezone.utc)


def clamp(value):
    return max(0, min(100, value))


def main():
    for path in [INDICATOR_FILE, POOL_FILE]:
        if not os.path.exists(path):
            raise FileNotFoundError(path)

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

    candle_time = parse_time(latest["timestamp_utc"])
    now = datetime.now(timezone.utc)
    candle_age = (now - candle_time).total_seconds() / 60

    valid_pools = []

    for row in pools:
        try:
            pool_time = parse_time(row["timestamp_utc"])
            liquidity = float(row["liquidity_usd"])

            if liquidity >= 0:
                valid_pools.append((pool_time, liquidity))
        except (ValueError, TypeError, KeyError):
            continue

    pool_age = None
    pool_count = 0
    max_liquidity = 0
    latest_pool_time = None

    if valid_pools:
        latest_pool_time = max(item[0] for item in valid_pools)

        latest_pools = [
            item for item in valid_pools
            if item[0] == latest_pool_time
        ]

        pool_age = (now - latest_pool_time).total_seconds() / 60
        pool_count = len(latest_pools)
        max_liquidity = max(item[1] for item in latest_pools)

    # 1. MOMENTUM MODULE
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

    if momentum12 > 0:
        buy += 7
    elif momentum12 < 0:
        sell += 7

    # 2. BREAKOUT MODULE
    if close > previous_high:
        buy += 20
    elif close < previous_low:
        sell += 20

    if momentum5 > 0 and close > previous_high:
        buy += 5
    elif momentum5 < 0 and close < previous_low:
        sell += 5

    # 3. MEAN REVERSION MODULE
    if rsi < 30 and close < sma20:
        buy += 20
    elif rsi > 70 and close > sma20:
        sell += 20

    # Liquidity is context, not directional evidence.
    buy_score = clamp(buy / 80 * 100)
    sell_score = clamp(sell / 80 * 100)

    if max_liquidity >= 1_000_000:
        liquidity_quality = "STRONG"
    elif max_liquidity >= 250_000:
        liquidity_quality = "MODERATE"
    elif max_liquidity >= 100_000:
        liquidity_quality = "WEAK"
    else:
        liquidity_quality = "LOW"

    # 4. DATA FRESHNESS AND LIQUIDITY SAFETY GATES
    signal = "REJECT"
    reason = ""

    if candle_age < 0:
        reason = "Candle timestamp is in the future"
    elif candle_age > MAX_CANDLE_AGE_MINUTES:
        reason = "Stale candle data"
    elif latest_pool_time is None:
        reason = "No valid pool snapshot"
    elif pool_age < 0:
        reason = "Pool timestamp is in the future"
    elif pool_age > MAX_POOL_AGE_MINUTES:
        reason = "Stale pool snapshot"
    elif max_liquidity < 100_000:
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

    volatility = (
        "HIGH" if atr_pct >= 1.0 else
        "ELEVATED" if atr_pct >= 0.6 else
        "NORMAL"
    )

    output_fields = [
        "analysis_time_utc",
        "candle_time_utc",
        "candle_age_minutes",
        "pool_snapshot_time_utc",
        "pool_age_minutes",
        "close",
        "buy_score",
        "sell_score",
        "signal",
        "reason",
        "rsi14",
        "momentum5_pct",
        "momentum12_pct",
        "atr_pct",
        "volatility",
        "max_pool_liquidity_usd",
        "pool_count",
        "liquidity_quality"
    ]

    record = {
        "analysis_time_utc": now.isoformat(),
        "candle_time_utc": candle_time.isoformat(),
        "candle_age_minutes": round(candle_age, 2),
        "pool_snapshot_time_utc": (
            latest_pool_time.isoformat() if latest_pool_time else ""
        ),
        "pool_age_minutes": (
            round(pool_age, 2) if pool_age is not None else ""
        ),
        "close": close,
        "buy_score": round(buy_score, 2),
        "sell_score": round(sell_score, 2),
        "signal": signal,
        "reason": reason,
        "rsi14": rsi,
        "momentum5_pct": momentum5,
        "momentum12_pct": momentum12,
        "atr_pct": atr_pct,
        "volatility": volatility,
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

    print("=" * 50)
    print("AFRIPLEX AUTOTRADER v2.5")
    print("HYBRID SIGNAL ENGINE")
    print("=" * 50)
    print(f"SOL price: ${close:.4f}")
    print(f"BUY score: {buy_score}/100")
    print(f"SELL score: {sell_score}/100")
    print(f"RSI: {rsi:.2f}")
    print(f"5-candle momentum: {momentum5:.4f}%")
    print(f"12-candle momentum: {momentum12:.4f}%")
    print(f"ATR: {atr_pct:.4f}%")
    print(f"Volatility: {volatility}")
    print("-" * 50)
    print(f"Candle age: {candle_age:.2f} minutes")
    print(
        "Pool age:",
        f"{pool_age:.2f} minutes" if pool_age is not None else "Unavailable"
    )
    print(f"Best pool liquidity: ${max_liquidity:,.2f}")
    print(f"Liquidity quality: {liquidity_quality}")
    print("-" * 50)
    print("PAPER SIGNAL:", signal)
    print("Reason:", reason)
    print("-" * 50)
    print("Saved:", OUTPUT_FILE)
    print("Research score only; not a probability of profit.")
    print("No wallet connected. No trades executed.")
    print("=" * 50)


if __name__ == "__main__":
    main()
