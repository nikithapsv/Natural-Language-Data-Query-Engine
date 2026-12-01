from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd
from fastapi.encoders import jsonable_encoder
from app.models.query_plan import Operation, QueryPlan
from app.services.pandas_executor import ExecutionResult


class ResultFormatter:
    def format(self, question: str, plan: QueryPlan, result: ExecutionResult) -> dict[str, Any]:
        answer = self._answer(plan, result)
        data = self._data(result)
        response_type = "scalar" if result.kind in {"scalar", "comparison"} else "table"
        return {"type": response_type, "answer": answer, "explanation": self._explanation(plan), "data": data}

    def _answer(self, plan: QueryPlan, result: ExecutionResult) -> str:
        if plan.operation == Operation.COUNT:
            return f"There are {result.scalar:,} matching records."
        if plan.operation == Operation.PERCENTAGE:
            if plan.group_by:
                return f"Here is the percentage breakdown by {plan.group_by[0]}."
            payload = result.data
            return f"{payload['count']:,} of {payload['total']:,} records match your request ({payload['percentage']:.2f}%)."
        if plan.operation == Operation.AGGREGATION and plan.aggregation:
            if len(plan.aggregations) > 1:
                column = plan.aggregation.column or "records"
                values = "; ".join(
                    f"{self._aggregation_label(function)}: {self._format_scalar(value)}"
                    for function, value in result.data.items()
                )
                return f"For {column}, {values}."
            label = {"mean": "average", "sum": "total", "min": "minimum", "max": "maximum", "std": "standard deviation", "var": "variance"}.get(plan.aggregation.function, plan.aggregation.function)
            value = self._format_scalar(result.scalar)
            return f"The {label} {plan.aggregation.column or 'record count'} is {value}."
        if plan.operation == Operation.MISSING_VALUES:
            count = len(result.data)
            return "No columns contain missing values." if count == 0 else f"{count} column(s) contain missing values."
        if plan.operation == Operation.STATISTICAL_SUMMARY:
            return "Here is the statistical summary of numeric columns."
        if plan.operation == Operation.DISTRIBUTION:
            return f"Here is the distribution of {plan.select[0] if plan.select else 'the numeric data'}."
        if result.kind == "comparison":
            item = result.data
            return f"{item['period']} has the highest value ({self._format_scalar(item['value'])}), compared with an average monthly value of {self._format_scalar(item['average'])}."
        if plan.operation == Operation.GROUPED_AGGREGATION:
            return f"Here are the grouped {plan.aggregation.function if plan.aggregation else 'count'} results by {', '.join(plan.group_by)}."
        if plan.operation == Operation.DATE_TREND:
            return f"Here is the {plan.date_granularity}ly trend."
        if plan.operation == Operation.RANK:
            return f"Here is the record or records with the {plan.rank}{self._ordinal_suffix(plan.rank or 1)} ranked {plan.sort.column if plan.sort else 'value'} (ties are included)."
        if plan.operation == Operation.TOP_N:
            return f"Here are the requested top {len(result.data)} records."
        return f"Found {len(result.data)} matching record(s)."

    @staticmethod
    def _ordinal_suffix(value: int) -> str:
        return "th" if 10 <= value % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(value % 10, "th")

    @staticmethod
    def _aggregation_label(function: str) -> str:
        return {"mean": "average", "sum": "total", "min": "minimum", "max": "maximum", "std": "standard deviation", "var": "variance"}.get(function, function)

    @staticmethod
    def _format_scalar(value: Any) -> str:
        if isinstance(value, (float, np.floating)):
            return f"{value:,.2f}"
        return f"{value:,}" if isinstance(value, (int, np.integer)) else str(value)

    @staticmethod
    def _data(result: ExecutionResult) -> Any:
        if isinstance(result.data, pd.DataFrame):
            frame = result.data.replace({np.nan: None})
            return jsonable_encoder(frame.to_dict(orient="records"))
        return jsonable_encoder(result.data)

    @staticmethod
    def _explanation(plan: QueryPlan) -> str:
        parts: list[str] = []
        if plan.filters.conditions:
            rendered = [f"{item.column} {item.operator.replace('_', ' ')} {item.value}" for item in plan.filters.conditions]
            parts.append("filtered where " + f" {plan.filters.logic} ".join(rendered))
        if plan.group_by:
            parts.append(f"grouped by {', '.join(plan.group_by)}")
        if plan.aggregation:
            target = plan.aggregation.column or "records"
            parts.append(f"calculated {plan.aggregation.function} of {target}")
        if plan.sort:
            parts.append(f"sorted {plan.sort.column} {plan.sort.direction}ending")
        if plan.limit:
            parts.append(f"kept the first {plan.limit} result(s)")
        if not parts:
            parts.append("selected the requested data")
        return "I " + ", ".join(parts) + "."
