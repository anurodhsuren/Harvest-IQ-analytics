# HarvestIQ Analytics — Week 1 Design Document

## 1. Overview
Pre-build architecture and data contract specification for **Harvest-IQ-analytics**, validating raw harvest records before analytical processing and net realisation reporting.

## 2. Data Flow
1. **Ingestion**: Raw harvest records are loaded into a DataFrame (Pandas / Polars) and queried/staged with DuckDB as needed.
2. **Schema Validation (`src/schemas.py` & `src/pipeline.py`)**: `HarvestRecordSchema` enforces types (`coerce=True`), rejects extra columns (`strict=True`), and checks constraints (`record_id > 0` and unique, `yield_kg >= 0`, `moisture_pct` between `0` and `100` or null). Lazy validation collects all failure cases before raising a clear error.
3. **Transformation & Analytics**: Validated records pass into unit standardization and net realisation calculations.

## 3. Unit Conversion Rules
- **Weight / Yield**: Standardize incoming weight units (e.g., quintals or metric tons) to kilograms (`kg`):
  - `1 quintal = 100 kg`
  - `1 metric ton = 1,000 kg`
- **Moisture**: Stored as percentage (`0–100%`). Where dry-weight normalization is required, apply moisture adjustment consistently across batches.

## 4. Net Realisation Calculation
- **Gross Value**: `gross_value = net_weight_kg * unit_price_per_kg` (or equivalent rate per unit after weight conversion).
- **Deductions**: Sum applicable batch deductions such as mandi/market fees, transport/freight charges, handling/loading costs, and quality/moisture cuts.
- **Net Realisation**:
  $$\text{Net Realisation} = \text{Gross Value} - \text{Total Deductions}$$

## 5. Work Split

| Area | Owner |
|---|---|
| Loading | Anuj |
| Validation | Sujal |
| Market data | Karthikeyan |
| Dashboard | Animesh |

Each team member owns one area. Measures and SQL, the findings report and the data quality note: owners to be confirmed by the team.