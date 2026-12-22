# Week 2 Loading Decisions

- **Scope**: Loaded 12 monthly CSVs (`KHAGS_pattis_2025_12.csv` to `2026_11.csv`) as plain text on `feat/week2-load-validate`, added `source_file` and `source_row_num`, hashed PII into `member_code`, and recorded per-file row counts with SHA-256 before/after checks.
- **Schema**: All 12 files share a single header set (`Unique header sets: 1`).
- **PII mapping**: `PARTY_NAME` and `MOBILE` are treated as PII fields for `member_code` hashing and excluded from tracked repo artifacts; `data/raw/` and `data/staged/` remain ignored.

- **Validation rules**: Implemented transaction-level validation using Pandas, including checks for missing required fields, exact duplicates, test/demo placeholders, unsupported transaction types, invalid dates, and source-file month mismatches.
- **Transaction classification**: Categorises records into `LOADED`, `CORRECTED`, and `SET_ASIDE`, with reason codes and explanations for excluded or corrected records.
- **Business rules**: Excludes Purchase and Collection transactions from market sales analysis, with documented reasons.
- **Date normalisation**: Converts valid transaction dates into `YYYY-MM-DD` format while retaining the original date for auditing.
- **CSV exports**: Generates `validated_transactions.csv` (LOADED + CORRECTED) and `set_aside_transactions.csv` (SET_ASIDE).
- **Validation summary**: Processed 1,555 records: 281 LOADED, 1,107 CORRECTED, and 167 SET_ASIDE.
- **Reconciliation**: Generated a per-file validation report and verified that all 12 monthly files reconcile successfully.