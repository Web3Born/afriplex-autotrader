import csv
import os
import time
import random
import statistics
import requests

from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

START_USDC = 1_000_000
ROUNDS = 30
JUPITER_INTERVAL = 2.2

OUTPUT = "data/controlled_research_v1_8.csv"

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
    "between_legs_seconds",
    "total_route_seconds",
    "status"
]


def now():
    return datetime.now(timezone.utc).isoformat()


def quote(provider, input_mint, output_mint, amount):
    global last_jupiter_request

    if provider == "Jupiter":
        wait = JUPITER_INTERVAL - (
            time.monotonic() - last_jupiter_request
        )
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

    request_start = time.monotonic()

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()
    data = response.json()

    response_end = time.monotonic()
    elapsed = response_end - request_start

    if provider == "Jupiter":
        output = data.get("outAmount")
        if not output:
            raise ValueError("Jupiter returned no output amount")
    else:
        if not data.get("success"):
            raise ValueError("Raydium quote unsuccessful")
        output = data["data"]["outputAmount"]

    return int(output), elapsed, request_start, response_end


def append_row(row):
    new_file = not os.path.exists(OUTPUT)

    with open(OUTPUT, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)

        if new_file:
            writer.writeheader()

        writer.writerow(row)


def simulate(route, first_provider, second_provider, round_number):
    print("\n" + route)

    route_start = time.monotonic()

    try:
        sol, first_duration, first_start, first_end = quote(
            first_provider, USDC, SOL, START_USDC
        )

        final, second_duration, second_start, second_end = quote(
            second_provider, SOL, USDC, sol
        )

        net = final - START_USDC
        return_pct = net / START_USDC * 100

        between_legs = max(0, second_start - first_end)
        total_duration = second_end - route_start

        row = {
            "timestamp_utc": now(),
            "round": round_number,
            "route": route,
            "starting_usdc": START_USDC / 1_000_000,
            "sol_received": sol / 1_000_000_000,
            "final_usdc": final / 1_000_000,
            "net_usdc": net / 1_000_000,
            "return_pct": round(return_pct, 6),
            "first_quote_seconds": round(first_duration, 4),
            "second_quote_seconds": round(second_duration, 4),
            "between_legs_seconds": round(between_legs, 4),
            "total_route_seconds": round(total_duration, 4),
            "status": "SUCCESS"
        }

        print("Final USDC:", row["final_usdc"])
        print("Net:", f'{row["net_usdc"]:+.6f}', "USDC")
        print("Return:", f'{return_pct:+.6f}%')
        print("Between legs:", round(between_legs, 3), "seconds")

    except Exception as error:
        print("ERROR:", error)

        row = {
            "timestamp_utc": now(),
            "round": round_number,
            "route": route,
            "starting_usdc": START_USDC / 1_000_000,
            "sol_received": "",
            "final_usdc": "",
            "net_usdc": "",
            "return_pct": "",
            "first_quote_seconds": "",
            "second_quote_seconds": "",
            "between_legs_seconds": "",
            "total_route_seconds": "",
            "status": "FAILED"
        }

    append_row(row)
    return row


def main():
    os.makedirs("data", exist_ok=True)

    routes = [
        ("Raydium -> Jupiter", "Raydium", "Jupiter"),
        ("Jupiter -> Raydium", "Jupiter", "Raydium"),
        ("Raydium -> Raydium", "Raydium", "Raydium"),
        ("Jupiter -> Jupiter", "Jupiter", "Jupiter")
    ]

    results = []

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v1.8")
    print("CONTROLLED ROUTE RESEARCH")
    print("=" * 55)
    print("Starting amount: 1 USDC")
    print("Rounds:", ROUNDS)
    print("Route order: randomized")
    print("Execution: READ ONLY")

    for number in range(1, ROUNDS + 1):
        print(f"\n========== ROUND {number}/{ROUNDS} ==========")

        round_routes = routes.copy()
        random.shuffle(round_routes)

        for route, first, second in round_routes:
            result = simulate(route, first, second, number)
            results.append(result)
            time.sleep(0.5)

    print("\n" + "=" * 55)
    print("FINAL RESEARCH SUMMARY")
    print("=" * 55)

    for route, _, _ in routes:
        selected = [
            r for r in results
            if r["route"] == route and r["status"] == "SUCCESS"
        ]

        returns = [float(r["return_pct"]) for r in selected]

        print("\n" + route)
        print("Successful:", len(returns), "/", ROUNDS)

        if returns:
            print("Average:", round(statistics.mean(returns), 6), "%")
            print("Median:", round(statistics.median(returns), 6), "%")
            print("Best:", round(max(returns), 6), "%")
            print("Worst:", round(min(returns), 6), "%")
            print("Positive:", sum(x > 0 for x in returns))
            print("Negative:", sum(x < 0 for x in returns))
            print("Break-even:", sum(x == 0 for x in returns))

    print("\nSaved:", OUTPUT)
    print("No transactions executed.")


if __name__ == "__main__":
    main()
