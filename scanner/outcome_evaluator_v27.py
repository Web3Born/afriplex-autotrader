import csv
from pathlib import Path
from datetime import datetime, timezone

SIGNAL_FILE = Path("data/prospective_signals_v2_7.csv")
CANDLE_FILE = Path("data/sol_market_candles_v2_5.csv")
OUTCOME_FILE = Path("data/prospective_outcomes_v2_7.csv")

FIELDS = [
    "signal_time_utc",
    "direction",
    "signal_price",
    "outcome_time_utc",
    "outcome_price",
    "candles_forward",
    "directional_return_pct",
    "outcome",
    "status",
]


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def iso_time(ms):
    return datetime.fromtimestamp(
        int(ms) / 1000, timezone.utc
    ).isoformat()


def main():
    if not SIGNAL_FILE.exists() or not CANDLE_FILE.exists():
        raise FileNotFoundError("Required input CSV is missing")

    signals = read_csv(SIGNAL_FILE)
    candles = read_csv(CANDLE_FILE)

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    completed_candles = [
        row for row in candles
        if int(row["close_time"]) <= now_ms
    ]

    completed_candles.sort(
        key=lambda row: int(row["open_time"])
    )

    existing = (
        read_csv(OUTCOME_FILE)
        if OUTCOME_FILE.exists()
        else []
    )

    # Index existing outcomes by signal timestamp.
    outcomes = {
        row["signal_time_utc"]: row
        for row in existing
    }

    updated_pending = 0
    newly_completed = 0
    newly_recorded = 0

    for signal in signals:
        signal_time = signal["candle_time_utc"]
        direction = signal["signal"]

        previous = outcomes.get(signal_time)

        # Never change an already completed or non-directional result.
        if previous and previous["status"] in (
            "COMPLETED", "NON_DIRECTIONAL"
        ):
            continue

        if direction not in ("BUY WATCH", "SELL WATCH"):
            outcomes[signal_time] = {
                "signal_time_utc": signal_time,
                "direction": direction,
                "signal_price": signal["close"],
                "outcome_time_utc": "",
                "outcome_price": "",
                "candles_forward": 0,
                "directional_return_pct": "",
                "outcome": "NOT_APPLICABLE",
                "status": "NON_DIRECTIONAL",
            }

            if previous is None:
                newly_recorded += 1
            continue

        signal_dt = datetime.fromisoformat(
            signal_time.replace("Z", "+00:00")
        )
        signal_ms = int(signal_dt.timestamp() * 1000)

        future = [
            row for row in completed_candles
            if int(row["open_time"]) > signal_ms
        ]

        if len(future) < 3:
            outcomes[signal_time] = {
                "signal_time_utc": signal_time,
                "direction": direction,
                "signal_price": signal["close"],
                "outcome_time_utc": "",
                "outcome_price": "",
                "candles_forward": len(future),
                "directional_return_pct": "",
                "outcome": "PENDING",
                "status": "PENDING",
            }

            if previous and previous["status"] == "PENDING":
                updated_pending += 1
            else:
                newly_recorded += 1
            continue

        target = future[2]

        entry_price = float(signal["close"])
        exit_price = float(target["close"])

        if entry_price <= 0:
            raise ValueError("Invalid signal price")

        price_return = (
            (exit_price / entry_price) - 1
        ) * 100

        directional_return = (
            price_return
            if direction == "BUY WATCH"
            else -price_return
        )

        if directional_return > 0:
            result = "POSITIVE"
        elif directional_return < 0:
            result = "NEGATIVE"
        else:
            result = "FLAT"

        outcomes[signal_time] = {
            "signal_time_utc": signal_time,
            "direction": direction,
            "signal_price": entry_price,
            "outcome_time_utc": iso_time(target["open_time"]),
            "outcome_price": exit_price,
            "candles_forward": 3,
            "directional_return_pct": round(
                directional_return, 6
            ),
            "outcome": result,
            "status": "COMPLETED",
        }

        if previous and previous["status"] == "PENDING":
            newly_completed += 1
        else:
            newly_recorded += 1

    # Rewrite one clean record per signal timestamp.
    ordered = sorted(
        outcomes.values(),
        key=lambda row: row["signal_time_utc"]
    )

    temp_file = OUTCOME_FILE.with_suffix(".tmp")

    with temp_file.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(ordered)

    temp_file.replace(OUTCOME_FILE)

    completed = [
        row for row in ordered
        if row["status"] == "COMPLETED"
    ]

    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v2.7")
    print("THREE-CANDLE OUTCOME EVALUATOR")
    print("=" * 55)
    print("New records:", newly_recorded)
    print("Pending records updated:", updated_pending)
    print("Pending signals completed:", newly_completed)
    print("Total completed:", len(completed))
    print("Still pending:", sum(
        row["status"] == "PENDING" for row in ordered
    ))
    print("Non-directional:", sum(
        row["status"] == "NON_DIRECTIONAL" for row in ordered
    ))

    for direction in ("BUY WATCH", "SELL WATCH"):
        selected = [
            row for row in completed
            if row["direction"] == direction
        ]

        if selected:
            wins = sum(
                float(row["directional_return_pct"]) > 0
                for row in selected
            )
            average = sum(
                float(row["directional_return_pct"])
                for row in selected
            ) / len(selected)

            print(f"\n{direction}")
            print("Completed:", len(selected))
            print("Positive outcomes:", wins)
            print(
                "Positive rate:",
                round(wins / len(selected) * 100, 2), "%"
            )
            print(
                "Average directional return:",
                round(average, 6), "%"
            )

    print("\nSaved:", OUTCOME_FILE)
    print("No wallet connected. No trades executed.")
    print("=" * 55)


if __name__ == "__main__":
    main()
