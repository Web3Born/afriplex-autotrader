import csv, time, threading
from pathlib import Path
from flask import Blueprint, jsonify, request

DATA = Path(__file__).resolve().parents[2] / "data"
LEDGER = DATA / "paper_ledger.csv"
CANDLES = DATA / "sol_market_candles_v2_5.csv"
START_CASH = 10000.0
ALLOWED = {"http://localhost:5173", "http://127.0.0.1:5173"}
FIELDS = ["id", "time_utc", "side", "price_time_ms", "price_ref", "fill_price",
          "qty", "notional", "fee", "fee_bps", "slip_bps"]
lock = threading.Lock()
bp = Blueprint("paper", __name__)


def fail(msg, code=400):
    return jsonify(error=msg), code


def origin_ok():
    return request.headers.get("Origin") in ALLOWED


def last_price():
    last = None
    with CANDLES.open(newline="") as f:
        for row in csv.DictReader(f):
            last = row
    return float(last["close"]), int(last["open_time"])


def read_ledger():
    if not LEDGER.exists():
        return []
    with LEDGER.open(newline="") as f:
        return list(csv.DictReader(f))


def compute(rows):
    cash, qty, basis, realized, fees = START_CASH, 0.0, 0.0, 0.0, 0.0
    for r in rows:
        q, fp, fee = float(r["qty"]), float(r["fill_price"]), float(r["fee"])
        fees += fee
        if r["side"] == "BUY":
            cash -= q * fp + fee
            basis += q * fp + fee
            qty += q
        else:
            avg = basis / qty if qty > 1e-12 else 0.0
            realized += q * fp - fee - q * avg
            cash += q * fp - fee
            basis -= q * avg
            qty -= q
            if qty < 1e-9:
                qty, basis = 0.0, 0.0
    avg_entry = basis / qty if qty > 1e-12 else 0.0
    return cash, qty, avg_entry, realized, fees


def state():
    rows = read_ledger()
    cash, qty, avg, realized, fees = compute(rows)
    price, ptime = last_price()
    unreal = qty * (price - avg) if qty else 0.0
    trades = [dict(id=int(r["id"]), time_utc=r["time_utc"], side=r["side"],
                   fill_price=float(r["fill_price"]), qty=float(r["qty"]),
                   notional=float(r["notional"]), fee=float(r["fee"]))
              for r in rows[-50:]][::-1]
    return dict(start_cash=START_CASH, cash=cash, qty=qty, avg_entry=avg,
                mark_price=price, mark_time_ms=ptime,
                equity=cash + qty * price, unrealized=unreal,
                realized=realized, fees=fees, trades=trades,
                simulated=True, price_source="historical snapshot, not live")


@bp.get("/paper/state")
def get_state():
    return jsonify(state())


@bp.post("/paper/order")
def order():
    if not origin_ok():
        return fail("Origin not allowed", 403)
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        return fail("JSON body required")
    side = d.get("side")
    if side not in ("BUY", "SELL"):
        return fail("side must be BUY or SELL")
    try:
        size = float(d.get("size_usd", 0))
        fee_bps = float(d.get("fee_bps", 10))
        slip_bps = float(d.get("slip_bps", 10))
    except (TypeError, ValueError):
        return fail("Numbers required")
    if not (0 <= fee_bps <= 100) or not (0 <= slip_bps <= 200):
        return fail("Fee must be 0-100 bps and slippage 0-200 bps")
    sell_all = bool(d.get("all", False)) and side == "SELL"
    if not sell_all and not (1 <= size <= 1_000_000):
        return fail("Size must be between $1 and $1,000,000")

    with lock:
        rows = read_ledger()
        cash, qty, _, _, _ = compute(rows)
        price, ptime = last_price()
        fill = price * (1 + slip_bps / 10000) if side == "BUY" else price * (1 - slip_bps / 10000)
        if side == "BUY":
            notional = size
            q = notional / fill
            fee = notional * fee_bps / 10000
            if cash < notional + fee:
                return fail("Not enough simulated cash")
        else:
            q = qty if sell_all else size / fill
            if qty <= 1e-9 or q > qty + 1e-9:
                return fail("Not enough simulated SOL to sell")
            q = min(q, qty)
            notional = q * fill
            fee = notional * fee_bps / 10000
        new = dict(id=len(rows) + 1,
                   time_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   side=side, price_time_ms=ptime, price_ref=price,
                   fill_price=fill, qty=q, notional=notional, fee=fee,
                   fee_bps=fee_bps, slip_bps=slip_bps)
        new_file = not LEDGER.exists()
        with LEDGER.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new_file:
                w.writeheader()
            w.writerow(new)
    return jsonify(ok=True, fill_price=fill, qty=q, notional=notional, fee=fee)


@bp.post("/paper/reset")
def reset():
    if not origin_ok():
        return fail("Origin not allowed", 403)
    with lock:
        if LEDGER.exists():
            stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
            LEDGER.rename(DATA / ("paper_ledger_backup_" + stamp + ".csv"))
    return jsonify(ok=True)
