import pandas as pd
import pandera as pa
from src.schemas import HarvestRecordSchema


def validate_harvest_data(df: pd.DataFrame) -> pd.DataFrame:
    try:
        return HarvestRecordSchema.validate(df, lazy=True)
    except pa.errors.SchemaErrors as exc:
        raise ValueError(f"Data validation failed:\n{exc.failure_cases}") from exc
