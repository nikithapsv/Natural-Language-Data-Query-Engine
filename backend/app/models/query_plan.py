from __future__ import annotations

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class Operation(str, Enum):
    SELECTION = "selection"
    AGGREGATION = "aggregation"
    GROUPED_AGGREGATION = "grouped_aggregation"
    TOP_N = "top_n"
    RANK = "rank"
    COUNT = "count"
    PERCENTAGE = "percentage"
    MISSING_VALUES = "missing_values"
    STATISTICAL_SUMMARY = "statistical_summary"
    DATE_TREND = "date_trend"
    DISTRIBUTION = "distribution"
    EDA = "eda"


class FilterCondition(BaseModel):
    column: str
    operator: Literal[
        "equals", "not_equals", "greater_than", "less_than", "greater_or_equal",
        "less_or_equal", "contains", "starts_with", "ends_with", "is_null", "is_not_null",
        "after", "before", "between"
    ]
    value: Any | None = None
    value_end: Any | None = None


class FilterGroup(BaseModel):
    logic: Literal["and", "or"] = "and"
    conditions: list[FilterCondition] = Field(default_factory=list)


class Aggregation(BaseModel):
    function: Literal["count", "sum", "mean", "median", "min", "max", "std", "var"]
    column: str | None = None


class SortSpec(BaseModel):
    column: str
    direction: Literal["asc", "desc"] = "desc"


class VisualizationSpec(BaseModel):
    recommended: bool = False
    type: Literal["bar", "line", "pie", "histogram", "scatter"] | None = None
    x: str | None = None
    y: str | None = None


class QueryPlan(BaseModel):
    operation: Operation
    select: list[str] = Field(default_factory=list)
    filters: FilterGroup = Field(default_factory=FilterGroup)
    group_by: list[str] = Field(default_factory=list)
    aggregation: Aggregation | None = None
    aggregations: list[Aggregation] = Field(default_factory=list)
    sort: SortSpec | None = None
    limit: int | None = Field(default=None, ge=1, le=500)
    rank: int | None = Field(default=None, ge=1, le=500)
    date_granularity: Literal["year", "month", "quarter", "day"] | None = None
    having: FilterCondition | None = None
    min_group_size: int | None = Field(default=None, ge=1)
    comparison_to_average: bool = False
    visualization: VisualizationSpec = Field(default_factory=VisualizationSpec)
    confidence: float = Field(ge=0, le=1)
    detected_intent: str
    unresolved_terms: list[str] = Field(default_factory=list)
