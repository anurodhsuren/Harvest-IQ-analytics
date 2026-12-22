import re
from pathlib import Path

import pandas as pd

# Transaction types allowed in the source dataset
VALID_TYPES = {"patti", "sale", "agent patti", "purchase", "collection"}

# Test/demo placeholders
TEST_DEMO_VALUES = {
    "test",
    "test entry",
    "demo",
    "dummy",
    "sample",
    "trial",
    "training",
}

# Columns used to identify exact duplicate transactions
DUPLICATE_COLUMNS = [
    "TXN_NO",
    "TXN_DATE",
    "TYPE",
    "PARTY_CODE",
    "PARTY_NAME",
    "MOBILE",
    "VILLAGE",
    "VARIETY",
    "GRADE",
    "QTY",
    "UNIT",
    "RATE",
    "AMOUNT",
    "MARKET",
    "PAY_DATE",
    "REMARKS",
    "FREIGHT",
    "COMMISSION",
]


def is_missing(series):
    """Identify actual NULLs, empty strings and text NULL values."""

    text_values = series.astype("string").str.strip().str.upper()

    return series.isna() | text_values.eq("") | text_values.eq("NULL")


def get_source_month(filename):
    """Extract YYYY-MM from a source filename."""

    match = re.search(r"(20\d{2})[_-](0[1-9]|1[0-2])", str(filename))

    if match:
        return f"{match.group(1)}-{match.group(2)}"

    return None


def validate_harvest_data(df):
    """
    Validate transaction records and classify them as:
    LOADED, CORRECTED or SET_ASIDE.

    Returns a DataFrame containing all original records
    along with validation status and reason information.
    """

    df = df.copy().reset_index(drop=True)

    # Add validation output columns
    df["validation_status"] = "LOADED"
    df["reason_code"] = ""
    df["reason"] = ""

    # Keep original date for audit purposes
    df["original_txn_date"] = df["TXN_DATE"].copy()

    required_columns = ["TXN_NO", "TXN_DATE", "TYPE"]

    # Check whether required columns exist
    missing_columns = [
        column for column in required_columns if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Required columns missing: {missing_columns}")

    def set_aside(mask, code, reason):
        """Set aside records and attach their reasons."""

        mask = mask & df["validation_status"].eq("LOADED")

        df.loc[mask, "validation_status"] = "SET_ASIDE"
        df.loc[mask, "reason_code"] = code
        df.loc[mask, "reason"] = reason

    # 1. Missing required values

    for column in required_columns:
        missing = is_missing(df[column])

        set_aside(missing, f"MISSING_{column}", f"{column} is missing or empty.")

    # 2. Exact duplicate records

    duplicate_columns = [column for column in DUPLICATE_COLUMNS if column in df.columns]

    if duplicate_columns:
        # Include source_file so duplicates are checked
        # within each individual source file.
        duplicate_subset = duplicate_columns.copy()

        if "source_file" in df.columns:
            duplicate_subset.append("source_file")

        duplicates = df.duplicated(subset=duplicate_subset, keep="first")

        set_aside(duplicates, "EXACT_DUPLICATE", "Exact duplicate transaction record.")

    # 3. TEST / DEMO records

    if "PARTY_NAME" in df.columns:
        party_name = df["PARTY_NAME"].astype("string").str.strip().str.lower()

        test_records = party_name.isin(TEST_DEMO_VALUES)

        set_aside(
            test_records,
            "TEST_DEMO_PARTY_PLACEHOLDER",
            "PARTY_NAME contains a test/demo placeholder "
            "instead of an identifiable transaction participant.",
        )

    # 4. Validate transaction type

    transaction_type = df["TYPE"].astype("string").str.strip().str.lower()

    purchase_records = transaction_type.eq("purchase")

    set_aside(
        purchase_records,
        "PURCHASE_TYPE",
        "Purchase transactions represent procurement or buying "
        "activity, not sales realisation from selling apples "
        "in a market.",
    )

    collection_records = transaction_type.eq("collection")

    set_aside(
        collection_records,
        "COLLECTION_TYPE",
        "Collection transactions represent collection-related "
        "activity and are not market-sale transactions used "
        "to calculate sales realisation.",
    )

    unknown_type = ~transaction_type.isin(VALID_TYPES) & ~is_missing(df["TYPE"])

    set_aside(
        unknown_type, "UNKNOWN_TRANSACTION_TYPE", "Transaction type is not recognised."
    )

    # 5. Validate transaction dates

    date_text = df["TXN_DATE"].astype("string").str.strip()

    # Identify ISO dates: YYYY-MM-DD
    iso_mask = date_text.str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)

    # Create an empty datetime Series
    parsed_dates = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")

    # Parse ISO dates separately
    parsed_dates.loc[iso_mask] = pd.to_datetime(
        date_text.loc[iso_mask], format="%Y-%m-%d", errors="coerce"
    )

    # Parse all other formats using day-first interpretation
    parsed_dates.loc[~iso_mask] = pd.to_datetime(
        date_text.loc[~iso_mask],
        format="mixed",
        errors="coerce",
        dayfirst=True,
    )

    invalid_dates = parsed_dates.isna()

    set_aside(
        invalid_dates,
        "INVALID_TXN_DATE",
        "Transaction date is invalid or cannot be parsed.",
    )

    # 6. Check date against source file month

    if "source_file" in df.columns:
        source_months = df["source_file"].apply(get_source_month)

        transaction_months = parsed_dates.dt.strftime("%Y-%m")

        month_mismatch = (
            source_months.notna()
            & transaction_months.notna()
            & source_months.ne(transaction_months)
        )

        set_aside(
            month_mismatch,
            "SOURCE_MONTH_MISMATCH",
            "Transaction date does not match the month of its source file.",
        )

    # 7. Identify correctable records

    # Trim unnecessary whitespace in text columns.
    text_columns = df.select_dtypes(include=["object", "string"]).columns

    for column in text_columns:
        if column in {
            "validation_status",
            "reason_code",
            "reason",
            "original_txn_date",
        }:
            continue

        cleaned = df[column].astype("string").str.strip()

        changed = df[column].notna() & cleaned.ne(df[column].astype("string"))

        # Only mark records that have not been set aside.
        changed = changed & df["validation_status"].eq("LOADED")

        df.loc[changed, column] = cleaned[changed]

        df.loc[changed, "validation_status"] = "CORRECTED"
        df.loc[changed, "reason_code"] = "WHITESPACE_NORMALISED"
        df.loc[changed, "reason"] = "Unnecessary leading/trailing whitespace removed."

    # Normalise valid transaction dates.
    normalised_dates = parsed_dates.dt.strftime("%Y-%m-%d")

    original_dates = df["TXN_DATE"].astype("string").str.strip()

    date_corrections = (
        parsed_dates.notna()
        & df["validation_status"].eq("LOADED")
        & normalised_dates.ne(original_dates)
    )

    df.loc[date_corrections, "TXN_DATE"] = parsed_dates[date_corrections].dt.strftime(
        "%Y-%m-%d"
    )

    df.loc[date_corrections, "validation_status"] = "CORRECTED"
    df.loc[date_corrections, "reason_code"] = "DATE_FORMAT_NORMALISED"
    df.loc[date_corrections, "reason"] = (
        "Transaction date converted to YYYY-MM-DD format."
    )
    # 8. Export validated and set-aside records

    output_dir = Path("logs")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Combine LOADED and CORRECTED records
    validated_df = df[df["validation_status"].isin(["LOADED", "CORRECTED"])].copy()

    # Extract SET_ASIDE records
    set_aside_df = df[df["validation_status"] == "SET_ASIDE"].copy()

    # Drop sensitive columns from exported files
    columns_to_drop = ["PARTY_NAME", "VILLAGE"]

    validated_export_df = validated_df.drop(columns=columns_to_drop, errors="ignore")

    set_aside_export_df = set_aside_df.drop(columns=columns_to_drop, errors="ignore")

    # Save exported files
    validated_export_df.to_csv(output_dir / "validated_transactions.csv", index=False)

    set_aside_export_df.to_csv(output_dir / "set_aside_transactions.csv", index=False)

    print("\nCSV EXPORT SUMMARY")
    print("Validated records:", len(validated_df))
    print("Set-aside records:", len(set_aside_df))
    return df


