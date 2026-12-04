import csv
import os
import statistics
from collections import defaultdict

FILES = [
    "data/bidirectional_validation.csv",
    "data/same_provider_benchmark.csv",
    "data/size_sensitivity.csv"
]

# Enter only additional costs NOT already included in swap quotes.
# Keep at zero until you have a reliable estimate.
EXTRA_COST_USDC_PER_ROUND_TRIP = 0.0

REPORT = "data/cost_analysis_report.csv"

def read_records(filename):
    if not os.path.exists(filename):
        print(f"SKIPPED: {filename} not found")
        return []

    with open(filename, newline="") as f:
        return list(csv.DictReader(f))

def number(row, *keys):
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            try:
                return float(value)
            except ValueError:
                pass
    return None

groups = defaultdict(list)

for filename in FILES:
    for row in read_records(filename):
        if row.get("status", "SUCCESS") != "SUCCESS":
            continue

        route = row.get("route", "Unknown")
        start = number(row, "starting_usdc", "start_usdc")
        final = number(row, "final_usdc")
        pct = number(row, "return_pct")

        if start is None or final is None or pct is None:
            continue

        # Trade size is part of the group where available.
        size_label = f"{start:g} USDC"
        group_key = (filename, route, size_label)

        groups[group_key].append({
            "start": start,
            "final": final,
            "return_pct": pct
        })

fields = [
    "source", "route", "trade_size_usdc", "samples",
    "positive", "negative", "average_return_pct",
    "median_return_pct", "best_return_pct",
    "worst_return_pct", "average_final_usdc",
    "average_break_even_gap_usdc",
    "required_improvement_pct"
]

report_rows = []

print("=" * 58)
print("AFRIPLEX AUTOTRADER v1.3")
print("COST & BREAK-EVEN ANALYZER")
print("=" * 58)

for (source, route, size), records in sorted(groups.items()):
    returns = [r["return_pct"] for r in records]
    starts = [r["start"] for r in records]
    finals = [r["final"] for r in records]

    avg_start = statistics.mean(starts)
    avg_final = statistics.mean(finals)
    avg_return = statistics.mean(returns)

    # Required extra output to reach break-even,
    # including the additional cost entered above.
    required_final = avg_start + EXTRA_COST_USDC_PER_ROUND_TRIP
    gap = max(0, required_final - avg_final)
    required_pct = gap / avg_start * 100

    positive = sum(v > 0 for v in returns)
    negative = sum(v < 0 for v in returns)

    label = os.path.basename(source)

    print(f"\n{label}")
    print(f"Route: {route}")
    print(f"Trade size: {size}")
    print(f"Observations: {len(records)}")
    print(f"Positive: {positive} | Negative: {negative}")
    print(f"Average return: {avg_return:+.5f}%")
    print(f"Median return: {statistics.median(returns):+.5f}%")
    print(f"Best: {max(returns):+.5f}%")
    print(f"Worst: {min(returns):+.5f}%")
    print(f"Average final output: {avg_final:.6f} USDC")
    print(f"Average break-even gap: {gap:.6f} USDC")
    print(f"Extra improvement needed: {required_pct:.5f}%")

    report_rows.append({
        "source": label,
        "route": route,
        "trade_size_usdc": size,
        "samples": len(records),
        "positive": positive,
        "negative": negative,
        "average_return_pct": round(avg_return, 7),
        "median_return_pct": round(statistics.median(returns), 7),
        "best_return_pct": round(max(returns), 7),
        "worst_return_pct": round(min(returns), 7),
        "average_final_usdc": round(avg_final, 9),
        "average_break_even_gap_usdc": round(gap, 9),
        "required_improvement_pct": round(required_pct, 7)
    })

with open(REPORT, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(report_rows)

print("\n" + "=" * 58)
print("ANALYSIS COMPLETE")
print("Additional cost assumption:", EXTRA_COST_USDC_PER_ROUND_TRIP, "USDC")
print("Report saved:", REPORT)
print("No transactions executed.")
