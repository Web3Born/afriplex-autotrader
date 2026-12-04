import requests
import json
from rich.console import Console
from rich.panel import Panel

console = Console()

API = "https://api.jup.ag/swap/v2/order"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

def main():
    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Route Intelligence v0.3[/yellow]\n")

    params = {
        "inputMint": SOL,
        "outputMint": USDC,
        "amount": "10000000"
    }

    try:
        response = requests.get(
            API,
            params=params,
            timeout=30
        )

        response.raise_for_status()
        data = response.json()

        if not data.get("outAmount"):
            raise ValueError(f"No valid quote: {data}")

        output = int(data["outAmount"]) / 1_000_000

        console.print(
            Panel(
                "[green]Quote successfully received[/green]",
                title="Jupiter API"
            )
        )

        console.print(f"Input:       {int(data['inAmount']) / 1e9:.6f} SOL")
        console.print(f"Output:      {output:.6f} USDC")
        console.print(f"Router:      {data.get('router', 'Not provided')}")
        console.print(f"Fee (bps):   {data.get('feeBps', 'Not provided')}")
        console.print(f"Price impact: {data.get('priceImpact', 'Not provided')}")

        route = data.get("routePlan")

        console.print("\n[bold cyan]ROUTE INFORMATION[/bold cyan]")

        if route:
            for index, step in enumerate(route, 1):
                console.print(f"\nStep {index}:")
                console.print(
                    json.dumps(step, indent=2)
                )
        else:
            console.print(
                "No routePlan supplied. Inspecting response keys:"
            )
            console.print(", ".join(data.keys()))

        console.print(
            "\n[dim]Read-only inspection. "
            "No wallet or transaction execution.[/dim]"
        )

    except Exception as error:
        console.print(f"[red]Audit error: {error}[/red]")

if __name__ == "__main__":
    main()
