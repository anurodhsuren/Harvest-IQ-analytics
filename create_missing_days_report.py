
import pandas as pd
from pathlib import Path

input_file = Path(
    "data/public_market/processed/"
    "august_2026_required_markets_rs_per_kg.csv"
)

output_file = Path(
    "data/public_market/processed/"
    "august_2026_missing_days_report.csv"
)

df = pd.read_csv(input_file)

expected_dates = pd.date_range(
    "2026-08-01",
    "2026-08-31"
)

df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"])

markets = [
    "APMC Azadpur",
    "SMY Bhattakufar",
    "SMY Parala"
]

report = []

for market in markets:
    available_dates = set(
        df.loc[df["Market"] == market, "Arrival_Date"]
    )

    missing_dates = sorted(
        set(expected_dates) - available_dates
    )

    report.append({
        "Market": market,
        "Expected_Days": 31,
        "Available_Days": len(available_dates),
        "Missing_Days_Count": len(missing_dates),
        "Missing_Dates": ", ".join(
            date.strftime("%d-%b")
            for date in missing_dates
        ) or "None"
    })

result = pd.DataFrame(report)

result.to_csv(output_file, index=False)

print(result.to_string(index=False))
print("\nMissing-day report saved:", output_file)
