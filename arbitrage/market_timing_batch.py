import csv
import os
import time
import statistics

from market_timing import collect, compare

ROUNDS = 20
COMPARISONS = "data/timing_comparisons.csv"

def main():
    print("=" * 55)
    print("AFRIPLEX AUTOTRADER v1.5")
    print("REPEATED MARKET OBSERVATION")
    print("=" * 55)

    previous_count = 0

    if os.path.exists(COMPARISONS):
        with open(COMPARISONS, newline="") as f:
            previous_count = sum(1 for _ in csv.DictReader(f))

    for i in range(ROUNDS):
        print(f"\nROUND {i + 1}/{ROUNDS}")

        jupiter = collect("Jupiter")

        time.sleep(2.2)

        raydium = collect("Raydium")

        compare(jupiter, raydium)

        if i < ROUNDS - 1:
            time.sleep(2)

    results = []

    with open(COMPARISONS, newline="") as f:
        rows = list(csv.DictReader(f))

    results = rows[previous_count:]

    valid = [
        r for r in results
        if r["comparison_status"] == "CLOSE_TIMED_QUOTES"
    ]

    differences = [
        float(r["price_difference_pct"]) for r in valid
    ]

    print("\n" + "=" * 55)
    print("BATCH SUMMARY")
    print("=" * 55)
    print("Total rounds:", ROUNDS)
    print("Successful comparisons:", len(results))
    print("Close-timed comparisons:", len(valid))

    if differences:
        print("Average price difference:", round(statistics.mean(differences), 6), "%")
        print("Median price difference:", round(statistics.median(differences), 6), "%")
        print("Raydium higher:", sum(x > 0 for x in differences))
        print("Jupiter higher:", sum(x < 0 for x in differences))
    else:
        print("No close-timed comparisons available.")

    print("\nSaved to:", COMPARISONS)
    print("No transactions executed.")

if __name__ == "__main__":
    main()
