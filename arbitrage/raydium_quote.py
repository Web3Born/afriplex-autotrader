import requests
from rich.console import Console
from rich.panel import Panel

console = Console()

API = "https://transaction-v1.raydium.io/compute/swap-base-in"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

def main():
    amount = 10_000_000  # 0.01 SOL

    params = {
        "inputMint": SOL,
        "outputMint": USDC,
        "amount": amount,
        "slippageBps": 50,
        "txVersion": "V0"
    }

    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Raydium Direct Quote v0.5[/yellow]\n")

    try:
        response = requests.get(
            API,
            params=params,
            timeout=30
        )
        response.raise_for_status()

        result = response.json()

        if not result.get("success"):
            raise ValueError(str(result))

        data = result["data"]

        input_sol = int(data["inputAmount"]) / 1e9
        output_usdc = int(data["outputAmount"]) / 1e6

        console.print(
            Panel(
                "[green]Raydium quote received[/green]",
                title="Direct DEX Quote"
            )
        )

        console.print(f"Input:       {input_sol:.6f} SOL")
        console.print(f"Output:      {output_usdc:.6f} USDC")
        console.print(
            f"Price impact: {data.get('priceImpactPct', 'N/A')}"
        )
        console.print(
            f"Slippage:     {data.get('slippageBps', 'N/A')} bps"
        )

        console.print("\n[bold cyan]ROUTE DETAILS[/bold cyan]")

        for route in data.get("routePlan", []):
            console.print(
                f"Pool: {route.get('poolId', 'Unknown')}"
            )
            console.print(
                f"Fee: {route.get('feeAmount', 'N/A')} "
                f"{route.get('feeMint', '')}"
            )

        console.print(
            "\n[dim]Quote only. No wallet or transaction execution.[/dim]"
        )

    except Exception as error:
        console.print(f"[red]Raydium error: {error}[/red]")

if __name__ == "__main__":
    main()
