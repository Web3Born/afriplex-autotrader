import csv
import os
import html
import statistics
from collections import defaultdict
from datetime import datetime, timezone

BASE = "data"
OUT = "reports"
os.makedirs(OUT, exist_ok=True)

CONTROLLED = f"{BASE}/controlled_research_v1_8.csv"
COSTS = f"{BASE}/profitability_filter_v1_9.csv"

for path in (CONTROLLED, COSTS):
    if not os.path.exists(path):
        raise SystemExit(f"Missing required file: {path}")

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

controlled = read_csv(CONTROLLED)
cost_data = read_csv(COSTS)

# Analyze controlled research observations
routes = defaultdict(list)

for row in controlled:
    if row.get("status") == "SUCCESS":
        routes[row["route"]].append(float(row["return_pct"]))

route_summary = []
for route, values in sorted(routes.items()):
    route_summary.append({
        "route": route,
        "observations": len(values),
        "positive": sum(v > 0 for v in values),
        "negative": sum(v < 0 for v in values),
        "zero": sum(v == 0 for v in values),
        "average": statistics.mean(values),
        "median": statistics.median(values),
        "best": max(values),
        "worst": min(values),
    })

# Analyze each route under each hypothetical extra-cost scenario
cost_groups = defaultdict(list)

for row in cost_data:
    if row.get("status") == "SUCCESS":
        key = (row["route"], float(row["assumed_extra_cost_usdc"]))
        cost_groups[key].append(float(row["net_return_after_cost_pct"]))

cost_summary = []
for (route, cost), values in sorted(cost_groups.items()):
    cost_summary.append({
        "route": route,
        "cost": cost,
        "observations": len(values),
        "profitable": sum(v > 0 for v in values),
        "unprofitable": sum(v < 0 for v in values),
        "average": statistics.mean(values),
    })

# Export clean route summary CSV
summary_path = f"{OUT}/route_performance_v2_0.csv"
with open(summary_path, "w", newline="", encoding="utf-8") as f:
    fields = [
        "route", "observations", "positive", "negative", "zero",
        "average_return_pct", "median_return_pct",
        "best_return_pct", "worst_return_pct"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for r in route_summary:
        writer.writerow({
            "route": r["route"],
            "observations": r["observations"],
            "positive": r["positive"],
            "negative": r["negative"],
            "zero": r["zero"],
            "average_return_pct": round(r["average"], 6),
            "median_return_pct": round(r["median"], 6),
            "best_return_pct": round(r["best"], 6),
            "worst_return_pct": round(r["worst"], 6),
        })

def pct(value):
    return f"{value:+.5f}%"

def cost_rows():
    rows = []
    for r in cost_summary:
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['route'])}</td>"
            f"<td>${r['cost']:.4f}</td>"
            f"<td>{r['observations']}</td>"
            f"<td>{r['profitable']}</td>"
            f"<td>{r['unprofitable']}</td>"
            f"<td>{pct(r['average'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)

def route_rows():
    rows = []
    for r in route_summary:
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['route'])}</td>"
            f"<td>{r['observations']}</td>"
            f"<td>{r['positive']}</td>"
            f"<td>{r['negative']}</td>"
            f"<td>{pct(r['average'])}</td>"
            f"<td>{pct(r['median'])}</td>"
            f"<td>{pct(r['best'])}</td>"
            f"<td>{pct(r['worst'])}</td>"
            "</tr>"
        )
    return "\n".join(rows)

total = sum(r["observations"] for r in route_summary)
positive = sum(r["positive"] for r in route_summary)
negative = sum(r["negative"] for r in route_summary)
overall_avg = (
    statistics.mean([float(x["return_pct"]) for x in controlled
                     if x.get("status") == "SUCCESS"])
    if total else 0
)

generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Afriplex AutoTrader v2.0</title>
<style>
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #0b1020; color: #e8edf7;
font-family: Arial, sans-serif; }}
main {{ max-width: 1100px; margin: auto; padding: 22px; }}
header {{ padding: 24px 0; border-bottom: 1px solid #29334b; }}
h1 {{ margin: 0 0 8px; font-size: 27px; }}
h2 {{ margin-top: 32px; font-size: 19px; }}
.muted {{ color: #9eabc2; font-size: 13px; }}
.cards {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(150px,1fr));
gap: 12px; margin: 22px 0; }}
.card {{ background: #151e33; border: 1px solid #29334b;
border-radius: 12px; padding: 16px; }}
.number {{ font-size: 25px; font-weight: bold; margin-top: 8px; }}
table {{ width: 100%; border-collapse: collapse; min-width: 650px; }}
.wrap {{ overflow-x: auto; background: #151e33; border-radius: 10px;
border: 1px solid #29334b; }}
th,td {{ text-align: left; padding: 12px 10px; border-bottom: 1px solid #29334b;
font-size: 13px; white-space: nowrap; }}
th {{ color: #aebbd2; background: #1b2740; }}
.warning {{ margin-top: 24px; padding: 16px; border: 1px solid #8b6632;
background: #2b2418; border-radius: 10px; line-height: 1.55; }}
footer {{ margin: 30px 0 10px; color: #8492aa; font-size: 12px; }}
</style>
</head>
<body>
<main>
<header>
<div class="muted">AFRIPLEX BLOCKCHAIN LAB · RESEARCH PROJECT</div>
<h1>AutoTrader v2.0</h1>
<div class="muted">Historical performance dashboard · Generated {generated}</div>
</header>

<div class="cards">
<div class="card"><div class="muted">Successful observations</div>
<div class="number">{total}</div></div>
<div class="card"><div class="muted">Positive observations</div>
<div class="number">{positive}</div></div>
<div class="card"><div class="muted">Negative observations</div>
<div class="number">{negative}</div></div>
<div class="card"><div class="muted">Overall average return</div>
<div class="number">{pct(overall_avg)}</div></div>
</div>

<h2>1. Controlled research — v1.8</h2>
<p class="muted">Route performance across the recorded 30-round test per route.
Returns are simulated quote results, not executed trades.</p>
<div class="wrap"><table>
<thead><tr><th>Route</th><th>Samples</th><th>Positive</th><th>Negative</th>
<th>Average</th><th>Median</th><th>Best</th><th>Worst</th></tr></thead>
<tbody>{route_rows()}</tbody>
</table></div>

<h2>2. Hypothetical extra-cost sensitivity — v1.9</h2>
<p class="muted">Each cost is an assumed additional USDC cost per $1 starting amount.
These are scenarios, not measured network fees.</p>
<div class="wrap"><table>
<thead><tr><th>Route</th><th>Extra cost</th><th>Samples</th>
<th>Profitable</th><th>Unprofitable</th><th>Average return</th></tr></thead>
<tbody>{cost_rows()}</tbody>
</table></div>

<div class="warning">
<strong>Research warning</strong><br>
This dashboard does not demonstrate a profitable trading strategy.
Quotes were collected sequentially and are not guaranteed executable prices.
Actual network fees, priority fees, account setup costs, slippage and failed
transactions have not all been measured. No transactions were executed.
Do not use these results as a reason to risk real funds.
</div>

<footer>
Afriplex AutoTrader · Version 2.0 · Data sources: v1.8 controlled research
and v1.9 cost sensitivity · Research only
</footer>
</main>
</body>
</html>
"""

html_path = f"{OUT}/afriplex_dashboard_v2_0.html"
with open(html_path, "w", encoding="utf-8") as f:
    f.write(page)

print("\nAFRIPLEX AUTOTRADER v2.0")
print("=" * 45)
print(f"Successful controlled observations: {total}")
print(f"Routes analyzed: {len(route_summary)}")
print(f"Cost scenarios analyzed: {len(cost_summary)}")
print(f"Dashboard: {html_path}")
print(f"Route CSV: {summary_path}")
print("\nRoute averages:")
for r in route_summary:
    print(f"{r['route']}: {pct(r['average'])} | "
          f"positive {r['positive']}/{r['observations']}")
print("\nNo transactions executed.")
