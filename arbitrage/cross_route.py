import requests
import time
from rich.console import Console
from rich.table import Table

console = Console()

JUPITER = "https://api.jup.ag/swap/v2/order"
RAYDIUM = "https://transaction-v1.raydium.io/compute/swap-base-in"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

START = 1_000_000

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
    return int(r.json()["outAmount"])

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
        raise ValueError(data)

    return int(data["data"]["outputAmount"])

def test(name, buy, sell):
    sol = buy(USDC, SOL, START)

    time.sleep(2.5)

    usdc = sell(SOL, USDC, sol)

    return {
        "name": name,
        "sol": sol / 1e9,
        "usdc": usdc / 1e6,
        "profit": (usdc - START) / 1e6
    }

def main():
    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Cross-Route Scanner v0.7[/yellow]\n")

    routes = [
        ("Raydium -> Jupiter",
         quote_raydium, quote_jupiter),
        ("Jupiter -> Raydium",
         quote_jupiter, quote_raydium)
    ]

    table = Table(title="Cross-Route Results")
    table.add_column("Route")
    table.add_column("SOL")
    table.add_column("Final USDC")
    table.add_column("Net USDC")

    for name, buy, sell in routes:
        try:
            result = test(name, buy, sell)

            profit = result["profit"]

            color = "green" if profit > 0 else "red"

            table.add_row(
                name,
                f"{result['sol']:.9f}",
                f"{result['usdc']:.6f}",
                f"[{color}]{profit:+.6f}[/{color}]"
            )

        except Exception as error:
            console.print(
                f"[red]{name}: {error}[/red]"
            )

        time.sleep(2.5)

    console.print(table)

    console.print(
        "\n[dim]Indicative quotes only. "
        "No transaction execution.[/dim]"
    )

if __name__ == "__main__":
    main()
