from pathlib import Path
import csv
import hashlib
import json
import re

RAW_DIR = Path("data/raw")
STAGED_DIR = Path("data/staged")
LOGS_DIR = Path("logs")

PII_NAME_COLS = {"FARMER_NAME", "FARMER", "NAME", "GROWER_NAME", "PARTY_NAME"}
PII_PHONE_COLS = {"PHONE", "MOBILE", "PHONE_NO", "MOBILE_NO", "CONTACT", "MOBILE_NO"}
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

    for file_path in files:
        before_hash = sha256_file(file_path)

        with file_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            raw_header = next(reader, [])
            norm_header = [col.strip().upper() for col in raw_header]
            schema_profiles[file_path.name] = norm_header

            name_idx = next((i for i, c in enumerate(norm_header) if c in PII_NAME_COLS), None)
            phone_idx = next((i for i, c in enumerate(norm_header) if c in PII_PHONE_COLS), None)

            file_data_rows = 0
            for row_num, row in enumerate(reader, start=1):
                if not any(cell.strip() for cell in row):
                    continue
                file_data_rows += 1

                farmer_name = row[name_idx] if name_idx is not None and name_idx < len(row) else ""
                farmer_phone = row[phone_idx] if phone_idx is not None and phone_idx < len(row) else ""
                member_code = make_member_code(farmer_name, farmer_phone)

                record = {
                    "source_file": file_path.name,
                    "source_row_num": row_num,
                    "member_code": member_code,
                }

                for i, col_name in enumerate(norm_header):
                    if i in (name_idx, phone_idx):
                        continue
                    record[col_name] = row[i].strip() if i < len(row) else ""

                all_staged_rows.append(record)

        after_hash = sha256_file(file_path)
        count_rows.append({
            "source_file": file_path.name,
            "rows_in": file_data_rows,
            "sha256_before": before_hash,
            "sha256_after": after_hash,
            "checksum_match": before_hash == after_hash,
        })

    if all_staged_rows:
        output_cols = []
        for r in all_staged_rows:
            for k in r.keys():
                if k not in output_cols:
                    output_cols.append(k)

        with (STAGED_DIR / "staged_transactions.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=output_cols)
            writer.writeheader()
            writer.writerows(all_staged_rows)

    with (LOGS_DIR / "file_row_counts.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["source_file", "rows_in", "sha256_before", "sha256_after", "checksum_match"],
        )
        writer.writeheader()
        writer.writerows(count_rows)

    print("Files processed:", len(files))
    print("Total rows:", sum(r["rows_in"] for r in count_rows))
    print("Header profiles:", json.dumps(schema_profiles, indent=2))


if __name__ == "__main__":
    load_all_monthly_files()
