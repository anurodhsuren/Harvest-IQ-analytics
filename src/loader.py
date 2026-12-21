
from pathlib import Path
import csv
import hashlib
import json
import re

RAW_DIR = Path("data/raw")
STAGED_DIR = Path("data/staged")
LOGS_DIR = Path("logs")

PII_PHONE_COLS = {
    "PHONE",
    "MOBILE",
    "PHONE_NO",
    "MOBILE_NO",
    "CONTACT"
}

SALT = "harvestiq_week2_salt"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()

    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)

    return h.hexdigest()


def make_member_code(name: str, phone: str) -> str:
    clean_name = re.sub(r"\s+", " ", (name or "").strip().lower())
    clean_phone = re.sub(r"\D", "", (phone or "").strip())

    key = f"{SALT}:{clean_name}:{clean_phone}".encode("utf-8")
    digest = hashlib.sha256(key).hexdigest()[:8].upper()

    return f"MBR-{digest}"


def load_all_monthly_files():

    STAGED_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(RAW_DIR.glob("*.csv"))

    all_staged_rows = []
    count_rows = []
    schema_profiles = {}
    error_rows = []

    for file_path in files:

        before_hash = sha256_file(file_path)

        file_data_rows = 0
        file_loaded = False

        with file_path.open(
            "r", encoding="utf-8-sig", newline=""
        ) as f:

            reader = csv.reader(f)

            raw_header = next(reader, [])
            norm_header = [col.strip().upper() for col in raw_header]

            schema_profiles[file_path.name] = norm_header

            # Identify required columns
            party_idx = next(
                (i for i, c in enumerate(norm_header)
                 if c == "PARTY_NAME"),
                None
            )

            type_idx = next(
                (i for i, c in enumerate(norm_header)
                 if c == "TYPE"),
                None
            )

            # Identify phone-related columns
            phone_indices = [
                i for i, c in enumerate(norm_header)
                if c in PII_PHONE_COLS
            ]

            # Check for missing required columns
            missing_columns = []

            if party_idx is None:
                missing_columns.append("PARTY_NAME")

            if type_idx is None:
                missing_columns.append("TYPE")

            if missing_columns:

                error_rows.append({
                    "source_file": file_path.name,
                    "error": (
                        "Missing required columns: "
                        + ", ".join(missing_columns)
                    )
                })

                print(
                    f"Skipped {file_path.name}: "
                    "missing required columns"
                )

            else:

                file_loaded = True

                for row_num, row in enumerate(reader, start=1):

                    if not any(cell.strip() for cell in row):
                        continue

                    file_data_rows += 1

                    # Read transaction type
                    row_type = (
                        row[type_idx].strip().casefold()
                        if type_idx < len(row)
                        else ""
                    )

                    # Read PARTY_NAME
                    party_name = (
                        row[party_idx].strip()
                        if party_idx < len(row)
                        else ""
                    )

                    # Get first available phone number
                    farmer_phone = ""

                    for idx in phone_indices:
                        if idx < len(row) and row[idx].strip():
                            farmer_phone = row[idx].strip()
                            break

                    record = {
                        "source_file": file_path.name,
                        "source_row_num": row_num,
                    }

                    for i, col_name in enumerate(norm_header):

                        # Exclude phone-number columns
                        if i in phone_indices:
                            continue

                        value = (
                            row[i].strip()
                            if i < len(row)
                            else ""
                        )

                        # Hash only Collection and Purchase
                        if (
                            i == party_idx
                            and row_type in {
                                "collection",
                                "purchase"
                            }
                        ):
                            value = make_member_code(
                                party_name,
                                farmer_phone
                            )

                        record[col_name] = value

                    all_staged_rows.append(record)

        # Verify original file remains unchanged
        after_hash = sha256_file(file_path)

        count_rows.append({
            "source_file": file_path.name,
            "rows_in": file_data_rows,
            "sha256_before": before_hash,
            "sha256_after": after_hash,
            "checksum_match": before_hash == after_hash,
            "status": "loaded" if file_loaded else "skipped",
        })

    # Write staged dataset
    if all_staged_rows:

        output_cols = []

        for r in all_staged_rows:
            for k in r.keys():
                if k not in output_cols:
                    output_cols.append(k)

        with (
            STAGED_DIR / "staged_transactions.csv"
        ).open("w", encoding="utf-8", newline="") as f:

            writer = csv.DictWriter(
                f,
                fieldnames=output_cols
            )

            writer.writeheader()
            writer.writerows(all_staged_rows)

    # Write row-count report
    with (
        LOGS_DIR / "file_row_counts.csv"
    ).open("w", encoding="utf-8", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source_file",
                "rows_in",
                "sha256_before",
                "sha256_after",
                "checksum_match",
                "status",
            ],
        )

        writer.writeheader()
        writer.writerows(count_rows)

    # Write loading errors to the csv file
    with (
        LOGS_DIR / "loading_errors.csv"
    ).open("w", encoding="utf-8", newline="") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=["source_file", "error"]
        )

        writer.writeheader()
        writer.writerows(error_rows)

    # Final summary
    total_rows = sum(
        r["rows_in"] for r in count_rows
        if r["status"] == "loaded"
    )

    loaded_files = sum(
        1 for r in count_rows
        if r["status"] == "loaded"
    )

    skipped_files = sum(
        1 for r in count_rows
        if r["status"] == "skipped"
    )

    print("\nLoading Summary")
    print("-------------------------")
    print("Files found:", len(files))
    print("Files loaded:", loaded_files)
    print("Files skipped:", skipped_files)
    print("Total rows loaded:", total_rows)
    print("Errors recorded:", len(error_rows))

    print(
        "All checksums match:",
        all(r["checksum_match"] for r in count_rows)
    )


if __name__ == "__main__":
    load_all_monthly_files()
