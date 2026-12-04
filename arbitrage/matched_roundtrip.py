import csv
import os
import time
import requests

from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

START_USDC = 1_000_000
ROUNDS = 5

OUTPUT = "data/matched_roundtrip.csv"

last_jupiter_request = 0

FIELDS = [
    "timestamp_utc",
    "round",
    "route",
    "starting_usdc",
    "sol_received",
    "final_usdc",
    "net_usdc",
    "return_pct",
    "first_quote_seconds",
    "second_quote_seconds",
    "leg_time_gap_seconds",
    "status"
]


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def quote(provider, input_mint, output_mint, amount):
    global last_jupiter_request

    if provider == "Jupiter":
        wait = 2.2 - (time.monotonic() - last_jupiter_request)
        if wait > 0:
            time.sleep(wait)
        url = JUP
        last_jupiter_request = time.monotonic()
    else:
        url = RAY

    params = {
        "inputMint": input_mint,
        "outputMint": output_mint,
        "amount": str(amount)
    }

    if provider == "Raydium":
        params["slippageBps"] = 50
        params["txVersion"] = "V0"

    start = time.monotonic()
    response_time = None

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    elapsed = time.monotonic() - start
    response_time = time.monotonic()

    if provider == "Jupiter":
        output = data.get("outAmount")
        if not output:
            raise ValueError("Jupiter returned no output")
    else:
        if not data.get("success"):
            raise ValueError(str(data))
        output = data["data"]["outputAmount"]

    return int(output), elapsed, response_time


def append_result(row):
    new_file = not os.path.exists(OUTPUT)

    with open(OUTPUT, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)


def simulate(route, first_provider, second_provider, round_number):
    print(f"\n{route}")

    try:
        sol, first_time, first_response = quote(
            first_provider, USDC, SOL, START_USDC
        )

        print("SOL received:", sol / 1_000_000_000)

        final, second_time, second_response = quote(
            second_provider, SOL, USDC, sol
        )

        net = final - START_USDC
        return_pct = net / START_USDC * 100
        gap = abs(second_response - first_response)

        row = {
            "timestamp_utc": utc_now(),
            "round": round_number,
            "route": route,
            "starting_usdc": START_USDC / 1_000_000,
            "sol_received": sol / 1_000_000_000,
            "final_usdc": final / 1_000_000,
            "net_usdc": net / 1_000_000,
            "return_pct": round(return_pct, 6),
            "first_quote_seconds": round(first_time, 4),
            "second_quote_seconds": round(second_time, 4),
            "leg_time_gap_seconds": round(gap, 4),
            "status": "SUCCESS"
        }

        print("Final USDC:", final / 1_000_000)
        print("Net:", f"{net / 1_000_000:+.6f}", "USDC")
        print("Return:", f"{return_pct:+.6f}%")
        print("Quote response gap:", round(gap, 3), "seconds")

    except Exception as error:
        print("ERROR:", error)

        row = {
            "timestamp_utc": utc_now(),
            "round": round_number,
            "route": route,
            "starting_usdc": START_USDC / 1_000_000,
            "sol_received": "",
            "final_usdc": "",
            "net_usdc": "",
            "return_pct": "",
            "first_quote_seconds": "",
            "second_quote_seconds": "",
            "leg_time_gap_seconds": "",
            "status": "FAILED"
        }

    append_result(row)
    return row


def main():
    os.makedirs("data", exist_ok=True)

    routes = [
        ("Raydium -> Jupiter", "Raydium", "Jupiter"),
        ("Jupiter -> Raydium", "Jupiter", "Raydium"),
        ("Raydium -> Raydium", "Raydium", "Raydium"),
        ("Jupiter -> Jupiter", "Jupiter", "Jupiter")
    ]

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v1.7")
    print("MATCHED-AMOUNT ROUND-TRIP SIMULATOR")
    print("=" * 55)

    results = []

    for number in range(1, ROUNDS + 1):
        print(f"\nROUND {number}/{ROUNDS}")

        for route, first, second in routes:
            row = simulate(route, first, second, number)
            results.append(row)
            time.sleep(0.5)

    print("\n" + "=" * 55)
    print("SUMMARY")
    print("=" * 55)

    for route, _, _ in routes:
        selected = [
            r for r in results
            if r["route"] == route and r["status"] == "SUCCESS"
        ]

        returns = [float(r["return_pct"]) for r in selected]

        print("\n", route)
        print("Successful:", len(returns), "/", ROUNDS)

        if returns:
            print("Average return:", round(sum(returns) / len(returns), 6), "%")
            print("Positive rounds:", sum(x > 0 for x in returns))
            print("Negative rounds:", sum(x < 0 for x in returns))

    print("\nSaved:", OUTPUT)
    print("No transactions executed.")


if __name__ == "__main__":
    main()
