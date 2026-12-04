import requests
import time
import csv
import os
from datetime import datetime
from rich.console import Console
from rich.table import Table

console = Console()

API = "https://api.jup.ag/swap/v2/order"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

SIZES = [
    5_000_000,
    10_000_000,
    20_000_000
]

def get_order(amount):
    params = {
        "inputMint": SOL,
        "outputMint": USDC,
        "amount": str(amount)
    }

    response = requests.get(
        API, params=params, timeout=30
    )
    response.raise_for_status()
    return response.json()

def main():
    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Route Analyzer v0.4[/yellow]\n")

    table = Table(title="Jupiter Route Comparison")

    table.add_column("Input SOL")
    table.add_column("Output USDC")
    table.add_column("Router")
    table.add_column("Venue")
    table.add_column("Impact")

    os.makedirs("data", exist_ok=True)

    file_exists = os.path.exists(
        "data/route_samples.csv"
    )

    with open(
        "data/route_samples.csv",
        "a",
        newline=""
    ) as file:

        writer = csv.writer(file)

        if not file_exists:
            writer.writerow([
                "timestamp",
                "input_sol",
                "output_usdc",
                "router",
                "venue",
                "price_impact"
            ])

        for amount in SIZES:
            try:
                data = get_order(amount)

                input_sol = int(data["inAmount"]) / 1e9
                output_usdc = int(data["outAmount"]) / 1e6

                router = data.get("router", "Unknown")

                route = data.get("routePlan") or []

                venues = list(dict.fromkeys(
                    step.get("swapInfo", {}).get(
                        "label", "Unknown"
                    )
                    for step in route
                ))

                venue = ", ".join(venues) or "Not provided"

                impact = data.get(
                    "priceImpact", "Not provided"
                )

                table.add_row(
                    f"{input_sol:.4f}",
                    f"{output_usdc:.6f}",
                    router,
                    venue,
                    str(impact)
                )

                writer.writerow([
                    datetime.now().isoformat(),
                    input_sol,
                    output_usdc,
                    router,
                    venue,
                    impact
                ])

            except Exception as error:
                console.print(
                    f"[red]Quote failed: {error}[/red]"
                )

            time.sleep(2.2)

    console.print(table)

    console.print(
        "\n[green]Samples saved to "
        "data/route_samples.csv[/green]"
    )

    console.print(
        "\n[dim]Quote analysis only. "
        "No trades executed.[/dim]"
    )

if __name__ == "__main__":
    main()
