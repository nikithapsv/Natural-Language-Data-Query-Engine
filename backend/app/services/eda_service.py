from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd


class EDAService:
    def analyze(self, df: pd.DataFrame, profile: dict[str, Any]) -> dict[str, Any]:
        numeric = profile.get("numeric_columns", [])
        categorical = profile.get("categorical_columns", [])
        missing = pd.DataFrame({
            "column": df.columns.astype(str), "missing_count": df.isna().sum().to_numpy(),
            "missing_percentage": df.isna().mean().mul(100).round(2).to_numpy(),
        })
        numerical_statistics = df[numeric].describe().transpose().reset_index(names="column") if numeric else pd.DataFrame()
        categories: list[dict[str, Any]] = []
        for column in categorical:
            series = df[column].dropna()
            top = series.mode().iloc[0] if not series.mode().empty else None
            categories.append({"column": column, "unique": int(series.nunique()), "most_frequent": self._value(top), "frequency": int((series == top).sum()) if top is not None else 0})
        correlation = df[numeric].corr().round(3) if len(numeric) > 1 else pd.DataFrame()
        outliers: list[dict[str, Any]] = []
        for column in numeric:
            values = df[column].dropna()
            if values.empty:
                continue
            q1, q3 = values.quantile([0.25, 0.75])
            iqr = q3 - q1
            count = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
            outliers.append({"column": column, "outlier_count": count, "outlier_percentage": round(count / len(values) * 100, 2)})
        insights = self._insights(df, missing, categories, correlation, outliers)
        return {
            "overview": {"rows": int(len(df)), "columns": int(len(df.columns)), "memory_usage_bytes": int(df.memory_usage(deep=True).sum()), "duplicate_rows": int(df.duplicated().sum())},
            "missing_values": self._records(missing[missing["missing_count"] > 0]),
            "numerical_statistics": self._records(numerical_statistics),
            "categorical_analysis": categories,
            "correlation": self._records(correlation.reset_index(names="column")) if not correlation.empty else [],
            "outliers": outliers,
            "insights": insights,
        }

    def _insights(self, df: pd.DataFrame, missing: pd.DataFrame, categories: list[dict[str, Any]], correlation: pd.DataFrame, outliers: list[dict[str, Any]]) -> list[str]:
        insights: list[str] = []
        for row in missing[missing["missing_count"] > 0].itertuples():
            insights.append(f"{row.column} has {row.missing_percentage:.1f}% missing values.")
        for category in categories:
            if category["most_frequent"] is not None:
                insights.append(f"{category['most_frequent']} is the most frequent value in {category['column']} ({category['frequency']} records).")
                break
        if not correlation.empty:
            pairs = correlation.where(np.triu(np.ones(correlation.shape), k=1).astype(bool)).stack()
            if not pairs.empty:
                (first, second), value = pairs.abs().sort_values(ascending=False).index[0], pairs.loc[pairs.abs().sort_values(ascending=False).index[0]]
                if abs(value) >= 0.4:
                    direction = "positive" if value > 0 else "negative"
                    insights.append(f"{first} and {second} show a {direction} correlation ({value:.2f}).")
        for outlier in outliers:
            if outlier["outlier_count"]:
                insights.append(f"{outlier['outlier_percentage']:.1f}% of {outlier['column']} values are IQR outliers.")
        return insights or ["No prominent missing-value, categorical, correlation, or IQR-outlier pattern was detected."]

    @staticmethod
    def _value(value: Any) -> Any:
        return value.item() if isinstance(value, np.generic) else value

    @staticmethod
    def _records(dataframe: pd.DataFrame) -> list[dict[str, Any]]:
        return dataframe.replace({np.nan: None}).to_dict(orient="records")

