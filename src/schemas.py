import pandera as pa
from pandera.typing import Series


class HarvestRecordSchema(pa.DataFrameModel):
    record_id: Series[int] = pa.Field(gt=0, unique=True)
    yield_kg: Series[float] = pa.Field(ge=0, nullable=False)
    moisture_pct: Series[float] = pa.Field(ge=0, le=100, nullable=True)

    class Config:
        coerce = True
        strict = True
