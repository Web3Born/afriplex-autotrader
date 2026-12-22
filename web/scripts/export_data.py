"""Export whitelisted research CSVs to static JSON for the demo build."""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "web" / "public" / "demo"

DATASETS = {
    "candles": "sol_market_candles_v2_5.csv",
    "indicators": "sol_indicators_v2_5.csv",
    "pools": "sol_pool_snapshots_v2_5.csv",
    "signals": "hybrid_signals_v2_5.csv",
    "backtest_trades": "backtest_trades_v2_5.csv",
    "backtest_summary": "backtest_summary_v2_5.csv",
    "prospective_signals": "prospective_signals_v2_7.csv",
    "prospective_outcomes": "prospective_outcomes_v2_7.csv",
    "paper_trades": "paper_trades.csv",
    "diagnostics": "strategy_diagnostics_v2_6.csv",
    "costs": "cost_analysis_report.csv",
}
TAIL = {"candles": 1000, "indicators": 300}  # keep the site small


def dump(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":")))


OUT.mkdir(parents=True, exist_ok=True)
index = []
for name, fname in DATASETS.items():
    p = DATA / fname
    if not p.exists():
        index.append(dict(name=name, file=fname, available=False, file_mtime_ms=0))
        continue
    with p.open(newline="") as f:
        rows = list(csv.DictReader(f))
    total = len(rows)
    rows = rows[-TAIL.get(name, 5000):]
    meta = dict(name=name, file=fname, available=True, rows=total,
                mode="static_snapshot", paper_only=True,
                file_mtime_ms=int(p.stat().st_mtime * 1000))
    dump(OUT / (name + ".json"),
         dict(meta=meta, total_rows=total, returned=len(rows), rows=rows))
    index.append(meta)
    print(name, total, "rows ->", len(rows))
dump(OUT / "datasets.json", index)
print("done:", OUT)
