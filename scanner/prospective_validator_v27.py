import csv
from pathlib import Path
from datetime import datetime, timezone

DATA = Path("data")

INDICATOR_FILE = DATA / "sol_indicators_v2_5.csv"
POOL_FILE = DATA / "sol_pool_snapshots_v2_5.csv"

SIGNAL_FILE = DATA / "prospective_signals_v2_7.csv"

FIELDS = [
    "candle_time_utc",
    "analysis_time_utc",
    "close",
    "buy_score",
    "sell_score",
    "signal",
    "reason",
    "rsi14",
    "ema9",
    "ema21",
    "atr_pct",
    "momentum5_pct",
    "momentum12_pct",
    "max_pool_liquidity_usd",
    "pool_snapshot_time_utc",
]


def load_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def number(row, key):
    value = row.get(key, "")
    if value in ("", None):
        return None
    result = float(value)
    if not result == result or abs(result) == float("inf"):
        return None
    return result


def parse_time(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)
    return result.astimezone(timezone.utc)


def main():
    for path in [INDICATOR_FILE, POOL_FILE]:
        if not path.exists():
            raise FileNotFoundError(path)

    indicators = load_csv(INDICATOR_FILE)
    pools = load_csv(POOL_FILE)

    if len(indicators) < 55:
        raise ValueError("Insufficient indicator history")

    latest = indicators[-1]
    candle_time = parse_time(latest["timestamp_utc"])
    now = datetime.now(timezone.utc)

    if candle_time >= now:
        raise ValueError("Latest candle is not completed")

    if SIGNAL_FILE.exists():
        existing = load_csv(SIGNAL_FILE)
        recorded = {r["candle_time_utc"] for r in existing}

        if candle_time.isoformat() in recorded:
            print("Duplicate prevented: this candle is already recorded.")
            print("Candle:", candle_time.isoformat())
            return

    close = number(latest, "close")
    ema9 = number(latest, "ema9")
    ema21 = number(latest, "ema21")
    sma20 = number(latest, "sma20")
    rsi = number(latest, "rsi14")
    mom5 = number(latest, "momentum_5_pct")
    mom12 = number(latest, "momentum_12_pct")
    atr = number(latest, "atr_pct")

    previous = indicators[-2]
    prev_high = number(previous, "high20")
    prev_low = number(previous, "low20")

    required = [
        close, ema9, ema21, sma20, rsi,
        mom5, mom12, atr, prev_high, prev_low
    ]

    if any(v is None for v in required):
        raise ValueError("Missing or invalid indicator data")

    age_minutes = (now - candle_time).total_seconds() / 60

    valid_pools = []
    for row in pools:
        try:
            timestamp = parse_time(row["timestamp_utc"])
            liquidity = float(row["liquidity_usd"])
            if liquidity >= 0:
                valid_pools.append((timestamp, liquidity))
        except (ValueError, TypeError, KeyError):
            continue

    pool_time = max((p[0] for p in valid_pools), default=None)

    latest_pools = [
        p for p in valid_pools if p[0] == pool_time
    ] if pool_time else []

    max_liquidity = max(
        (p[1] for p in latest_pools), default=0
    )

    pool_age = (
        (now - pool_time).total_seconds() / 60
        if pool_time else None
    )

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

    buy_score = round(min(100, buy / 80 * 100), 2)
    sell_score = round(min(100, sell / 80 * 100), 2)

    signal = "WAIT"
    reason = "No sufficiently strong directional agreement"

    if age_minutes < 0 or age_minutes > 15:
        signal = "REJECT"
        reason = "Stale or future candle"
    elif pool_time is None:
        signal = "REJECT"
        reason = "No valid pool snapshot"
    elif pool_age is None or pool_age < 0 or pool_age > 30:
        signal = "REJECT"
        reason = "Stale or future pool snapshot"
    elif max_liquidity < 100000:
        signal = "REJECT"
        reason = "Insufficient reported pool liquidity"
    elif buy_score >= 65 and buy_score - sell_score >= 15:
        signal = "BUY WATCH"
        reason = "Bullish evidence is stronger"
    elif sell_score >= 65 and sell_score - buy_score >= 15:
        signal = "SELL WATCH"
        reason = "Bearish evidence is stronger"

    record = {
        "candle_time_utc": candle_time.isoformat(),
        "analysis_time_utc": now.isoformat(),
        "close": close,
        "buy_score": buy_score,
        "sell_score": sell_score,
        "signal": signal,
        "reason": reason,
        "rsi14": rsi,
        "ema9": ema9,
        "ema21": ema21,
        "atr_pct": atr,
        "momentum5_pct": mom5,
        "momentum12_pct": mom12,
        "max_pool_liquidity_usd": max_liquidity,
        "pool_snapshot_time_utc": (
            pool_time.isoformat() if pool_time else ""
        ),
    }

    with SIGNAL_FILE.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if SIGNAL_FILE.stat().st_size == 0:
            writer.writeheader()
        writer.writerow(record)

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v2.7")
    print("PROSPECTIVE PAPER VALIDATION")
    print("=" * 55)
    print("Candle:", candle_time.isoformat())
    print(f"SOL close: ${close:.4f}")
    print("BUY score:", buy_score)
    print("SELL score:", sell_score)
    print("Signal:", signal)
    print("Reason:", reason)
    print("Recorded:", SIGNAL_FILE)
    print("No wallet connected. No trades executed.")
    print("=" * 55)


if __name__ == "__main__":
    main()
