import requests
import time
import csv
import os
import statistics
from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

START = 1_000_000
ROUNDS = 20

JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

CSV_FILE = "data/same_provider_benchmark.csv"

os.makedirs("data", exist_ok=True)
session = requests.Session()

def jupiter(input_mint, output_mint, amount):
    try:
        response = session.get(
            JUP,
            params={
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": str(amount)
            },
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    finally:
        time.sleep(2.2)

def raydium(input_mint, output_mint, amount):
    response = session.get(
        RAY,
        params={
            "inputMint": input_mint,
            "outputMint": output_mint,
            "amount": str(amount),
            "slippageBps": 50,
            "txVersion": "V0"
        },
        timeout=30
    )
    response.raise_for_status()

    data = response.json()

    if not data.get("success"):
        raise RuntimeError(str(data))

    return data["data"]

def get_quote(provider, input_mint, output_mint, amount):
    if provider == "Jupiter":
        data = jupiter(input_mint, output_mint, amount)
        return int(data["outAmount"])

    data = raydium(input_mint, output_mint, amount)
    return int(data["outputAmount"])

def run_route(name, buy_provider, sell_provider):
    try:
        sol_amount = get_quote(
            buy_provider, USDC, SOL, START
        )

        final_amount = get_quote(
            sell_provider, SOL, USDC, sol_amount
        )

        difference = final_amount - START

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "route": name,
            "buy_provider": buy_provider,
            "sell_provider": sell_provider,
            "status": "SUCCESS",
            "starting_usdc": START / 1_000_000,
            "sol_received": sol_amount,
            "final_usdc": final_amount / 1_000_000,
            "net_usdc": difference / 1_000_000,
            "return_pct": difference / START * 100,
            "error": ""
        }

    except Exception as error:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "route": name,
            "buy_provider": buy_provider,
            "sell_provider": sell_provider,
            "status": "ERROR",
            "starting_usdc": START / 1_000_000,
            "sol_received": "",
            "final_usdc": "",
            "net_usdc": "",
            "return_pct": "",
            "error": str(error)[:300]
        }

fields = [
    "timestamp", "route", "buy_provider", "sell_provider",
    "status", "starting_usdc", "sol_received",
    "final_usdc", "net_usdc", "return_pct", "error"
]

routes = [
    ("Raydium -> Raydium", "Raydium", "Raydium"),
    ("Jupiter -> Jupiter", "Jupiter", "Jupiter"),
    ("Raydium -> Jupiter", "Raydium", "Jupiter"),
    ("Jupiter -> Raydium", "Jupiter", "Raydium")
]

results = []

print("=" * 52)
print("AFRIPLEX AUTOTRADER v1.1")
print("SAME-PROVIDER BENCHMARK")
print(f"Rounds: {ROUNDS} | Routes: {len(routes)}")
print("Starting amount: 1 USDC per route")
print("QUOTE ONLY - NO TRANSACTIONS")
print("=" * 52)

with open(CSV_FILE, "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()

    for round_number in range(1, ROUNDS + 1):
        print(f"\nROUND {round_number}/{ROUNDS}")

        for name, buyer, seller in routes:
            result = run_route(name, buyer, seller)
            results.append(result)
            writer.writerow(result)
            file.flush()

            if result["status"] == "SUCCESS":
                print(
                    f"{name}: {result['return_pct']:+.5f}% "
                    f"| Final: {result['final_usdc']:.6f} USDC"
                )
            else:
                print(f"{name}: ERROR | {result['error']}")

print("\n" + "=" * 52)
print("BENCHMARK SUMMARY")
print("=" * 52)

for name, _, _ in routes:
    successful = [
        r for r in results
        if r["route"] == name and r["status"] == "SUCCESS"
    ]

    values = [r["return_pct"] for r in successful]

    print(f"\n{name}")
    print(f"Successful: {len(values)}/{ROUNDS}")

    if values:
        wins = sum(v > 0 for v in values)
        losses = sum(v < 0 for v in values)
        breakeven = sum(v == 0 for v in values)

        print(f"Positive: {wins}")
        print(f"Negative: {losses}")
        print(f"Break-even: {breakeven}")
        print(f"Average: {statistics.mean(values):+.5f}%")
        print(f"Median: {statistics.median(values):+.5f}%")
        print(f"Best: {max(values):+.5f}%")
        print(f"Worst: {min(values):+.5f}%")

print("\nCSV saved:", CSV_FILE)
print("Benchmark complete. No transactions executed.")
