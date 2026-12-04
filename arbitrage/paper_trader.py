import csv
import os
from datetime import datetime, timezone
from rich.console import Console
from rich.table import Table

console = Console()

DATA_DIR = "data"
LEDGER = os.path.join(DATA_DIR, "paper_trades.csv")

FIELDS = [
    "timestamp",
    "route",
    "starting_usdc",
    "final_usdc",
    "gross_pnl",
    "estimated_cost",
    "net_pnl",
    "net_return_percent",
    "status"
]


def initialize():
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(LEDGER):
        with open(LEDGER, "w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()


def record_trade(route, starting_usdc, final_usdc,
                 estimated_cost=0.0):

    gross_pnl = final_usdc - starting_usdc
    net_pnl = gross_pnl - estimated_cost

    if starting_usdc <= 0:
        raise ValueError("Starting amount must be positive")

    net_return = (net_pnl / starting_usdc) * 100

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "route": route,
        "starting_usdc": round(starting_usdc, 6),
        "final_usdc": round(final_usdc, 6),
        "gross_pnl": round(gross_pnl, 6),
        "estimated_cost": round(estimated_cost, 6),
        "net_pnl": round(net_pnl, 6),
        "net_return_percent": round(net_return, 6),
        "status": "PAPER ONLY"
    }

    with open(LEDGER, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writerow(record)

    return record


def show_history():
    table = Table(title="Afriplex Paper Trading Ledger")

    for column in ["Route", "Start USDC", "Final USDC",
                   "Net PnL", "Return %"]:
        table.add_column(column)

    total_pnl = 0.0
    count = 0

    with open(LEDGER, newline="") as file:
        for row in csv.DictReader(file):
            pnl = float(row["net_pnl"])
            total_pnl += pnl
            count += 1

            color = "green" if pnl > 0 else "red"

            table.add_row(
                row["route"],
                f"{float(row['starting_usdc']):.6f}",
                f"{float(row['final_usdc']):.6f}",
                f"[{color}]{pnl:+.6f}[/{color}]",
                f"{float(row['net_return_percent']):+.4f}%"
            )

    console.print(table)
    console.print(f"Recorded trades: {count}")
    console.print(f"Total hypothetical net PnL: {total_pnl:+.6f} USDC")
    console.print("[yellow]Simulation only — no real trades executed.[/yellow]")


if __name__ == "__main__":
    initialize()

    # Test record: deliberately hypothetical, not a market quote.
    record_trade(
        route="TEST PAPER TRADE",
        starting_usdc=1.0,
        final_usdc=1.002,
        estimated_cost=0.001
    )

    show_history()
