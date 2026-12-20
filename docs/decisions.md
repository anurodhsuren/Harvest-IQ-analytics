# Week 2 Loading Decisions

- **Scope**: Loaded 12 monthly CSVs (`KHAGS_pattis_2025_12.csv` to `2026_11.csv`) as plain text on `feat/week2-load-validate`, added `source_file` and `source_row_num`, hashed PII into `member_code`, and recorded per-file row counts with SHA-256 before/after checks.
- **Schema**: All 12 files share a single header set (`Unique header sets: 1`).
- **PII mapping**: `PARTY_NAME` and `MOBILE` are treated as PII fields for `member_code` hashing and excluded from tracked repo artifacts; `data/raw/` and `data/staged/` remain ignored.
