import csv
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
STAGED_DIR = Path("data/staged")
LOGS_DIR = Path("logs")

PII_NAME_COLS = {"FARMER_NAME", "FARMER", "NAME", "GROWER_NAME", "PARTY_NAME"}
PII_PHONE_COLS = {"PHONE", "MOBILE", "PHONE_NO", "MOBILE_NO", "CONTACT"}
SALT = "harvestiq_week2_salt"

EXPECTED_FILES = 12
EXPECTED_TOTAL_ROWS = 1555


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

    for file_path in files:
        before_hash = sha256_file(file_path)

        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            raw_header = next(reader, [])
            norm_header = [col.strip().upper() for col in raw_header]
            schema_profiles[file_path.name] = norm_header

            name_idx = next(
                (i for i, c in enumerate(norm_header) if c in PII_NAME_COLS), None
            )
            phone_idx = next(
                (i for i, c in enumerate(norm_header) if c in PII_PHONE_COLS), None
            )
            type_idx = next((i for i, c in enumerate(norm_header) if c == "TYPE"), None)
            party_idx = next(
                (i for i, c in enumerate(norm_header) if c == "PARTY_NAME"), None
            )

            file_data_rows = 0

            for row_num, row in enumerate(reader, start=1):
                if not any(cell.strip() for cell in row):
                    continue

                file_data_rows += 1

                farmer_name = (
                    row[name_idx].strip()
                    if name_idx is not None and name_idx < len(row)
                    else ""
                )

                farmer_phone = (
                    row[phone_idx].strip()
                    if phone_idx is not None and phone_idx < len(row)
                    else ""
                )

                row_type = (
                    row[type_idx].strip().lower()
                    if type_idx is not None and type_idx < len(row)
                    else ""
                )

                record = {
                    "source_file": file_path.name,
                    "source_row_num": row_num,
                }

                # Generate member code only for Collection and Purchase.
                if (
                    party_idx is not None
                    and party_idx < len(row)
                    and row_type in {"collection", "purchase"}
                ):
                    record["member_code"] = make_member_code(
                        row[party_idx], farmer_phone
                    )

                for i, col_name in enumerate(norm_header):
                    # Do not include phone columns in staged output.
                    if i == phone_idx:
                        continue

                    value = row[i].strip() if i < len(row) else ""

                    # Hash PARTY_NAME only for Collection and Purchase.
                    if i == party_idx and row_type in {"collection", "purchase"}:
                        value = make_member_code(value, farmer_phone)

                    record[col_name] = value

                all_staged_rows.append(record)

        after_hash = sha256_file(file_path)

        count_rows.append(
            {
                "source_file": file_path.name,
                "rows_in": file_data_rows,
                "sha256_before": before_hash,
                "sha256_after": after_hash,
                "checksum_match": before_hash == after_hash,
            }
        )

    if all_staged_rows:
        output_cols = []
        for r in all_staged_rows:
            for k in r.keys():
                if k not in output_cols:
                    output_cols.append(k)

        with (STAGED_DIR / "staged_transactions.csv").open(
            "w", encoding="utf-8", newline=""
        ) as f:
            writer = csv.DictWriter(f, fieldnames=output_cols)
            writer.writeheader()
            writer.writerows(all_staged_rows)

    with (LOGS_DIR / "file_row_counts.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "source_file",
                "rows_in",
                "sha256_before",
                "sha256_after",
                "checksum_match",
            ],
        )
        writer.writeheader()
        writer.writerows(count_rows)

    total_rows = sum(r["rows_in"] for r in count_rows)

    print("Files processed:", len(files))
    print("Total rows:", total_rows)
    print("Rows staged:", len(all_staged_rows))
    print("All checksums match:", all(r["checksum_match"] for r in count_rows))

    if len(files) != EXPECTED_FILES:
        print(f"WARNING: Expected {EXPECTED_FILES} files, found {len(files)}")

    if total_rows != EXPECTED_TOTAL_ROWS:
        print(f"WARNING: Expected {EXPECTED_TOTAL_ROWS} rows, found {total_rows}")
    else:
        print("Row count check: PASSED")

    print("Header profiles:", json.dumps(schema_profiles, indent=2))
    return pd.DataFrame(all_staged_rows)


if __name__ == "__main__":
    load_all_monthly_files()
