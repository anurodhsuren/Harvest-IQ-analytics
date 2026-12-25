import re
from pathlib import Path

import pandas as pd

from src.loader import load_all_monthly_files

# Business rules
KG_PER_BOX = 24

AZADPUR_FREIGHT_PER_BOX = 120
PARALA_BHATTAKUFAR_FREIGHT_PER_BOX = 40
LABOUR_PER_BOX = 25


def clean_text(value):
    """Convert a value to clean lowercase text."""
    if pd.isna(value):
        return ""
    return str(value).strip().lower()


def get_market_type(market):
    """Identify markets covered by the business rules."""
    market = clean_text(market)

    if "azadpur" in market:
        return "AZADPUR"

    if "parala" in market or "bhattakufar" in market:
        return "PARALA_BHATTAKUFAR"

    return "OTHER"


def convert_quantity_and_rate(row):
    """
    Convert quantity and gross rate into kg and rupees per kg.
    Original values are preserved.
    """
    unit = clean_text(row["UNIT"])

    try:
        qty = float(row["QTY"])
        rate = float(row["RATE"])
    except (ValueError, TypeError):
        return None, None, "Invalid quantity or rate"

    if unit in ("kg", "kgs", "kilogram", "kilograms"):
        return qty, rate, ""

    if unit in ("box", "boxes"):
        return qty * KG_PER_BOX, rate / KG_PER_BOX, ""

    if unit in ("crate", "crates"):
        return None, None, "Crate weight is not specified"

    return None, None, f"Unknown quantity unit: {row['UNIT']}"


def parse_explicit_freight(value):
    """
    Parse only freight values that explicitly state their unit.
    Examples: 110/box and 2.5/kg.
    """
    value = clean_text(value)

    if not value:
        return None, "Missing freight"

    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*/\s*(box|boxes|kg|kgs)", value)

    if not match:
        return None, "Freight unit is missing or ambiguous"

    amount = float(match.group(1))
    unit = match.group(2)

    if unit in ("box", "boxes"):
        return amount / KG_PER_BOX, ""

    return amount, ""


def standardize_freight(value, market):
    """Convert freight into rupees per kg."""
    value = clean_text(value)
    market_type = get_market_type(market)

    if value:
        return parse_explicit_freight(value)

    # Apply documented defaults only where specified.
    if market_type == "AZADPUR":
        return AZADPUR_FREIGHT_PER_BOX / KG_PER_BOX, ""

    if market_type == "PARALA_BHATTAKUFAR":
        return PARALA_BHATTAKUFAR_FREIGHT_PER_BOX / KG_PER_BOX, ""

    return None, "No freight value or documented market default"


def standardize_commission(value, market, gross_rate_per_kg):
    """Convert commission percentage into rupees per kg."""
    value = clean_text(value)
    market_type = get_market_type(market)

    if value:
        # Explicit percentage, such as 6% or 5%.
        match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*%", value)

        if not match:
            return None, "Commission value has no explicit percentage sign"

        percentage = float(match.group(1)) / 100

    else:
        # Apply documented default commission rates.
        if market_type == "AZADPUR":
            percentage = 0.06
        else:
            percentage = 0.05

    if gross_rate_per_kg is None:
        return None, "Gross rate per kg is unavailable"

    return gross_rate_per_kg * percentage, ""


def standardize_transactions(df):
    """Create standardized columns without changing raw values."""
    df = df.copy()

    standardized_quantities = df.apply(convert_quantity_and_rate, axis=1)

    df["qty_kg"] = standardized_quantities.apply(lambda x: x[0])
    df["gross_rate_per_kg"] = standardized_quantities.apply(lambda x: x[1])
    df["quantity_rate_reason"] = standardized_quantities.apply(lambda x: x[2])

    freight_results = df.apply(
        lambda row: standardize_freight(row["FREIGHT"], row["MARKET"]), axis=1
    )

    df["freight_per_kg"] = freight_results.apply(lambda x: x[0])
    df["freight_reason"] = freight_results.apply(lambda x: x[1])

    commission_results = df.apply(
        lambda row: standardize_commission(
            row["COMMISSION"], row["MARKET"], row["gross_rate_per_kg"]
        ),
        axis=1,
    )

    df["commission_per_kg"] = commission_results.apply(lambda x: x[0])
    df["commission_reason"] = commission_results.apply(lambda x: x[1])

    # Business rule: labour is ₹25 per box.
    df["labour_per_kg"] = LABOUR_PER_BOX / KG_PER_BOX

    # Combine reasons so every problematic record is explainable.
    reason_columns = [
        "quantity_rate_reason",
        "freight_reason",
        "commission_reason",
    ]

    df["standardization_reason"] = df[reason_columns].apply(
        lambda row: "; ".join(str(value) for value in row if value), axis=1
    )

    df["standardization_status"] = df["standardization_reason"].apply(
        lambda reason: "NEEDS_REVIEW" if reason else "STANDARDIZED"
    )

    return df


def main():
    df = load_all_monthly_files()

    standardized = standardize_transactions(df)

    output_dir = Path("logs")
    output_dir.mkdir(exist_ok=True)

    standardized.to_csv(output_dir / "standardized_transactions.csv", index=False)

    needs_review = standardized[
        standardized["standardization_status"] == "NEEDS_REVIEW"
    ]

    needs_review.to_csv(output_dir / "standardization_review.csv", index=False)

    print("\nSTANDARDIZATION SUMMARY")
    print(standardized["standardization_status"].value_counts().to_string())

    print("\nREVIEW REASONS")
    print(needs_review["standardization_reason"].value_counts().to_string())

    print("\nOUTPUT FILES")
    print("logs/standardized_transactions.csv")
    print("logs/standardization_review.csv")


if __name__ == "__main__":
    main()
