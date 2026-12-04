import requests
import time
import csv
import os
from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

SIZES = [1, 5, 10]

JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

session = requests.Session()
os.makedirs("data", exist_ok=True)

def jupiter(i, o, amount):
    try:
        r = session.get(JUP, params={
            "inputMint": i,
            "outputMint": o,
            "amount": str(amount)
        }, timeout=30)
        r.raise_for_status()
        return int(r.json()["outAmount"])
    finally:
        time.sleep(2.2)

def raydium(i, o, amount):
    r = session.get(RAY, params={
        "inputMint": i,
        "outputMint": o,
        "amount": str(amount),
        "slippageBps": 50,
        "txVersion": "V0"
    }, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(data)
    return int(data["data"]["outputAmount"])

def quote(provider, i, o, amount):
    if provider == "Jupiter":
        return jupiter(i, o, amount)
    return raydium(i, o, amount)

routes = [
    ("Raydium API -> Raydium API", "Raydium", "Raydium"),
    ("Jupiter API -> Jupiter API", "Jupiter", "Jupiter"),
    ("Raydium API -> Jupiter API", "Raydium", "Jupiter"),
    ("Jupiter API -> Raydium API", "Jupiter", "Raydium")
]

filename = "data/size_sensitivity.csv"
fields = [
    "timestamp", "start_usdc", "route",
    "sol_received", "final_usdc", "net_usdc",
    "return_pct", "status", "error"
]

print("AFRIPLEX AUTOTRADER v1.2")
print("TRADE-SIZE SENSITIVITY")
print("Quote-only. No transactions.")

with open(filename, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for size in SIZES:
        start = size * 1_000_000
        print(f"\nSTARTING SIZE: {size} USDC")

        for name, buyer, seller in routes:
            try:
                sol = quote(buyer, USDC, SOL, start)
                final = quote(seller, SOL, USDC, sol)

                net = final - start
                pct = net / start * 100

                row = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "start_usdc": size,
                    "route": name,
                    "sol_received": sol,
                    "final_usdc": final / 1_000_000,
                    "net_usdc": net / 1_000_000,
                    "return_pct": pct,
                    "status": "SUCCESS",
                    "error": ""
                }

                print(
                    f"{name}: {pct:+.5f}% | "
                    f"Final: {final / 1_000_000:.6f} USDC"
                )

            except Exception as e:
                row = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "start_usdc": size,
                    "route": name,
                    "sol_received": "",
                    "final_usdc": "",
                    "net_usdc": "",
                    "return_pct": "",
                    "status": "ERROR",
                    "error": str(e)[:300]
                }
                print(f"{name}: ERROR - {e}")

            writer.writerow(row)
            f.flush()

print("\nSaved:", filename)
print("Test complete. No transactions executed.")
