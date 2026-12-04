import csv
import os
import time
import statistics
import requests

from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

ROUNDS = 10
MAX_GAP = 5.0

SOL_AMOUNT = 10_000_000       # 0.01 SOL
USDC_AMOUNT = 1_000_000       # 1 USDC

OBS_FILE = "data/bidirectional_market_observations.csv"
COMP_FILE = "data/bidirectional_market_comparisons.csv"

last_jupiter_request = 0

OBS_FIELDS = [
    "timestamp_utc", "round", "provider", "direction",
    "input_amount", "output_amount", "output_value",
    "response_seconds", "status"
]

COMP_FIELDS = [
    "timestamp_utc", "round", "direction",
    "jupiter_output", "raydium_output",
    "raydium_difference_pct", "response_gap_seconds",
    "comparison_status"
]


def now():
    return datetime.now(timezone.utc).isoformat()


def save_csv(filename, fields, row):
    new_file = not os.path.exists(filename)

    with open(filename, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        if new_file:
            writer.writeheader()

        writer.writerow(row)


def get_quote(provider, direction, amount, round_number):
    global last_jupiter_request

    if provider == "Jupiter":
        wait = 2.2 - (time.monotonic() - last_jupiter_request)
        if wait > 0:
            time.sleep(wait)

        url = JUP
        last_jupiter_request = time.monotonic()
    else:
        url = RAY

    if direction == "SOL_TO_USDC":
        input_mint = SOL
        output_mint = USDC
        divisor = 1_000_000
    else:
        input_mint = USDC
        output_mint = SOL
        divisor = 1_000_000_000

    params = {
        "inputMint": input_mint,
        "outputMint": output_mint,
        "amount": str(amount)
    }

    if provider == "Raydium":
        params["slippageBps"] = 50
        params["txVersion"] = "V0"

    started = time.monotonic()

    result = {
        "provider": provider,
        "direction": direction,
        "timestamp": "",
        "output": None,
        "output_value": None,
        "elapsed": None,
        "status": "FAILED"
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        if provider == "Jupiter":
            output = data.get("outAmount")
            if not output:
                raise ValueError("Jupiter returned no output")
        else:
            if not data.get("success"):
                raise ValueError(str(data))
            output = data["data"]["outputAmount"]

        output = int(output)
        elapsed = time.monotonic() - started
        timestamp = now()

        result.update({
            "timestamp": timestamp,
            "output": output,
            "output_value": output / divisor,
            "elapsed": elapsed,
            "status": "SUCCESS"
        })

        print(
            provider, direction,
            "| output:", result["output_value"],
            "| response:", round(elapsed, 3), "seconds"
        )

    except Exception as error:
        print(provider, direction, "| ERROR:", error)

    save_csv(OBS_FILE, OBS_FIELDS, {
        "timestamp_utc": result["timestamp"],
        "round": round_number,
        "provider": provider,
        "direction": direction,
        "input_amount": amount,
        "output_amount": result["output"] or "",
        "output_value": result["output_value"] or "",
        "response_seconds": result["elapsed"] or "",
        "status": result["status"]
    })

    return result


def compare(round_number, direction, jup, ray):
    if jup["status"] != "SUCCESS" or ray["status"] != "SUCCESS":
        print("Comparison skipped: quote failure")
        return None

    a = datetime.fromisoformat(jup["timestamp"])
    b = datetime.fromisoformat(ray["timestamp"])
    gap = abs((b - a).total_seconds())

    difference = (
        (ray["output_value"] - jup["output_value"])
        / jup["output_value"] * 100
    )

    status = "CLOSE_TIMED_QUOTES" if gap <= MAX_GAP else "TIMING_GAP_TOO_LARGE"

    row = {
        "timestamp_utc": now(),
        "round": round_number,
        "direction": direction,
        "jupiter_output": jup["output_value"],
        "raydium_output": ray["output_value"],
        "raydium_difference_pct": round(difference, 6),
        "response_gap_seconds": round(gap, 4),
        "comparison_status": status
    }

    save_csv(COMP_FILE, COMP_FIELDS, row)

    print(
        direction,
        "| Raydium difference:", round(difference, 6), "%",
        "| gap:", round(gap, 3), "seconds",
        "|", status
    )

    return row


def main():
    os.makedirs("data", exist_ok=True)

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v1.6")
    print("BIDIRECTIONAL MARKET ANALYZER")
    print("=" * 55)

    all_results = []

    for number in range(1, ROUNDS + 1):
        print(f"\nROUND {number}/{ROUNDS}")

        # Direction 1: SOL -> USDC
        j1 = get_quote("Jupiter", "SOL_TO_USDC", SOL_AMOUNT, number)
        r1 = get_quote("Raydium", "SOL_TO_USDC", SOL_AMOUNT, number)
        result1 = compare(number, "SOL_TO_USDC", j1, r1)

        if result1:
            all_results.append(result1)

        # Direction 2: USDC -> SOL
        j2 = get_quote("Jupiter", "USDC_TO_SOL", USDC_AMOUNT, number)
        r2 = get_quote("Raydium", "USDC_TO_SOL", USDC_AMOUNT, number)
        result2 = compare(number, "USDC_TO_SOL", j2, r2)

        if result2:
            all_results.append(result2)

        time.sleep(1)

    print("\n" + "=" * 55)
    print("V1.6 SUMMARY")
    print("=" * 55)

    for direction in ["SOL_TO_USDC", "USDC_TO_SOL"]:
        selected = [
            x for x in all_results
            if x["direction"] == direction
            and x["comparison_status"] == "CLOSE_TIMED_QUOTES"
        ]

        differences = [
            float(x["raydium_difference_pct"]) for x in selected
        ]

        print("\n", direction)
        print("Close-timed comparisons:", len(selected))

        if differences:
            print("Average difference:", round(statistics.mean(differences), 6), "%")
            print("Median difference:", round(statistics.median(differences), 6), "%")
            print("Raydium higher:", sum(x > 0 for x in differences))
            print("Jupiter higher:", sum(x < 0 for x in differences))
        else:
            print("No close-timed comparisons.")

    print("\nObservations:", OBS_FILE)
    print("Comparisons:", COMP_FILE)
    print("Read-only research. No transactions executed.")


if __name__ == "__main__":
    main()
