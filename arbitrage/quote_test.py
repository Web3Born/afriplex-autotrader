import requests
import time
from rich.console import Console

console = Console()

API = "https://api.jup.ag/swap/v2/order"

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

def get_quote(input_mint, output_mint, amount):
    params = {
        "inputMint": input_mint,
        "outputMint": output_mint,
        "amount": str(amount)
    }

    response = requests.get(API, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

def main():
    start_sol = 10_000_000  # 0.01 SOL

    console.print(
        "\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]"
    )
    console.print("[yellow]Round-trip quote test[/yellow]\n")

    try:
        console.print("1. Requesting SOL to USDC quote...")

        first = get_quote(SOL, USDC, start_sol)

        if not first.get("outAmount"):
            raise ValueError(f"No first quote: {first}")

        usdc_amount = int(first["outAmount"])

        console.print(
            f"[green]USDC output:[/green] "
            f"{usdc_amount / 1_000_000:.6f}"
        )

        time.sleep(2.2)

        console.print("\n2. Requesting USDC to SOL quote...")

        second = get_quote(USDC, SOL, usdc_amount)

        if not second.get("outAmount"):
            raise ValueError(f"No second quote: {second}")

        final_sol = int(second["outAmount"])

        console.print(
            f"[green]Final SOL:[/green] "
            f"{final_sol / 1_000_000_000:.9f}"
        )

        difference = final_sol - start_sol
        profit_percent = difference / start_sol * 100

        console.print("\n[bold]ROUND-TRIP RESULTS[/bold]")
        console.print(f"Starting SOL: 0.010000000")
        console.print(
            f"Final SOL:    {final_sol / 1e9:.9f}"
        )
        console.print(
            f"Difference:   {difference / 1e9:.9f} SOL"
        )
        console.print(
            f"Return:       {profit_percent:.5f}%"
        )

        if difference > 0:
            console.print(
                "[yellow]Positive quoted difference. "
                "Not yet a verified profit.[/yellow]"
            )
        else:
            console.print(
                "[red]Round trip is currently unprofitable.[/red]"
            )

        console.print(
            "\n[dim]Quotes only. No wallet, signing "
            "or transaction execution.[/dim]"
        )

    except Exception as error:
        console.print(f"[red]Quote test error: {error}[/red]")

if __name__ == "__main__":
    main()
