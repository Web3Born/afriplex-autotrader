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

CSV_FILE = "data/bidirectional_validation.csv"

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
        # Jupiter keyless rate limit protection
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

def route_name(provider):
    return provider.upper()

def run_route(name, buy_provider, sell_provider):
    try:
        # Buy SOL using USDC
        if buy_provider == "Raydium":
            buy = raydium(USDC, SOL, START)
            sol_amount = int(buy["outputAmount"])
        else:
            buy = jupiter(USDC, SOL, START)
            sol_amount = int(buy["outAmount"])

        # Sell the exact SOL amount back into USDC
        if sell_provider == "Raydium":
            sell = raydium(SOL, USDC, sol_amount)
            final_amount = int(sell["outputAmount"])
        else:
            sell = jupiter(SOL, USDC, sol_amount)
            final_amount = int(sell["outAmount"])

        difference = final_amount - START
        return_pct = difference / START * 100

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "route": name,
            "status": "SUCCESS",
            "starting_usdc": START / 1_000_000,
            "final_usdc": final_amount / 1_000_000,
            "net_usdc": difference / 1_000_000,
            "return_pct": return_pct,
            "buy_provider": buy_provider,
            "sell_provider": sell_provider,
            "sol_received": sol_amount,
            "error": ""
        }

    except Exception as error:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "route": name,
            "status": "ERROR",
            "starting_usdc": START / 1_000_000,
            "final_usdc": "",
            "net_usdc": "",
            "return_pct": "",
            "buy_provider": buy_provider,
            "sell_provider": sell_provider,
            "sol_received": "",
            "error": str(error)[:300]
        }

fields = [
    "timestamp", "route", "status",
    "starting_usdc", "final_usdc",
    "net_usdc", "return_pct",
    "buy_provider", "sell_provider",
    "sol_received", "error"
]

results = []

print("=" * 48)
print("AFRIPLEX AUTOTRADER v1.0")
print("BIDIRECTIONAL VALIDATION ENGINE")
print(f"Rounds: {ROUNDS} | Starting amount: 1 USDC")
print("QUOTE ONLY — NO TRANSACTIONS")
print("=" * 48)

with open(CSV_FILE, "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fields)
    writer.writeheader()

    for number in range(1, ROUNDS + 1):
        print(f"\nROUND {number}/{ROUNDS}")

        tests = [
            ("Raydium -> Jupiter", "Raydium", "Jupiter"),
            ("Jupiter -> Raydium", "Jupiter", "Raydium")
        ]

        for name, buyer, seller in tests:
            result = run_route(name, buyer, seller)
            results.append(result)
            writer.writerow(result)
            file.flush()

            if result["status"] == "SUCCESS":
                print(
                    f"{name}: "
                    f"{result['return_pct']:+.5f}% | "
                    f"Final: {result['final_usdc']:.6f} USDC"
                )
            else:
                print(f"{name}: ERROR | {result['error']}")

print("\n" + "=" * 48)
print("VALIDATION SUMMARY")
print("=" * 48)

for route in ["Raydium -> Jupiter", "Jupiter -> Raydium"]:
    successful = [
        r for r in results
        if r["route"] == route and r["status"] == "SUCCESS"
    ]

    returns = [r["return_pct"] for r in successful]

    print(f"\n{route}")
    print(f"Successful tests: {len(returns)}/{ROUNDS}")

    if returns:
        wins = sum(1 for value in returns if value > 0)
        losses = sum(1 for value in returns if value < 0)

        print(f"Positive results: {wins}")
        print(f"Negative results: {losses}")
        print(f"Average return: {statistics.mean(returns):+.5f}%")
        print(f"Median return: {statistics.median(returns):+.5f}%")
        print(f"Best return: {max(returns):+.5f}%")
        print(f"Worst return: {min(returns):+.5f}%")

print("\nCSV saved to:", CSV_FILE)
print("Validation finished. No transactions executed.")
