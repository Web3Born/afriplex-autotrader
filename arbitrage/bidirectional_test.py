import requests
import time

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

START = 1_000_000
JUP = "https://api.jup.ag/swap/v2/order"
RAY = "https://transaction-v1.raydium.io/compute/swap-base-in"

def jupiter(input_mint, output_mint, amount):
    r = requests.get(
        JUP,
        params={
            "inputMint": input_mint,
            "outputMint": output_mint,
            "amount": str(amount)
        },
        timeout=30
    )
    r.raise_for_status()
    return r.json()

def raydium(input_mint, output_mint, amount):
    r = requests.get(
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
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(data)
    return data["data"]

def report(name, final_amount):
    difference = final_amount - START
    percent = difference / START * 100

    print(f"\n{name}")
    print("Starting USDC: 1.000000")
    print(f"Final USDC:    {final_amount / 1_000_000:.6f}")
    print(f"Difference:    {difference / 1_000_000:+.6f} USDC")
    print(f"Return:        {percent:+.5f}%")

print("AFRIPLEX AUTOTRADER")
print("BIDIRECTIONAL ROUND-TRIP TEST")
print("Quote-only | No transactions executed")

try:
    # Route A: Raydium buys SOL, Jupiter sells SOL
    print("\nTesting Route A...")
    buy_a = raydium(USDC, SOL, START)
    sol_a = int(buy_a["outputAmount"])

    time.sleep(2.2)
    sell_a = jupiter(SOL, USDC, sol_a)
    final_a = int(sell_a["outAmount"])

    report("RAYDIUM -> JUPITER", final_a)
    print("SOL received:", sol_a)
    print("Jupiter router:", sell_a.get("router"))

    # Route B: Jupiter buys SOL, Raydium sells SOL
    print("\nTesting Route B...")
    time.sleep(2.2)
    buy_b = jupiter(USDC, SOL, START)
    sol_b = int(buy_b["outAmount"])

    sell_b = raydium(SOL, USDC, sol_b)
    final_b = int(sell_b["outputAmount"])

    report("JUPITER -> RAYDIUM", final_b)
    print("SOL received:", sol_b)

except Exception as e:
    print("\nTEST ERROR:", e)

print("\nCompleted. No wallet or transactions used.")
