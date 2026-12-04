import csv
import os
import time
import requests

from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"

CANDLE_FILE = "data/sol_market_candles_v2_5.csv"
POOL_FILE = "data/sol_pool_snapshots_v2_5.csv"

YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/SOL-USD"
DEX_URL = f"https://api.dexscreener.com/token-pairs/v1/solana/{SOL}"

os.makedirs("data", exist_ok=True)

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 AfriplexAutoTrader/2.5"})


def collect_candles():
    print("\n[1/2] Collecting SOL five-minute candles from Yahoo Finance...")

    response = session.get(
        YAHOO_URL,
        params={"range": "30d", "interval": "5m"},
        timeout=30
    )
    response.raise_for_status()

    payload = response.json()
    result = payload.get("chart", {}).get("result")

    if not result:
        raise ValueError("Yahoo returned no candle data")

    market = result[0]
    timestamps = market.get("timestamp") or []
    quote = market["indicators"]["quote"][0]

    fields = [
        "open_time", "open", "high", "low", "close",
        "volume", "close_time", "quote_volume", "trades"
    ]

    existing = {}

    if os.path.exists(CANDLE_FILE):
        with open(CANDLE_FILE, newline="") as f:
            for row in csv.DictReader(f):
                existing[row["open_time"]] = row

    now_ms = int(time.time() * 1000)
    received = 0

    for i, timestamp in enumerate(timestamps):
        open_ms = int(timestamp) * 1000
        close_ms = open_ms + 300000 - 1

        # Skip candles that have not fully closed.
        if close_ms >= now_ms:
            continue

        values = {
            "open": quote["open"][i],
            "high": quote["high"][i],
            "low": quote["low"][i],
            "close": quote["close"][i],
            "volume": quote["volume"][i]
        }

        if any(value is None for value in values.values()):
            continue

        row = {
            "open_time": str(open_ms),
            "open": values["open"],
            "high": values["high"],
            "low": values["low"],
            "close": values["close"],
            "volume": values["volume"],
            "close_time": str(close_ms),
            "quote_volume": "",
            "trades": ""
        }

        existing[row["open_time"]] = row
        received += 1

    ordered = sorted(
        existing.values(),
        key=lambda x: int(x["open_time"])
    )

    with open(CANDLE_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(ordered)

    print("Provider: Yahoo Finance (SOL-USD)")
    print(f"New completed candles: {received}")
    print(f"Stored unique candles: {len(ordered)}")

    if ordered:
        print(f"Latest completed SOL/USD close: ${float(ordered[-1]['close']):.4f}")
        print(f"Candle data saved: {CANDLE_FILE}")
    else:
        raise ValueError("No completed candles available")


def collect_pools():
    print("\n[2/2] Collecting Solana DEX pool data...")

    response = session.get(DEX_URL, timeout=25)
    response.raise_for_status()

    pairs = response.json()

    if not isinstance(pairs, list):
        raise ValueError("Unexpected DEX response")

    fields = [
        "timestamp_utc", "dex", "pair", "pool_address",
        "sol_price_usd", "liquidity_usd", "volume_24h_usd",
        "price_change_1h_pct", "price_change_24h_pct"
    ]

    timestamp = datetime.now(timezone.utc).isoformat()
    records = []

    for pair in pairs:
        base = pair.get("baseToken") or {}
        quote = pair.get("quoteToken") or {}

        try:
            price_usd = float(pair.get("priceUsd") or 0)
            price_native = float(pair.get("priceNative") or 0)
            liquidity = float((pair.get("liquidity") or {}).get("usd") or 0)
            volume = float((pair.get("volume") or {}).get("h24") or 0)

            changes = pair.get("priceChange") or {}
            change_1h = float(changes.get("h1") or 0)
            change_24h = float(changes.get("h24") or 0)

            if base.get("address") == SOL:
                sol_price = price_usd
            elif quote.get("address") == SOL and price_native > 0:
                sol_price = price_usd / price_native
            else:
                continue

            if sol_price <= 0:
                continue

            records.append({
                "timestamp_utc": timestamp,
                "dex": pair.get("dexId", "unknown"),
                "pair": f"{base.get('symbol','?')}/{quote.get('symbol','?')}",
                "pool_address": pair.get("pairAddress", ""),
                "sol_price_usd": sol_price,
                "liquidity_usd": liquidity,
                "volume_24h_usd": volume,
                "price_change_1h_pct": change_1h,
                "price_change_24h_pct": change_24h
            })

        except (ValueError, TypeError, ZeroDivisionError):
            continue

    if not records:
        raise ValueError("No valid SOL pools found")

    exists = os.path.exists(POOL_FILE)

    with open(POOL_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        if not exists:
            writer.writeheader()

        writer.writerows(records)

    print(f"Valid SOL pools recorded: {len(records)}")
    print(f"Pool snapshots saved: {POOL_FILE}")

    best = sorted(
        records,
        key=lambda x: x["liquidity_usd"],
        reverse=True
    )

    print("\nTop 5 pools by reported liquidity:")

    for pool in best[:5]:
        print(
            f"{pool['dex']} | {pool['pair']} | "
            f"SOL ${pool['sol_price_usd']:.4f} | "
            f"Liquidity ${pool['liquidity_usd']:,.0f}"
        )


def main():
    print("=" * 48)
    print("AFRIPLEX AUTOTRADER v2.5")
    print("SOL MARKET INTELLIGENCE")
    print("=" * 48)

    errors = []

    try:
        collect_candles()
    except Exception as e:
        errors.append(f"Candle collection: {e}")
        print("Candle error:", e)

    time.sleep(1)

    try:
        collect_pools()
    except Exception as e:
        errors.append(f"Pool collection: {e}")
        print("Pool error:", e)

    print("\n" + "=" * 48)

    if errors:
        print("COLLECTION COMPLETED WITH ERRORS")
        for error in errors:
            print("-", error)
    else:
        print("MARKET DATA COLLECTION SUCCESSFUL")

    print("No wallet connected.")
    print("No trades executed.")
    print("=" * 48)


if __name__ == "__main__":
    main()
