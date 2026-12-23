import csv
import json
from pathlib import Path
from datetime import datetime

DATA_DIR = Path("data/public_market")

MARKETS = {
    "APMC Azadpur": "Delhi",
    "SMY Parala": "Himachal Pradesh",
    "SMY Bhattakufar": "Himachal Pradesh",
}

def load_rows(filename):
    path = DATA_DIR / filename
    with open(path, encoding="utf-8") as file:
        return json.load(file)["rows"]

price_rows = {}
arrival_rows = {}

for state in ["delhi", "himachal_pradesh"]:
    prices = load_rows(f"{state}_wholesale-prices-monthly.json")
    arrivals = load_rows(f"{state}_wholesale-arrivals-monthly.json")

    for row in prices:
        price_rows[row["market"]] = row

    for row in arrivals:
        arrival_rows[row["market"]] = row

output_file = DATA_DIR / "august_2026_market_summary.csv"

with open(output_file, "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=[
            "Month",
            "State",
            "Market",
            "Price_Rs_Per_Quintal",
            "Arrivals_Metric_Tonnes",
            "Price_Source",
            "Arrival_Source",
            "Data_Type",
        ],
    )

    writer.writeheader()

    for market, state in MARKETS.items():
        price = price_rows.get(market)
        arrival = arrival_rows.get(market)

        if price is None or arrival is None:
            raise ValueError(f"Missing API data for {market}")

        writer.writerow({
            "Month": "August 2026",
            "State": state,
            "Market": market,
            "Price_Rs_Per_Quintal": price["prices_august_2026"],
            "Arrivals_Metric_Tonnes": arrival["arrivals_august_2026"],
            "Price_Source": "AGMARKNET monthly API",
            "Arrival_Source": "AGMARKNET monthly API",
            "Data_Type": "Monthly summary",
        })

print(f"CSV saved successfully: {output_file}")
print(f"Markets included: {len(MARKETS)}")