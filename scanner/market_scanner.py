import requests
from statistics import median
from rich.console import Console
from rich.table import Table

console = Console()

SOL = "So11111111111111111111111111111111111111112"
API = f"https://api.dexscreener.com/token-pairs/v1/solana/{SOL}"

def scan_market():
    console.print("\n[bold cyan]AFRIPLEX AUTOTRADER[/bold cyan]")
    console.print("[yellow]Solana Market Scanner v0.2[/yellow]\n")

    try:
        response = requests.get(API, timeout=20)
        response.raise_for_status()
        pairs = response.json()

        if not isinstance(pairs, list):
            raise ValueError("Unexpected API response")

        records = []
        seen = set()

        for pair in pairs:
            address = pair.get("pairAddress")

            if not address or address in seen:
                continue

            seen.add(address)

            base = pair.get("baseToken", {})
            quote = pair.get("quoteToken", {})

            try:
                price_usd = float(pair["priceUsd"])
                price_native = float(pair["priceNative"])
                liquidity = float(
                    (pair.get("liquidity") or {}).get("usd") or 0
                )
            except (ValueError, TypeError, KeyError):
                continue

            if price_usd <= 0 or price_native <= 0:
                continue

            # Normalize every pool to SOL/USD.
            if base.get("address") == SOL:
                sol_price = price_usd
                orientation = "SOL is base"
            elif quote.get("address") == SOL:
                sol_price = price_usd / price_native
                orientation = "SOL is quote"
            else:
                continue

            if liquidity < 10000:
                continue

            records.append({
                "dex": pair.get("dexId", "?"),
                "pair": f"{base.get('symbol','?')}/{quote.get('symbol','?')}",
                "price": sol_price,
                "liquidity": liquidity,
                "orientation": orientation,
                "address": address
            })

        if not records:
            console.print("[red]No qualifying pools found.[/red]")
            return

        # Flag unusual prices rather than treating them as opportunities.
        reference = median([r["price"] for r in records])

        table = Table(title="Normalized SOL Market Prices")
        table.add_column("DEX", style="cyan")
        table.add_column("Pair")
        table.add_column("SOL Price USD", justify="right")
        table.add_column("Liquidity", justify="right")
        table.add_column("Status")

        trusted = []

        for r in records:
            deviation = abs(r["price"] / reference - 1)

            if deviation > 0.05:
                status = "[red]Review[/red]"
            else:
                status = "[green]Normal[/green]"
                trusted.append(r["price"])

            table.add_row(
                r["dex"],
                r["pair"],
                f"${r['price']:,.4f}",
                f"${r['liquidity']:,.0f}",
                status
            )

        console.print(table)
        console.print(f"\nPools examined: {len(records)}")
        console.print(f"Median SOL price: ${reference:,.4f}")

        if trusted:
            spread = (
                max(trusted) / min(trusted) - 1
            ) * 100

            console.print(
                f"[yellow]Indicative normalized spread: "
                f"{spread:.4f}%[/yellow]"
            )

        console.print(
            "\n[dim]Market-data comparison only. "
            "Not executable arbitrage or guaranteed profit.[/dim]"
        )

    except Exception as error:
        console.print(f"[red]Scanner error: {error}[/red]")

if __name__ == "__main__":
    scan_market()
