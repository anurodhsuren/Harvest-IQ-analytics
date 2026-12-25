from pathlib import Path

import duckdb
import pandas as pd

from src.loader import load_all_monthly_files


# --------------------------------------------------
# 1. Define paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DB_PATH = DATABASE_DIR / "harvest_iq.duckdb"

VALIDATED_PATH = BASE_DIR / "logs" / "validated_transactions.csv"
SET_ASIDE_PATH = BASE_DIR / "logs" / "set_aside_transactions.csv"


# --------------------------------------------------
# 2. Load raw transactions
# --------------------------------------------------

print("\nLoading raw transactions...")

raw_df = load_all_monthly_files()

if raw_df.empty:
    raise ValueError("No raw transactions were loaded.")

print(f"Raw records loaded: {len(raw_df)}")


# --------------------------------------------------
# 3. Read validation outputs
# --------------------------------------------------

if not VALIDATED_PATH.exists() or not SET_ASIDE_PATH.exists():
    raise FileNotFoundError(
        "Validation CSV files are missing. Run python -m src.validation first."
    )

validated_df = pd.read_csv(VALIDATED_PATH)
set_aside_df = pd.read_csv(SET_ASIDE_PATH)

print(f"Validated records: {len(validated_df)}")
print(f"Set-aside records: {len(set_aside_df)}")


# --------------------------------------------------
# 4. Prepare status mappings
# --------------------------------------------------

status_mapping = {
    "LOADED": "loaded",
    "CORRECTED": "loaded with correction",
}

unexpected_statuses = set(validated_df["validation_status"].dropna().unique()) - set(
    status_mapping.keys()
)

if unexpected_statuses:
    raise ValueError(f"Unexpected validation statuses: {unexpected_statuses}")

if set(set_aside_df["validation_status"].dropna().unique()) != {"SET_ASIDE"}:
    raise ValueError("Unexpected status found in set-aside CSV.")

validated_statuses = validated_df[
    ["source_file", "source_row_num", "validation_status"]
].copy()

validated_statuses["status"] = validated_statuses["validation_status"].map(
    status_mapping
)

set_aside_statuses = set_aside_df[["source_file", "source_row_num"]].copy()

set_aside_statuses["status"] = "set aside"

status_df = pd.concat(
    [
        validated_statuses[["source_file", "source_row_num", "status"]],
        set_aside_statuses,
    ],
    ignore_index=True,
)


# --------------------------------------------------
# 5. Validate matching keys
# --------------------------------------------------


def prepare_keys(df):
    df = df.copy()
    df["source_file"] = df["source_file"].astype(str)
    df["source_row_num"] = pd.to_numeric(df["source_row_num"], errors="raise").astype(
        "int64"
    )
    return df


raw_df = prepare_keys(raw_df)
status_df = prepare_keys(status_df)

if raw_df.duplicated(["source_file", "source_row_num"]).any():
    raise ValueError("Duplicate keys found in raw transactions.")

if status_df.duplicated(["source_file", "source_row_num"]).any():
    raise ValueError("Duplicate keys found in validation results.")

if len(status_df) != len(raw_df):
    raise ValueError(
        f"Record count mismatch: raw={len(raw_df)}, classified={len(status_df)}"
    )

key_check = raw_df[["source_file", "source_row_num"]].merge(
    status_df[["source_file", "source_row_num"]],
    on=["source_file", "source_row_num"],
    how="left",
    indicator=True,
    validate="one_to_one",
)

if (key_check["_merge"] != "both").any():
    raise ValueError("Some raw records have no matching validation result.")

print("All raw records have exactly one matching validation result.")


# --------------------------------------------------
# 6. Create DuckDB table and add status column
# --------------------------------------------------

print("\nCreating DuckDB database...")

con = duckdb.connect(str(DB_PATH))

try:
    con.register("raw_df", raw_df)

    # Rebuild the table from the current raw data.
    con.execute("""
        CREATE OR REPLACE TABLE raw_transactions AS
        SELECT * FROM raw_df
    """)

    # Add a status column with a blank default.
    con.execute("""
        ALTER TABLE raw_transactions
        ADD COLUMN status VARCHAR DEFAULT ''
    """)

    # Register the validation status mapping.
    con.register("status_df", status_df)

    # Update each raw transaction using its matching source key.
    con.execute("""
        UPDATE raw_transactions AS r
        SET status = s.status
        FROM status_df AS s
        WHERE r.source_file = s.source_file
          AND r.source_row_num = s.source_row_num
    """)

    # --------------------------------------------------
    # 7. Count records by status
    # --------------------------------------------------

    print("\nSTATUS COUNTS")

    counts = con.execute("""
        SELECT status, COUNT(*) AS row_count
        FROM raw_transactions
        GROUP BY status
        ORDER BY
            CASE status
                WHEN 'loaded' THEN 1
                WHEN 'loaded with correction' THEN 2
                WHEN 'set aside' THEN 3
                ELSE 4
            END
    """).fetchdf()

    print(counts.to_string(index=False))

    # --------------------------------------------------
    # 8. Final reconciliation
    # --------------------------------------------------

    total_result = con.execute("""
        SELECT COUNT(*) FROM raw_transactions
    """).fetchone()

    if total_result is None:
        raise RuntimeError("Failed to count raw records.")

    total = total_result[0]

    blank_count_result = con.execute("""
        SELECT COUNT(*)
        FROM raw_transactions
        WHERE status IS NULL OR TRIM(status) = ''
    """).fetchone()

    if blank_count_result is None:
        raise RuntimeError("Failed to count records with blank statuses.")

    blank_count = blank_count_result[0]

    classified_count_result = con.execute("""
        SELECT COUNT(*)
        FROM raw_transactions
        WHERE status IN (
            'loaded',
            'loaded with correction',
            'set aside'
        )
    """).fetchone()

    if classified_count_result is None:
        raise RuntimeError("Failed to count records with valid statuses.")

    classified_count = classified_count_result[0]

    print("\nFINAL RECONCILIATION")
    print(f"Total raw records: {total}")
    print(f"Classified records: {classified_count}")
    print(f"Blank or missing statuses: {blank_count}")

    if total != len(raw_df):
        raise ValueError("Raw table record count does not match source data.")

    if blank_count != 0:
        raise ValueError("Some records still have blank statuses.")

    if classified_count != total:
        raise ValueError("Not every raw record has a valid status.")

    print("\nSUCCESS: Every raw transaction has exactly one status.")
    print(f"Database saved at: {DB_PATH}")

finally:
    con.close()
