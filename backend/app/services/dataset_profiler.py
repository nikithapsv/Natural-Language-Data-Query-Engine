from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from app.utils.type_detection import infer_column_kinds


class DatasetProfiler:
    def profile(self, df: pd.DataFrame, dataset_name: str, sheets: list[str], active_sheet: str) -> dict[str, Any]:
        numeric, categorical, dates = infer_column_kinds(df)
        columns_info = []
        for column in df.columns:
            series = df[column]
            samples = [self._json_value(v) for v in series.dropna().head(5).tolist()]
            columns_info.append({
                "name": str(column),
                "dtype": str(series.dtype),
                "missing": int(series.isna().sum()),
                "missing_percentage": round(float(series.isna().mean() * 100), 2),
                "unique": int(series.nunique(dropna=True)),
                "sample_values": samples,
                "value_options": [self._json_value(v) for v in series.dropna().astype(str).drop_duplicates().head(100).tolist()]
                if str(column) in categorical and series.nunique(dropna=True) <= 100 else [],
            })
        return {
            "dataset_name": dataset_name,
            "active_sheet": active_sheet,
            "sheets": sheets,
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "columns_info": columns_info,
            "numeric_columns": numeric,
            "categorical_columns": categorical,
            "date_columns": dates,
            "duplicate_rows": int(df.duplicated().sum()),
            "memory_usage_bytes": int(df.memory_usage(deep=True).sum()),
        }

    @staticmethod
    def _json_value(value: Any) -> Any:
        if isinstance(value, (pd.Timestamp, np.datetime64)):
            return str(value)
        if isinstance(value, np.generic):
            return value.item()
        return value
