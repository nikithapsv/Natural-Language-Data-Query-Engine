from __future__ import annotations

import re
import pandas as pd

DATE_NAME_PATTERN = re.compile(r"(date|time|month|year|day|joined|created|updated|hired|ordered)", re.I)
NUMERIC_NAME_PATTERN = re.compile(
    r"(age|salary|income|revenue|sales|amount|price|cost|profit|score|quantity|count|rate|discount|value|balance|total)",
    re.I,
)


def _parse_numeric_series(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype("string")
        .str.strip()
        .str.replace(r"^\((.*)\)$", r"-\1", regex=True)
        .str.replace(r"[,$₹€£%]", "", regex=True)
        .str.replace(",", "", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def infer_column_kinds(df: pd.DataFrame) -> tuple[list[str], list[str], list[str]]:
    numeric = [str(col) for col in df.select_dtypes(include="number").columns]
    dates = [str(col) for col in df.select_dtypes(include=["datetime", "datetimetz"]).columns]
    for column in df.columns:
        name = str(column)
        if name in numeric or name in dates:
            continue
        series = df[column].dropna()
        if series.empty or len(series) < 3:
            continue
        if DATE_NAME_PATTERN.search(name):
            parsed = pd.to_datetime(series.head(200), errors="coerce")
            if parsed.notna().mean() >= 0.8:
                df[column] = pd.to_datetime(df[column], errors="coerce")
                dates.append(name)
            continue
        if NUMERIC_NAME_PATTERN.search(name):
            parsed = _parse_numeric_series(series.head(200))
            if parsed.notna().mean() >= 0.8:
                df[column] = _parse_numeric_series(df[column])
                numeric.append(name)
    categorical = [str(c) for c in df.columns if str(c) not in numeric and str(c) not in dates]
    return numeric, categorical, dates
