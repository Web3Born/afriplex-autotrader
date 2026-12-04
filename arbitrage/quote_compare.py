import requests
import time
from rich.console import Console
from rich.table import Table

console = Console()

JUPITER = "https://api.jup.ag/swap/v2/order"
RAYDIUM = "https://transaction-v1.raydium.io/compute/swap-base-in"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

START_USDC = 1_000_000

def jupiter_quote(source, destination, amount):
    response = requests.get(
        JUPITER,
        params={
            "inputMint": source,
            "outputMint": destination,
            "amount": str(amount)
        },
        timeout=30
    )
    response.raise_for_status()
    data = response.json()
    return int(data["outAmount"])

def raydium_quote(source, destination, amount):
    response = requests.get(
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
    response.raise_for_status()
    data = response.json()

    if not data.get("success"):
        raise ValueError(str(data))

    return int(data["data"]["outputAmount"])

def round_trip(name, quote):
    sol_received = quote(USDC, SOL, START_USDC)
    time.sleep(2.2)

    usdc_received = quote(SOL, USDC, sol_received)

    return {
        "name": name,
        "sol": sol_received / 1e9,
        "usdc": usdc_received / 1e6,
        "difference": usdc_received - START_USDC
    }

def main():
    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Cross-Route Tester v0.6[/yellow]\n")

    results = []

    for name, quote in [
        ("Raydium", raydium_quote),
        ("Jupiter", jupiter_quote)
    ]:
        try:
            console.print(f"Testing {name}...")

            result = round_trip(name, quote)
            results.append(result)

        except Exception as error:
            console.print(f"[red]{name}: {error}[/red]")

        time.sleep(2.5)

    table = Table(title="USDC Round-Trip Comparison")
    table.add_column("Route")
    table.add_column("SOL Received")
    table.add_column("USDC Back")
    table.add_column("Net USDC")

    for r in results:
        table.add_row(
            r["name"],
            f"{r['sol']:.9f}",
            f"{r['usdc']:.6f}",
            f"{r['difference'] / 1e6:+.6f}"
        )

    console.print(table)

    console.print(
        "\n[dim]Read-only quotes. "
        "No transactions executed.[/dim]"
    )

if __name__ == "__main__":
    main()
