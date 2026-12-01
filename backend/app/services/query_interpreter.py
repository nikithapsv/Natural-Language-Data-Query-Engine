from __future__ import annotations

import copy
import re
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from app.core.exceptions import AmbiguousColumnError, UnsupportedQueryError
from app.models.query_plan import (
    Aggregation, FilterCondition, FilterGroup, Operation, QueryPlan, SortSpec, VisualizationSpec,
)
from app.utils.column_matching import ColumnResolver
from app.utils.text_normalizer import normalize_text, normalized_tokens


AGGREGATION_PATTERNS = (
    (r"\bstandard deviation\b", "std"), (r"\baverage\b", "mean"), (r"\bmean\b", "mean"),
    (r"\btotal\b", "sum"), (r"\bsum\b", "sum"), (r"\bmedian\b", "median"),
    (r"\bminimum\b", "min"), (r"\bmin\b", "min"), (r"\bmaximum\b", "max"),
    (r"\bmax\b", "max"), (r"\bvariance\b", "var"), (r"\bstd\b", "std"),
)
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}


class QueryInterpreter(ABC):
    @abstractmethod
    def interpret(self, question: str, dataframe_metadata: dict[str, Any], previous_plan: QueryPlan | None = None) -> QueryPlan:
        """Convert natural language into a safe, structured QueryPlan."""