def generate_validation_report(df):
    """Generate validation counts for each source file."""

    if "source_file" not in df.columns:
        raise ValueError("source_file column is required.")

    report = (
        df.groupby("source_file", dropna=False)
        .agg(
            rows_in=("validation_status", "size"),
            loaded=("validation_status", lambda x: (x == "LOADED").sum()),
            corrected=("validation_status", lambda x: (x == "CORRECTED").sum()),
            set_aside=("validation_status", lambda x: (x == "SET_ASIDE").sum()),
        )
        .reset_index()
    )

    report["reconciled"] = (
        report["rows_in"]
        == report["loaded"] + report["corrected"] + report["set_aside"]
    )

    return report


if __name__ == "__main__":
    from src.loader import load_all_monthly_files

    # Load staged records
    df = load_all_monthly_files()

    # Run validation
    validated_df = validate_harvest_data(df)

    # Generate reconciliation report
    report_df = generate_validation_report(validated_df)

    # Separate records
    loaded = validated_df[validated_df["validation_status"] == "LOADED"]

    corrected = validated_df[validated_df["validation_status"] == "CORRECTED"]

    set_aside = validated_df[validated_df["validation_status"] == "SET_ASIDE"]

    print("\nVALIDATION SUMMARY")
    print("Total records:", len(validated_df))
    print("Loaded:", len(loaded))
    print("Corrected:", len(corrected))
    print("Set aside:", len(set_aside))

    print("\nFILE RECONCILIATION")
    print(report_df.to_string(index=False))
