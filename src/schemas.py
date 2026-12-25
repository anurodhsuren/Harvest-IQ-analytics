import pandera.pandas as pa
from pandera.typing import Series


class HarvestRecordSchema(pa.DataFrameModel):
    TXN_NO: Series[str] = pa.Field(nullable=False)
    TXN_DATE: Series[str] = pa.Field(nullable=False)
    TYPE: Series[str] = pa.Field(nullable=False)

    VARIETY: Series[str] = pa.Field(nullable=True)
    GRADE: Series[str] = pa.Field(nullable=True)

    QTY: Series[float] = pa.Field(ge=0, nullable=True)
    UNIT: Series[str] = pa.Field(nullable=True)
    RATE: Series[float] = pa.Field(ge=0, nullable=True)

    MARKET: Series[str] = pa.Field(nullable=True)
    FREIGHT: Series[float] = pa.Field(ge=0, nullable=True)
    COMMISSION: Series[float] = pa.Field(ge=0, nullable=True)

    class Config:
        coerce = True
        strict = False
