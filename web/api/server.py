import csv, time
from pathlib import Path
from flask import Flask, jsonify, request, abort

DATA = Path(__file__).resolve().parents[2] / "data"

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
ALLOWED_ORIGINS = {"http://localhost:5173", "http://127.0.0.1:5173"}

app = Flask(__name__)

@app.after_request
def cors(resp):
    origin = request.headers.get("Origin")
    if origin in ALLOWED_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp

def meta(name):
    p = DATA / DATASETS[name]
    if not p.exists():
        return {"name": name, "file": p.name, "available": False}
    with p.open(newline="") as f:
        rows = max(sum(1 for _ in f) - 1, 0)
    return {"name": name, "file": p.name, "available": True,
            "rows": rows,
            "file_age_seconds": int(time.time() - p.stat().st_mtime),
            "mode": "historical_snapshot", "paper_only": True}

@app.get("/health")
def health():
    return jsonify(status="ok", mode="research_paper_only", live_trading=False)

@app.get("/datasets")
def datasets():
    return jsonify([meta(n) for n in DATASETS])

@app.get("/datasets/<name>")
def dataset(name):
    if name not in DATASETS:
        abort(404)
    p = DATA / DATASETS[name]
    if not p.exists():
        abort(404)
    limit = min(max(request.args.get("limit", 500, type=int), 1), 5000)
    with p.open(newline="") as f:
        rows = list(csv.DictReader(f))
    return jsonify(meta=meta(name), total_rows=len(rows),
                   returned=min(limit, len(rows)), rows=rows[-limit:])

from paper import bp
app.register_blueprint(bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
