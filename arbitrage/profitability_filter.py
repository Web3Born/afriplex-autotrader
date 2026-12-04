import csv
import os
import statistics

SOURCE = "data/controlled_research_v1_8.csv"

DETAIL_OUTPUT = "data/profitability_filter_v1_9.csv"
SUMMARY_OUTPUT = "data/profitability_summary_v1_9.csv"

# Hypothetical additional costs in USDC per round trip.
# Replace these only when we have verified cost estimates.
COST_SCENARIOS = [
    0.0,
    0.0001,
    0.0005,
    0.001,
    0.005
]

DETAIL_FIELDS = [
    "timestamp_utc",
    "round",
    "route",
    "starting_usdc",
    "gross_final_usdc",
    "gross_net_usdc",
    "gross_return_pct",
    "break_even_extra_cost_usdc",
    "assumed_extra_cost_usdc",
    "net_after_assumed_cost_usdc",
    "net_return_after_cost_pct",
    "profitable_after_cost",
    "status"
]

SUMMARY_FIELDS = [
    "route",
    "observations",
    "gross_positive",
    "gross_negative",
    "gross_average_return_pct",
    "gross_median_return_pct",
    "average_gross_net_usdc",
    "average_break_even_cost_usdc",
    "assumed_extra_cost_usdc",
    "profitable_after_cost",
    "unprofitable_after_cost",
    "average_net_after_cost_usdc",
    "average_net_return_pct"
]


def read_data():
    if not os.path.exists(SOURCE):
        raise FileNotFoundError(f"Missing source file: {SOURCE}")

    with open(SOURCE, newline="") as file:
        rows = list(csv.DictReader(file))

    valid = [
        row for row in rows
        if row.get("status") == "SUCCESS"
        and row.get("net_usdc") not in ("", None)
    ]

    if not valid:
        raise ValueError("No successful observations found.")

    return valid


def analyze():
    rows = read_data()

    print("=" * 60)
    print("AFRIPLEX AUTOTRADER v1.9")
    print("EXECUTION COST & PROFITABILITY FILTER")
    print("=" * 60)

    print("Source observations:", len(rows))
    print("Cost scenarios:", COST_SCENARIOS)
    print("No transactions executed.")

    detail_rows = []
    summary_rows = []

    routes = sorted(set(row["route"] for row in rows))

    for route in routes:
        selected = [r for r in rows if r["route"] == route]

        gross_returns = [
            float(r["return_pct"]) for r in selected
        ]

        gross_nets = [
            float(r["net_usdc"]) for r in selected
        ]

        break_even_costs = gross_nets

        print("\n" + "-" * 60)
        print(route)
        print("Observations:", len(selected))
        print("Gross positive:", sum(x > 0 for x in gross_nets))
        print("Gross negative:", sum(x < 0 for x in gross_nets))
        print(
            "Average gross return:",
            round(statistics.mean(gross_returns), 6), "%"
        )
        print(
            "Average gross net:",
            round(statistics.mean(gross_nets), 8),
            "USDC"
        )
        print(
            "Average break-even extra cost:",
            round(statistics.mean(break_even_costs), 8),
            "USDC"
        )

        for cost in COST_SCENARIOS:
            adjusted = [net - cost for net in gross_nets]
            adjusted_returns = [
                value / float(r["starting_usdc"]) * 100
                for value, r in zip(adjusted, selected)
            ]

            profitable = sum(value > 0 for value in adjusted)

            print(
                f"Extra cost ${cost:.4f}: "
                f"{profitable}/{len(adjusted)} profitable; "
                f"average net {statistics.mean(adjusted):+.8f} USDC"
            )

            summary_rows.append({
                "route": route,
                "observations": len(selected),
                "gross_positive": sum(x > 0 for x in gross_nets),
                "gross_negative": sum(x < 0 for x in gross_nets),
                "gross_average_return_pct": round(
                    statistics.mean(gross_returns), 8
                ),
                "gross_median_return_pct": round(
                    statistics.median(gross_returns), 8
                ),
                "average_gross_net_usdc": round(
                    statistics.mean(gross_nets), 10
                ),
                "average_break_even_cost_usdc": round(
                    statistics.mean(break_even_costs), 10
                ),
                "assumed_extra_cost_usdc": cost,
                "profitable_after_cost": profitable,
                "unprofitable_after_cost": len(adjusted) - profitable,
                "average_net_after_cost_usdc": round(
                    statistics.mean(adjusted), 10
                ),
                "average_net_return_pct": round(
                    statistics.mean(adjusted_returns), 8
                )
            })

            for row, adjusted_net, adjusted_return in zip(
                selected, adjusted, adjusted_returns
            ):
                detail_rows.append({
                    "timestamp_utc": row["timestamp_utc"],
                    "round": row["round"],
                    "route": route,
                    "starting_usdc": row["starting_usdc"],
                    "gross_final_usdc": row["final_usdc"],
                    "gross_net_usdc": row["net_usdc"],
                    "gross_return_pct": row["return_pct"],
                    "break_even_extra_cost_usdc": max(
                        0.0, float(row["net_usdc"])
                    ),
                    "assumed_extra_cost_usdc": cost,
                    "net_after_assumed_cost_usdc": round(
                        adjusted_net, 10
                    ),
                    "net_return_after_cost_pct": round(
                        adjusted_return, 8
                    ),
                    "profitable_after_cost": (
                        "YES" if adjusted_net > 0 else "NO"
                    ),
                    "status": row["status"]
                })

    with open(DETAIL_OUTPUT, "w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=DETAIL_FIELDS
        )
        writer.writeheader()
        writer.writerows(detail_rows)

    with open(SUMMARY_OUTPUT, "w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=SUMMARY_FIELDS
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\n" + "=" * 60)
    print("ANALYSIS COMPLETE")
    print("Detailed report:", DETAIL_OUTPUT)
    print("Summary report:", SUMMARY_OUTPUT)
    print("No transactions executed.")


if __name__ == "__main__":
    analyze()
