import csv
import json
import os
import time
import requests

from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

JUPITER = "https://api.jup.ag/swap/v2/order"
RAYDIUM = "https://transaction-v1.raydium.io/compute/swap-base-in"

AMOUNT = 10_000_000
MAX_TIME_GAP_SECONDS = 5

DATA = "data"
RAW = os.path.join(DATA, "raw_quotes")

OBSERVATIONS = os.path.join(DATA, "timing_observations.csv")
COMPARISONS = os.path.join(DATA, "timing_comparisons.csv")

OBS_FIELDS = [
    "timestamp_utc",
    "provider",
    "request_start",
    "response_time",
    "elapsed_seconds",
    "input_amount",
    "output_amount",
    "output_sol",
    "price_usdc_per_sol",
    "router",
    "price_impact",
    "status"
]

COMPARE_FIELDS = [
    "timestamp_utc",
    "jupiter_price",
    "raydium_price",
    "price_difference_pct",
    "response_gap_seconds",
    "comparison_status"
]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def append_csv(filename, fields, row):
    new_file = not os.path.exists(filename)

    with open(filename, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        if new_file:
            writer.writeheader()

        writer.writerow(row)


def collect(provider):
    url = JUPITER if provider == "Jupiter" else RAYDIUM

    params = {
        "inputMint": SOL,
        "outputMint": USDC,
        "amount": str(AMOUNT)
    }

    if provider == "Raydium":
        params["slippageBps"] = 50
        params["txVersion"] = "V0"

    start = time.time()
    request_start = utc_now()

    row = {
        "timestamp_utc": "",
        "provider": provider,
        "request_start": request_start,
        "response_time": "",
        "elapsed_seconds": "",
        "input_amount": AMOUNT,
        "output_amount": "",
        "output_sol": "",
        "price_usdc_per_sol": "",
        "router": "",
        "price_impact": "",
        "status": "FAILED"
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        response_time = utc_now()
        elapsed = time.time() - start

        if provider == "Jupiter":
            output = data.get("outAmount")

            if not output:
                raise ValueError("Jupiter returned no output amount")

            output_amount = int(output)
            router = data.get("router", "")
            impact = data.get("priceImpact", "")

        else:
            if not data.get("success"):
                raise ValueError(str(data))

            details = data["data"]
            output_amount = int(details["outputAmount"])
            router = "Raydium"
            impact = details.get("priceImpactPct", "")

        # USDC has 6 decimals; SOL has 9 decimals.
        output_sol = output_amount / 1_000_000
        input_sol = AMOUNT / 1_000_000_000

        price = output_sol / input_sol

        row.update({
            "timestamp_utc": response_time,
            "response_time": response_time,
            "elapsed_seconds": round(elapsed, 4),
            "output_amount": output_amount,
            "output_sol": output_sol,
            "price_usdc_per_sol": round(price, 8),
            "router": router,
            "price_impact": impact,
            "status": "SUCCESS"
        })

        os.makedirs(RAW, exist_ok=True)

        filename = (
            provider.lower() + "_" +
            response_time.replace(":", "-") + ".json"
        )

        with open(os.path.join(RAW, filename), "w") as f:
            json.dump(data, f, indent=2)

        print(
            provider,
            "| price:", round(price, 6),
            "USDC/SOL | response:", round(elapsed, 3), "seconds"
        )

    except Exception as error:
        print(provider, "| ERROR:", error)

    append_csv(OBSERVATIONS, OBS_FIELDS, row)
    return row


def compare(jupiter, raydium):
    if jupiter["status"] != "SUCCESS":
        print("Comparison skipped: Jupiter quote failed")
        return

    if raydium["status"] != "SUCCESS":
        print("Comparison skipped: Raydium quote failed")
        return

    gap = abs(
        time_difference(
            jupiter["response_time"],
            raydium["response_time"]
        )
    )

    j_price = float(jupiter["price_usdc_per_sol"])
    r_price = float(raydium["price_usdc_per_sol"])

    difference = (
        (r_price - j_price) / j_price
    ) * 100

    status = (
        "CLOSE_TIMED_QUOTES"
        if gap <= MAX_TIME_GAP_SECONDS
        else "TIMING_GAP_TOO_LARGE"
    )

    row = {
        "timestamp_utc": utc_now(),
        "jupiter_price": j_price,
        "raydium_price": r_price,
        "price_difference_pct": round(difference, 6),
        "response_gap_seconds": round(gap, 4),
        "comparison_status": status
    }

    append_csv(COMPARISONS, COMPARE_FIELDS, row)

    print("\nPRICE COMPARISON")
    print("Jupiter:", j_price)
    print("Raydium:", r_price)
    print("Difference:", round(difference, 6), "%")
    print("Response time gap:", round(gap, 4), "seconds")
    print("Status:", status)


def time_difference(first, second):
    a = datetime.fromisoformat(first)
    b = datetime.fromisoformat(second)
    return (b - a).total_seconds()


def main():
    os.makedirs(DATA, exist_ok=True)

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v1.4")
    print("MARKET TIMING ANALYZER")
    print("=" * 55)

    print("\nCollecting Jupiter quote...")
    jupiter = collect("Jupiter")

    # Respect Jupiter's keyless API rate limit.
    time.sleep(2.2)

    print("\nCollecting Raydium quote...")
    raydium = collect("Raydium")

    compare(jupiter, raydium)

    print("\nFiles:")
    print(OBSERVATIONS)
    print(COMPARISONS)
    print("\nRead-only research. No transactions executed.")


if __name__ == "__main__":
    main()
