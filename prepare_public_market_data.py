
import pandas as pd
from pathlib import Path

source_dir = Path("data/public_market/daily_raw")
output_dir = Path("data/public_market/processed")

required_markets = [
    "APMC Azadpur",
    "SMY Parala",
    "SMY Bhattakufar"
]

files = [
    "agmarknet_shimla_apple_aug2026_raw.csv",
    "agmarknet_Delhi_apple_aug2026_raw.csv",
    "agmarknet_Chandigarh_apple_aug2026_raw.csv"
]

download_date = "2026-12-23"

dataframes = []

for file in files:
    df = pd.read_csv(source_dir / file)
    df["Source"] = "AGMARKNET"
    df["Download_Date"] = download_date
    dataframes.append(df)

combined = pd.concat(dataframes, ignore_index=True)

filtered = combined[
    combined["Market"].isin(required_markets)
].copy()

filtered["Arrival_Date"] = pd.to_datetime(
    filtered["Arrival_Date"],
    format="%d/%m/%Y"
)

# Preserve the existing processed dataset in original price units
filtered = filtered.sort_values(
    ["Market", "Arrival_Date", "Variety"]
)

filtered.to_csv(
    output_dir / "august_2026_required_markets.csv",
    index=False
)

# Create a separate working dataset in Rs per kg
working = filtered[
    [
        "Market",
        "Variety",
        "Arrival_Date",
        "Min_Price",
        "Modal_Price",
        "Max_Price",
        "Source",
        "Download_Date"
    ]
].copy()

working["Min_Price_Rs_per_kg"] = working["Min_Price"] / 100
working["Modal_Price_Rs_per_kg"] = working["Modal_Price"] / 100
working["Max_Price_Rs_per_kg"] = working["Max_Price"] / 100

working = working.drop(
    columns=["Min_Price", "Modal_Price", "Max_Price"]
)

working.to_csv(
    output_dir / "august_2026_required_markets_rs_per_kg.csv",
    index=False
)

print("Processing completed successfully.")
print("Original-unit records:", len(filtered))
print("Rs per kg records:", len(working))
print("Download date:", download_date)
print("Markets:")
print(working["Market"].value_counts().to_string())
print("\nRs per kg file saved successfully.")
