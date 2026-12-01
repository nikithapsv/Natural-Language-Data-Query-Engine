from __future__ import annotations

from dataclasses import dataclass
from typing import Any
import pandas as pd
from app.core.exceptions import QueryValidationError
from app.models.query_plan import FilterCondition, FilterGroup, Operation, QueryPlan


@dataclass
class ExecutionResult:
    kind: str
    data: Any
    dataframe: pd.DataFrame | None
    scalar: Any | None = None


class PandasExecutor:
    """Executes only known, validated DataFrame operations; it never evaluates user text."""

    def execute(self, df: pd.DataFrame, plan: QueryPlan) -> ExecutionResult:
        working = self._apply_filters(df, plan.filters)
        if plan.operation == Operation.SELECTION:
            result = working[plan.select] if plan.select else working
            return ExecutionResult("table", result.head(plan.limit or 100), result.head(plan.limit or 100))
        if plan.operation == Operation.COUNT:
            return ExecutionResult("scalar", int(len(working)), None, int(len(working)))
        if plan.operation == Operation.PERCENTAGE:
            if plan.group_by:
                column = plan.group_by[0]
                counts = working.groupby(column, dropna=False).size().rename("count").reset_index()
                total = len(working)
                counts["percentage"] = (counts["count"] / total * 100).round(2) if total else 0.0
                return ExecutionResult("table", counts, counts)
            total = len(df)
            count = len(working)
            value = round(count / total * 100, 2) if total else 0.0
            return ExecutionResult("scalar", {"count": int(count), "total": int(total), "percentage": value}, None, value)
        if plan.operation == Operation.MISSING_VALUES:
            missing = pd.DataFrame({
                "column": df.columns.astype(str),
                "missing_count": df.isna().sum().to_numpy(),
                "missing_percentage": (df.isna().mean().mul(100).round(2)).to_numpy(),
            })
            return ExecutionResult("table", missing[missing["missing_count"] > 0], missing[missing["missing_count"] > 0])
        if plan.operation == Operation.STATISTICAL_SUMMARY:
            result = df.describe(include="number").transpose().reset_index(names="column")
            return ExecutionResult("table", result, result)
        if plan.operation == Operation.DISTRIBUTION:
            column = plan.select[0] if plan.select else df.select_dtypes(include="number").columns[0]
            values = working[[column]].dropna()
            return ExecutionResult("table", values, values)
        if plan.operation == Operation.AGGREGATION:
            assert plan.aggregation
            if len(plan.aggregations) > 1:
                values = {
                    aggregation.function: self._aggregate(working, aggregation.function, aggregation.column)
                    for aggregation in plan.aggregations
                }
                return ExecutionResult("scalar", values, None, values)
            value = self._aggregate(working, plan.aggregation.function, plan.aggregation.column)
            return ExecutionResult("scalar", value, None, value)
        if plan.operation == Operation.GROUPED_AGGREGATION:
            result = self._group_aggregate(working, plan)
            return ExecutionResult("table", result, result)
        if plan.operation == Operation.DATE_TREND:
            result = self._date_trend(working, plan)
            if plan.comparison_to_average and not result.empty:
                winner = result.iloc[0]
                average = float(result["value"].mean())
                scalar = {"period": str(winner["period"]), "value": float(winner["value"]), "average": average}
                return ExecutionResult("comparison", scalar, result, scalar)
            return ExecutionResult("table", result, result)
        if plan.operation in {Operation.TOP_N, Operation.RANK}:
            assert plan.sort
            ascending = plan.sort.direction == "asc"
            sorted_df = working.sort_values(plan.sort.column, ascending=ascending, kind="stable")
            if plan.operation == Operation.RANK:
                unique_values = sorted_df[plan.sort.column].dropna().drop_duplicates()
                if len(unique_values) < (plan.rank or 1):
                    raise QueryValidationError("There are not enough distinct values for that rank.")
                target = unique_values.iloc[(plan.rank or 1) - 1]
                result = sorted_df.loc[sorted_df[plan.sort.column] == target]
            else:
                result = sorted_df.head(plan.limit or 10)
            if plan.select:
                available = [column for column in plan.select if column in result.columns]
                if plan.sort.column not in available:
                    available.append(plan.sort.column)
                result = result[available]
            return ExecutionResult("table", result, result)
        raise QueryValidationError("This operation has not been implemented.")

    def _apply_filters(self, df: pd.DataFrame, group: FilterGroup) -> pd.DataFrame:
        if not group.conditions:
            return df
        masks = [self._condition_mask(df, condition) for condition in group.conditions]
        mask = masks[0]
        for next_mask in masks[1:]:
            mask = mask | next_mask if group.logic == "or" else mask & next_mask
        return df.loc[mask]

    @staticmethod
    def _condition_mask(df: pd.DataFrame, condition: FilterCondition) -> pd.Series:
        series = df[condition.column]
        op = condition.operator
        if op == "equals":
            return series.astype(str).str.casefold().eq(str(condition.value).casefold())
        if op == "not_equals":
            return ~series.astype(str).str.casefold().eq(str(condition.value).casefold())
        if op == "contains":
            return series.astype(str).str.contains(str(condition.value), case=False, na=False, regex=False)
        if op == "starts_with":
            return series.astype(str).str.startswith(str(condition.value), na=False)
        if op == "ends_with":
            return series.astype(str).str.endswith(str(condition.value), na=False)
        if op == "is_null":
            return series.isna()
        if op == "is_not_null":
            return series.notna()
        if op in {"after", "before", "between"}:
            values = pd.to_datetime(series, errors="coerce")
            start = pd.Timestamp(condition.value)
            if op == "after":
                return values > start
            if op == "before":
                return values < start
            return (values >= start) & (values <= pd.Timestamp(condition.value_end))
        if op == "greater_than":
            return series > condition.value
        if op == "less_than":
            return series < condition.value
        if op == "greater_or_equal":
            return series >= condition.value
        if op == "less_or_equal":
            return series <= condition.value
        raise QueryValidationError("The requested filter is not supported.")

    @staticmethod
    def _aggregate(df: pd.DataFrame, function: str, column: str | None) -> Any:
        if function == "count":
            return int(len(df) if column is None else df[column].count())
        assert column
        result = getattr(df[column], function)()
        return result.item() if hasattr(result, "item") else result

    def _group_aggregate(self, df: pd.DataFrame, plan: QueryPlan) -> pd.DataFrame:
        assert plan.aggregation and plan.group_by
        group_columns = plan.group_by
        group_sizes = df.groupby(group_columns, dropna=False).size()
        base = df
        if plan.min_group_size:
            retained = group_sizes[group_sizes >= plan.min_group_size].index
            if len(group_columns) == 1:
                base = df[df[group_columns[0]].isin(retained)]
            else:
                base = df.set_index(group_columns).loc[retained].reset_index()
        if plan.aggregation.function == "count":
            result = base.groupby(group_columns, dropna=False).size().rename("value").reset_index()
        else:
            assert plan.aggregation.column
            result = base.groupby(group_columns, dropna=False)[plan.aggregation.column].agg(plan.aggregation.function).rename("value").reset_index()
        if plan.having:
            result = result.loc[self._condition_mask(result, plan.having)]
        if plan.sort:
            result = result.sort_values(plan.sort.column, ascending=plan.sort.direction == "asc", kind="stable")
        if plan.limit:
            result = result.head(plan.limit)
        return result

    def _date_trend(self, df: pd.DataFrame, plan: QueryPlan) -> pd.DataFrame:
        assert plan.select and plan.aggregation
        date_column = plan.select[0]
        dates = pd.to_datetime(df[date_column], errors="coerce")
        clean = df.loc[dates.notna()].copy()
        clean["__period__"] = dates.loc[dates.notna()].dt.to_period({"year": "Y", "month": "M", "quarter": "Q", "day": "D"}[plan.date_granularity or "month"]).astype(str)
        if plan.aggregation.function == "count":
            result = clean.groupby("__period__").size().rename("value").reset_index(names="period")
        else:
            assert plan.aggregation.column
            result = clean.groupby("__period__")[plan.aggregation.column].agg(plan.aggregation.function).rename("value").reset_index(names="period")
        if plan.sort:
            result = result.sort_values("value", ascending=plan.sort.direction == "asc", kind="stable")
        else:
            result = result.sort_values("period")
        return result.head(plan.limit) if plan.limit else result
