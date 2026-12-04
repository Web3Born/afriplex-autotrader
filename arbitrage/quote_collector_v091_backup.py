import csv
import json
import os
import time
import requests
from datetime import datetime, timezone

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

JUPITER = "https://api.jup.ag/swap/v2/order"
RAYDIUM = "https://transaction-v1.raydium.io/compute/swap-base-in"

AMOUNT = 10_000_000  # 0.01 SOL

DATA = "data"
RAW = os.path.join(DATA, "raw_quotes")
CSV_FILE = os.path.join(DATA, "quote_observations.csv")

FIELDS = [
    "timestamp",
    "provider",
    "input_mint",
    "output_mint",
    "input_amount",
    "output_amount",
    "router",
    "price_impact",
    "route_details",
    "status"
]


def save_observation(row):
    new_file = not os.path.exists(CSV_FILE)

    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)

        if new_file:
            writer.writeheader()

        writer.writerow(row)


def collect(provider, url, params):
    timestamp = datetime.now(timezone.utc).isoformat()

    row = {
        "timestamp": timestamp,
        "provider": provider,
        "input_mint": params["inputMint"],
        "output_mint": params["outputMint"],
        "input_amount": params["amount"],
        "output_amount": "",
        "router": "",
        "price_impact": "",
        "route_details": "",
        "status": "FAILED"
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        os.makedirs(RAW, exist_ok=True)

        filename = (
            provider.lower() + "_" +
            timestamp.replace(":", "-") + ".json"
        )

        with open(os.path.join(RAW, filename), "w") as f:
            json.dump(data, f, indent=2)

        if provider == "Jupiter":
            output = data.get("outAmount")

            if not output:
                raise ValueError("Jupiter returned no output amount")

            row["output_amount"] = output
            row["router"] = data.get("router", "")
            row["price_impact"] = data.get("priceImpact", "")
            row["route_details"] = json.dumps(
                data.get("routePlan", data.get("route", []))
            )

        elif provider == "Raydium":
            if not data.get("success"):
                raise ValueError(str(data))

            details = data["data"]
            row["output_amount"] = details["outputAmount"]
            row["price_impact"] = details.get("priceImpactPct", "")
            row["route_details"] = json.dumps(
                details.get("routePlan", [])
            )

        row["status"] = "SUCCESS"

        print(
            provider,
            "| output:", row["output_amount"],
            "| router:", row["router"] or "Not supplied",
            "| status:", row["status"]
        )

    except Exception as error:
        print(provider, "| ERROR:", error)

    save_observation(row)


def main():
    os.makedirs(DATA, exist_ok=True)

    print("\nAFRIPLEX AUTOTRADER")
    print("Quote Collector v0.9.1")
    print("Read-only market observation\n")

    params = {
        "inputMint": SOL,
        "outputMint": USDC,
        "amount": str(AMOUNT)
    }

    collect("Jupiter", JUPITER, params)

    time.sleep(2)

    collect(
        "Raydium",
        RAYDIUM,
        {
            **params,
            "slippageBps": 50,
            "txVersion": "V0"
        }
    )

    print("\nObservations saved:", CSV_FILE)
    print("Raw responses saved:", RAW)
    print("No wallet or transaction execution.")


if __name__ == "__main__":
    main()
