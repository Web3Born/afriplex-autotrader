import csv
import os
from datetime import datetime, timezone

INPUT = "data/sol_market_candles_v2_1.csv"
OUTPUT = "data/sol_indicators_v2_2.csv"

def sma(values, period):
    if len(values) < period:
        return None
    return sum(values[-period:]) / period

def ema_series(values, period):
    result = [None] * len(values)

    if len(values) < period:
        return result

    current = sum(values[:period]) / period
    result[period - 1] = current

    multiplier = 2 / (period + 1)

    for i in range(period, len(values)):
        current = (
            values[i] * multiplier
            + current * (1 - multiplier)
        )
        result[i] = current

    return result

def wilder_series(values, period):
    result = [None] * len(values)

    if len(values) < period:
        return result

    current = sum(values[:period]) / period
    result[period - 1] = current

    for i in range(period, len(values)):
        current = (
            current * (period - 1) + values[i]
        ) / period
        result[i] = current

    return result

def calculate_rsi(closes, period=14):
    gains = []
    losses = []

    for i in range(1, len(closes)):
        change = closes[i] - closes[i - 1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    avg_gain = wilder_series(gains, period)
    avg_loss = wilder_series(losses, period)

    result = [None] * len(closes)

    for i in range(period, len(closes)):
        gain = avg_gain[i - 1]
        loss = avg_loss[i - 1]

        if gain is None or loss is None:
            continue

        if loss == 0:
            result[i] = 100.0 if gain > 0 else 50.0
        else:
            rs = gain / loss
            result[i] = 100 - (100 / (1 + rs))

    return result

def calculate_atr(highs, lows, closes, period=14):
    true_ranges = []

    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        )
        true_ranges.append(tr)

    atr_values = wilder_series(true_ranges, period)
    result = [None] * len(closes)

    for i in range(period + 1, len(closes)):
        result[i] = atr_values[i - 1]

    return result

def pct_change(current, previous):
    if previous == 0:
        return None
    return ((current / previous) - 1) * 100

def fmt(value):
    if value is None:
        return ""
    return round(value, 8)

def main():
    if not os.path.exists(INPUT):
        raise FileNotFoundError(INPUT)

    with open(INPUT, newline="") as f:
        rows = list(csv.DictReader(f))

    rows.sort(key=lambda row: int(row["open_time"]))

    candles = []

    for row in rows:
        try:
            candles.append({
                "open_time": int(row["open_time"]),
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row["volume"])
            })
        except (ValueError, TypeError, KeyError):
            continue

    if len(candles) < 50:
        raise ValueError("At least 50 valid candles are required")

    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    volumes = [c["volume"] for c in candles]

    ema9 = ema_series(closes, 9)
    ema21 = ema_series(closes, 21)
    rsi14 = calculate_rsi(closes, 14)
    atr14 = calculate_atr(highs, lows, closes, 14)

    fields = [
        "open_time", "timestamp_utc", "close", "volume",
        "sma20", "sma50", "ema9", "ema21",
        "rsi14", "atr14", "atr_pct", "volume_sma20",
        "momentum_5_pct", "momentum_12_pct",
        "high20", "low20"
    ]

    output_rows = []

    for i, candle in enumerate(candles):
        sma20 = sma(closes[:i + 1], 20)
        sma50 = sma(closes[:i + 1], 50)
        volume_sma20 = sma(volumes[:i + 1], 20)

        momentum5 = (
            pct_change(closes[i], closes[i - 5])
            if i >= 5 else None
        )

        momentum12 = (
            pct_change(closes[i], closes[i - 12])
            if i >= 12 else None
        )

        high20 = max(highs[max(0, i - 19):i + 1])
        low20 = min(lows[max(0, i - 19):i + 1])

        atr = atr14[i]
        atr_pct = (
            (atr / candle["close"]) * 100
            if atr is not None and candle["close"] else None
        )

        timestamp = datetime.fromtimestamp(
            candle["open_time"] / 1000,
            tz=timezone.utc
        ).isoformat()

        output_rows.append({
            "open_time": candle["open_time"],
            "timestamp_utc": timestamp,
            "close": fmt(candle["close"]),
            "volume": fmt(candle["volume"]),
            "sma20": fmt(sma20),
            "sma50": fmt(sma50),
            "ema9": fmt(ema9[i]),
            "ema21": fmt(ema21[i]),
            "rsi14": fmt(rsi14[i]),
            "atr14": fmt(atr),
            "atr_pct": fmt(atr_pct),
            "volume_sma20": fmt(volume_sma20),
            "momentum_5_pct": fmt(momentum5),
            "momentum_12_pct": fmt(momentum12),
            "high20": fmt(high20),
            "low20": fmt(low20)
        })

    with open(OUTPUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_rows)

    latest = output_rows[-1]

    print("=" * 48)
    print("AFRIPLEX AUTOTRADER v2.2")
    print("TECHNICAL INDICATOR ENGINE")
    print("=" * 48)
    print("Valid candles:", len(candles))
    print("Indicator records:", len(output_rows))
    print("Latest SOL close: $", latest["close"])
    print("SMA 20:", latest["sma20"])
    print("SMA 50:", latest["sma50"])
    print("EMA 9:", latest["ema9"])
    print("EMA 21:", latest["ema21"])
    print("RSI 14:", latest["rsi14"])
    print("ATR 14:", latest["atr14"])
    print("ATR %:", latest["atr_pct"])
    print("5-candle momentum %:", latest["momentum_5_pct"])
    print("12-candle momentum %:", latest["momentum_12_pct"])
    print("20-candle high:", latest["high20"])
    print("20-candle low:", latest["low20"])
    print("-" * 48)
    print("Saved:", OUTPUT)
    print("Original candle data preserved.")
    print("No wallet connected. No trades executed.")
    print("=" * 48)

if __name__ == "__main__":
    main()
