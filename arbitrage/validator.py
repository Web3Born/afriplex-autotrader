import requests
import time
import csv
import os
from datetime import datetime, timezone
from statistics import median
from rich.console import Console
from rich.table import Table

console = Console()

JUPITER = "https://api.jup.ag/swap/v2/order"
RAYDIUM = "https://transaction-v1.raydium.io/compute/swap-base-in"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

START_USDC = 1_000_000
ROUNDS = 5

def quote_jupiter(source, destination, amount):
    r = requests.get(
        JUPITER,
        params={
            "inputMint": source,
            "outputMint": destination,
            "amount": str(amount)
        },
        timeout=30
    )
    r.raise_for_status()
    data = r.json()
    return int(data["outAmount"])

def quote_raydium(source, destination, amount):
    r = requests.get(
        RAYDIUM,
        params={
            "inputMint": source,
            "outputMint": destination,
            "amount": str(amount),
            "slippageBps": 50,
            "txVersion": "V0"
        },
        timeout=30
    )
    r.raise_for_status()
    data = r.json()

    if not data.get("success"):
        raise ValueError(str(data))

    return int(data["data"]["outputAmount"])

def test_route(name, buy, sell):
    sol = buy(USDC, SOL, START_USDC)

    time.sleep(2.2)

    final_usdc = sell(SOL, USDC, sol)

    profit = (final_usdc - START_USDC) / START_USDC * 100

    return {
        "route": name,
        "sol": sol / 1e9,
        "final_usdc": final_usdc / 1e6,
        "profit_pct": profit
    }

def classify(profit):
    if profit < 0:
        return "REJECT"
    elif profit < 0.1:
        return "TOO SMALL"
    elif profit < 0.5:
        return "MONITOR"
    return "INVESTIGATE"

def main():
    os.makedirs("data", exist_ok=True)

    path = "data/validation_history.csv"
    exists = os.path.exists(path)

    routes = [
        ("Raydium -> Jupiter",
         quote_raydium, quote_jupiter),
        ("Jupiter -> Raydium",
         quote_jupiter, quote_raydium)
    ]

    results = []

    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Opportunity Validator v0.8[/yellow]")
    console.print(f"Testing {ROUNDS} rounds...\n")

    with open(path, "a", newline="") as file:
        writer = csv.writer(file)

        if not exists:
            writer.writerow([
                "timestamp", "round", "route",
                "sol_received", "final_usdc",
                "profit_percent", "decision"
            ])

        for round_no in range(1, ROUNDS + 1):
            console.print(f"[cyan]Round {round_no}/{ROUNDS}[/cyan]")

            for name, buy, sell in routes:
                try:
                    result = test_route(name, buy, sell)
                    decision = classify(result["profit_pct"])

                    result["round"] = round_no
                    results.append(result)

                    writer.writerow([
                        datetime.now(timezone.utc).isoformat(),
                        round_no,
                        name,
                        result["sol"],
                        result["final_usdc"],
                        result["profit_pct"],
                        decision
                    ])
                    file.flush()

                    console.print(
                        f"{name}: {result['profit_pct']:+.5f}% "
                        f"| {decision}"
                    )

                except Exception as error:
                    console.print(
                        f"[red]{name}: {error}[/red]"
                    )

                time.sleep(2.5)

    if not results:
        console.print("[red]No successful tests.[/red]")
        return

    table = Table(title="Validation Summary")
    table.add_column("Route")
    table.add_column("Tests")
    table.add_column("Positive")
    table.add_column("Median Return")
    table.add_column("Decision")

    for name, _, _ in routes:
        samples = [
            r["profit_pct"] for r in results
            if r["route"] == name
        ]

        if not samples:
            continue

        positive = sum(x > 0 for x in samples)
        med = median(samples)

        if positive == len(samples) and med >= 0.5:
            decision = "INVESTIGATE"
        elif positive >= 3 and med >= 0.1:
            decision = "MONITOR"
        else:
            decision = "NOT VALIDATED"

        table.add_row(
            name,
            str(len(samples)),
            str(positive),
            f"{med:+.5f}%",
            decision
        )

    console.print("\n")
    console.print(table)

    console.print(
        f"\n[green]History saved: {path}[/green]"
    )
    console.print(
        "\n[dim]Quoted results only. No execution. "
        "Network costs, priority fees, execution risk "
        "and possible shared liquidity are not fully "
        "accounted for.[/dim]"
    )

if __name__ == "__main__":
    main()