class RuleBasedInterpreter(QueryInterpreter):
    """Predictable pattern-based interpretation with intentionally conservative resolution."""

    def interpret(self, question: str, dataframe_metadata: dict[str, Any], previous_plan: QueryPlan | None = None) -> QueryPlan:
        text = normalize_text(question)
        columns = [item["name"] for item in dataframe_metadata["columns_info"]]
        numeric = dataframe_metadata.get("numeric_columns", [])
        dates = dataframe_metadata.get("date_columns", [])
        categorical = dataframe_metadata.get("categorical_columns", [])
        resolver = ColumnResolver(columns)

        if self._is_follow_up(text, previous_plan):
            return self._follow_up(text, previous_plan, resolver)

        if any(phrase in text for phrase in ("perform eda", "analyze this dataset", "analyse this dataset", "analyze dataset", "dataset insights")):
            return self._plan(Operation.EDA, "eda", confidence=0.99)
        if "missing value" in text or "missing values" in text or "null values" in text or "null value" in text:
            return self._plan(Operation.MISSING_VALUES, "missing_values", confidence=0.98)
        if "statistical summary" in text or "describe this dataset" in text or "summary of numerical" in text:
            return self._plan(Operation.STATISTICAL_SUMMARY, "statistical_summary", confidence=0.98)
        if "distribution" in text:
            target = self._find_column(text, resolver, numeric or columns, required=False)
            return self._plan(
                Operation.DISTRIBUTION, "distribution", select=[target] if target else [],
                visualization=VisualizationSpec(recommended=True, type="histogram", x=target), confidence=0.9 if target else 0.65,
            )

        filters = self._extract_filters(text, dataframe_metadata, resolver, dates, categorical)
        aggregations = self._find_aggregations(text, resolver, numeric, columns)
        aggregation = aggregations[0] if aggregations else None
        group_column = self._find_group_by(text, resolver, columns)
        limit = self._extract_limit(text)
        date_granularity = self._date_granularity(text)

        if self._is_date_trend(text, dates, date_granularity):
            date_column = self._find_date_column(text, resolver, dates)
            if not date_column:
                raise UnsupportedQueryError("I couldn't identify a date column for that time-based question.")
            if not aggregation:
                aggregation = Aggregation(function="count", column=None)
            return self._plan(
                Operation.DATE_TREND, "date_trend", filters=filters, aggregation=aggregation,
                select=[date_column], date_granularity=date_granularity or "month",
                sort=SortSpec(column="value", direction="desc") if self._has_highest_word(text) else None,
                limit=1 if self._has_highest_word(text) else limit,
                comparison_to_average="compare" in text and "average" in text,
                visualization=VisualizationSpec(recommended=True, type="line", x=date_column, y="value"), confidence=0.93,
            )

        if "percentage" in text or "percent" in text:
            if group_column and ("each" in text or "by" in text):
                return self._plan(
                    Operation.PERCENTAGE, "percentage_by_group", filters=filters, group_by=[group_column],
                    visualization=VisualizationSpec(recommended=True, type="bar", x=group_column, y="percentage"), confidence=0.94,
                )
            return self._plan(Operation.PERCENTAGE, "percentage", filters=filters, confidence=0.91 if filters.conditions else 0.7)

        # "count by category" and "employee count by department" are grouped counts.
        count_requested = any(token in text for token in ("how many", "count ", "number of", "employee count", "customers count"))
        if group_column and (count_requested or aggregation):
            if aggregation is None:
                aggregation = Aggregation(function="count", column=None)
            chart = "bar" if aggregation.function in {"count", "sum", "mean", "median", "min", "max"} else None
            sort = None
            if self._has_highest_word(text) or "top" in text:
                sort = SortSpec(column="value", direction="desc")
            min_group_size = self._extract_min_group_size(text)
            return self._plan(
                Operation.GROUPED_AGGREGATION, "grouped_aggregation", filters=filters, group_by=[group_column], aggregation=aggregation,
                aggregations=aggregations,
                sort=sort, limit=limit or (1 if self._has_highest_word(text) else None), min_group_size=min_group_size,
                visualization=VisualizationSpec(recommended=bool(chart), type=chart, x=group_column, y="value"), confidence=0.95,
            )

        if self._is_simple_count(text):
            return self._plan(Operation.COUNT, "count", filters=filters, confidence=0.97)

        if aggregation:
            if self._has_highest_word(text) and aggregation.function == "mean" and group_column:
                # normally caught above; retained as a clear rule for group winners
                return self._plan(Operation.GROUPED_AGGREGATION, "grouped_aggregation", filters=filters, group_by=[group_column], aggregation=aggregation, sort=SortSpec(column="value", direction="desc"), limit=1, confidence=0.94)
            return self._plan(Operation.AGGREGATION, "aggregation", filters=filters, aggregation=aggregation, aggregations=aggregations, confidence=0.96)

        sort_column = self._find_sort_column(text, resolver, numeric, columns)
        rank = self._extract_rank(text)
        if rank or self._has_highest_word(text) or self._has_lowest_word(text):
            if not sort_column:
                raise UnsupportedQueryError("I understood the ranking request but couldn't determine which column to rank by.")
            direction = "asc" if self._has_lowest_word(text) else "desc"
            selected = self._extract_selection(text, resolver, columns)
            return self._plan(
                Operation.RANK if rank else Operation.TOP_N, "ranking" if rank else "top_n", filters=filters,
                select=selected, sort=SortSpec(column=sort_column, direction=direction), rank=rank,
                limit=rank or limit or 1, confidence=0.94,
            )

        selected = self._extract_selection(text, resolver, columns)
        visualization = VisualizationSpec()
        if group_column and ("show" in text or "display" in text):
            # conversational shorthand: "show employees by department"
            return self._plan(Operation.GROUPED_AGGREGATION, "grouped_count", filters=filters, group_by=[group_column], aggregation=Aggregation(function="count"), visualization=VisualizationSpec(recommended=True, type="bar", x=group_column, y="value"), confidence=0.82)
        return self._plan(Operation.SELECTION, "selection", filters=filters, select=selected, limit=limit, visualization=visualization, confidence=0.9 if selected or filters.conditions else 0.72)

    @staticmethod
    def _plan(operation: Operation, detected_intent: str, confidence: float, **kwargs: Any) -> QueryPlan:
        return QueryPlan(operation=operation, detected_intent=detected_intent, confidence=confidence, **kwargs)

    @staticmethod
    def _is_follow_up(text: str, previous_plan: QueryPlan | None) -> bool:
        return bool(previous_plan and previous_plan.operation == Operation.GROUPED_AGGREGATION and re.search(r"^(only |show only |filter |above |below |departments? above )", text))

    def _follow_up(self, text: str, previous: QueryPlan, resolver: ColumnResolver) -> QueryPlan:
        plan = copy.deepcopy(previous)
        match = re.search(r"(?:above|over|greater than|below|under|less than)\s+([\d,.]+)", text)
        if not match or not plan.aggregation:
            raise UnsupportedQueryError("I could not safely apply that follow-up to the previous grouped result.")
        operator = "greater_than" if any(word in text for word in ("above", "over", "greater")) else "less_than"
        plan.having = FilterCondition(column="value", operator=operator, value=float(match.group(1).replace(",", "")))
        plan.detected_intent = "follow_up_group_filter"
        plan.confidence = 0.88
        return plan

    @staticmethod
    def _find_column(text: str, resolver: ColumnResolver, allowed: list[str], required: bool = False) -> str | None:
        normalized_text = normalize_text(text)
        found = [column for column in allowed if normalize_text(column) in normalized_text]
        if len(found) == 1:
            return found[0]
        candidates = resolver.candidates(text)
        candidates = [candidate for candidate in candidates if candidate.column in allowed]
        if candidates and (len(candidates) == 1 or candidates[0].score - candidates[1].score >= 0.08):
            return candidates[0].column
        if required:
            raise UnsupportedQueryError("I couldn't confidently determine the requested column.")
        return None

    def _find_aggregations(self, text: str, resolver: ColumnResolver, numeric: list[str], columns: list[str]) -> list[Aggregation]:
        functions: list[str] = []
        for pattern, function in AGGREGATION_PATTERNS:
            if re.search(pattern, text) and function not in functions:
                functions.append(function)
        if not functions:
            return []
        column = self._find_column(text, resolver, numeric, required=False)
        if not column:
            query_tokens = normalized_tokens(text)
            mentioned = [candidate for candidate in numeric if normalized_tokens(candidate) & query_tokens]
            if len(mentioned) == 1:
                column = mentioned[0]
        if functions == ["count"] and not column:
            return [Aggregation(function="count", column=None)]
        if not column and len(numeric) == 1:
            column = numeric[0]
        if not column:
            available = ", ".join(numeric[:12]) or "none"
            raise UnsupportedQueryError(
                f"I couldn't find a numeric column matching that request. "
                f"Available numeric columns in the active sheet: {available}."
            )
        return [Aggregation(function=function, column=column) for function in functions]

    def _find_group_by(self, text: str, resolver: ColumnResolver, columns: list[str]) -> str | None:
        patterns = [r"\bby ([a-z0-9_ ]+?)(?: with | but | only |$)", r"\bin each ([a-z0-9_ ]+?)(?:$| )"]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                phrase = match.group(1).strip()
                result = self._find_column(phrase, resolver, columns)
                if result:
                    return result
        for column in columns:
            normalized = normalize_text(column)
            if normalized and f"{normalized} with" in text:
                return column
        return None

    def _find_date_column(self, text: str, resolver: ColumnResolver, date_columns: list[str]) -> str | None:
        selected = self._find_column(text, resolver, date_columns)
        if selected:
            return selected
        if len(date_columns) == 1:
            return date_columns[0]
        return None

    def _find_sort_column(self, text: str, resolver: ColumnResolver, numeric: list[str], columns: list[str]) -> str | None:
        selected = self._find_column(text, resolver, numeric)
        if selected:
            return selected
        if any(token in text for token in ("paid", "earning", "earnings")):
            salary = resolver.resolve("salary")
            if salary:
                return salary
        return None

    def _extract_selection(self, text: str, resolver: ColumnResolver, columns: list[str]) -> list[str]:
        if not any(word in text for word in ("show", "display", "give", "list", "find", "who")):
            return []
        selection_text = text
        match = re.search(r"(?:show|display|give me|give|list|find)\s+(.+?)(?:\s+(?:with|where|whose|that)\s+|$)", text)
        if match:
            selection_text = match.group(1)
        # A request such as "show IT employees" has no explicit projection.
        if "name" not in selection_text and any(word in selection_text.split() for word in ("employee", "employees", "record", "records", "customer", "customers")):
            selection_text = ""
        selected = [column for column in columns if normalize_text(column) in selection_text]
        if "name" in selection_text and not selected:
            name_columns = [col for col in columns if normalize_text(col) in {"name", "first name", "last name", "full name", "employee name", "customer name"}]
            selected.extend(name_columns)
        if "name" in selection_text and selected:
            for col in columns:
                if normalize_text(col) in {"first name", "last name"} and col not in selected:
                    selected.append(col)
        return selected

    def _extract_filters(self, text: str, metadata: dict[str, Any], resolver: ColumnResolver, date_columns: list[str], categorical: list[str]) -> FilterGroup:
        conditions: list[FilterCondition] = []
        columns = [item["name"] for item in metadata["columns_info"]]
        numeric = metadata.get("numeric_columns", [])
        # Explicit numeric conditions, including salary synonyms.
        numeric_aliases = {"earning": "salary", "earnings": "salary", "paid": "salary", "price": "unit_price"}
        for column in numeric:
            terms = [normalize_text(column)] + [alias for alias, mapped in numeric_aliases.items() if resolver.resolve(mapped) == column]
            for term in terms:
                pattern = rf"\b{re.escape(term)}\s+(?:is\s+)?(greater than or equal to|at least|greater than|more than|above|over|less than or equal to|at most|less than|below|under)\s+([\d,.]+)"
                match = re.search(pattern, text)
                if match:
                    operator_map = {
                        "greater than": "greater_than", "more than": "greater_than", "above": "greater_than", "over": "greater_than",
                        "at least": "greater_or_equal", "greater than or equal to": "greater_or_equal",
                        "less than": "less_than", "below": "less_than", "under": "less_than",
                        "at most": "less_or_equal", "less than or equal to": "less_or_equal",
                    }
                    conditions.append(FilterCondition(column=column, operator=operator_map[match.group(1)], value=float(match.group(2).replace(",", ""))))
                    break
        # Date operations deliberately target known date fields only.
        date_column = self._find_date_column(text, resolver, date_columns)
        year_match = re.search(r"\b(?:joined |hired |ordered |created )?(after|before|in)\s+(\d{4})\b", text)
        if date_column and year_match:
            action, year = year_match.groups()
            if action == "after":
                conditions.append(FilterCondition(column=date_column, operator="after", value=f"{year}-12-31"))
            elif action == "before":
                conditions.append(FilterCondition(column=date_column, operator="before", value=f"{year}-01-01"))
            else:
                conditions.append(FilterCondition(column=date_column, operator="between", value=f"{year}-01-01", value_end=f"{year}-12-31"))
        # Nullable checks are restricted to resolved, real columns.
        for column in columns:
            name = normalize_text(column)
            if f"{name} is not null" in text or f"{name} not missing" in text:
                conditions.append(FilterCondition(column=column, operator="is_not_null"))
            elif f"{name} is null" in text or f"{name} missing" in text:
                conditions.append(FilterCondition(column=column, operator="is_null"))
        # A categorical value is accepted only when it matches a profiled value option.
        values: dict[str, list[str]] = {}
        for item in metadata["columns_info"]:
            if item["name"] in categorical:
                values[item["name"]] = [normalize_text(value) for value in item.get("value_options", [])]
        for column, options in values.items():
            matches = [option for option in options if option and re.search(rf"\b{re.escape(option)}\b", text)]
            if matches:
                # Do not treat a value as a filter if it only appears inside the column's label.
                raw_values = []
                for option in matches:
                    original = next(value for value in metadata["columns_info"] if value["name"] == column).get("value_options", [])
                    raw_values.append(next(value for value in original if normalize_text(value) == option))
                if len(raw_values) == 1:
                    conditions.append(FilterCondition(column=column, operator="equals", value=raw_values[0]))
                elif len(raw_values) > 1:
                    # values in a single categorical column joined with "or" are a safe OR expression
                    return FilterGroup(logic="or", conditions=[FilterCondition(column=column, operator="equals", value=value) for value in raw_values])
        logic = "or" if " or " in text and len(conditions) > 1 else "and"
        return FilterGroup(logic=logic, conditions=conditions)

    @staticmethod
    def _extract_limit(text: str) -> int | None:
        match = re.search(r"\b(?:top|bottom|highest|lowest)\s+(\d+)\b", text)
        return int(match.group(1)) if match else None

    @staticmethod
    def _extract_rank(text: str) -> int | None:
        ordinal = re.search(r"\b(first|second|third|fourth|fifth)[ -]?(?:highest|lowest)\b", text)
        if ordinal:
            return ORDINALS[ordinal.group(1)]
        numeric = re.search(r"\b(\d+)(?:st|nd|rd|th)\s+(?:highest|lowest)\b", text)
        return int(numeric.group(1)) if numeric else None

    @staticmethod
    def _extract_min_group_size(text: str) -> int | None:
        match = re.search(r"(?:at least|minimum of)\s+(\d+)\s+(?:employees|records|rows|orders|customers)", text)
        return int(match.group(1)) if match else None

    @staticmethod
    def _date_granularity(text: str) -> str | None:
        return next((period for period in ("year", "month", "quarter", "day") if period in text), None)

    @staticmethod
    def _is_date_trend(text: str, dates: list[str], granularity: str | None) -> bool:
        return bool(dates and (granularity or "trend" in text) and any(word in text for word in ("by", "trend", "hiring", "sales", "revenue", "month", "year", "quarter")))

    @staticmethod
    def _is_simple_count(text: str) -> bool:
        return "how many" in text or text.startswith("count ") or "number of rows" in text or "number of employees" in text

    @staticmethod
    def _has_highest_word(text: str) -> bool:
        return any(word in text for word in ("highest", "largest", "top", "maximum"))

    @staticmethod
    def _has_lowest_word(text: str) -> bool:
        return any(word in text for word in ("lowest", "smallest", "bottom", "minimum"))


class LLMQueryInterpreter(QueryInterpreter):
    """Extension point: an LLM may only return a QueryPlan, never executable code."""

    def interpret(self, question: str, dataframe_metadata: dict[str, Any], previous_plan: QueryPlan | None = None) -> QueryPlan:
        raise UnsupportedQueryError("LLM interpretation is not configured. The rule-based engine is active.")
