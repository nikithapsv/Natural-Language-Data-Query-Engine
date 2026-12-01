from __future__ import annotations

from app.core.exceptions import QueryValidationError
from app.models.query_plan import Operation, QueryPlan


class QueryPlanValidator:
    allowed_operations = set(Operation)

    def validate(self, plan: QueryPlan, profile: dict) -> QueryPlan:
        columns = {item["name"] for item in profile["columns_info"]}
        numeric = set(profile.get("numeric_columns", []))
        referenced = set(plan.select + plan.group_by)
        all_aggregations = plan.aggregations or ([plan.aggregation] if plan.aggregation else [])
        for aggregation in all_aggregations:
            if aggregation and aggregation.column:
                referenced.add(aggregation.column)
        if plan.sort and plan.sort.column not in {"value"}:
            referenced.add(plan.sort.column)
        for condition in plan.filters.conditions:
            referenced.add(condition.column)
        if plan.having and plan.having.column != "value":
            referenced.add(plan.having.column)
        unknown = referenced - columns
        if unknown:
            raise QueryValidationError(f"I couldn't find these columns: {', '.join(sorted(unknown))}.")
        if plan.operation not in self.allowed_operations:
            raise QueryValidationError("That operation is not supported.")
        for aggregation in all_aggregations:
            if aggregation and aggregation.function != "count":
                if not aggregation.column or aggregation.column not in numeric:
                    raise QueryValidationError("This calculation requires a numeric column.")
        for condition in plan.filters.conditions:
            if condition.operator in {"greater_than", "less_than", "greater_or_equal", "less_or_equal"} and condition.column not in numeric:
                raise QueryValidationError(f"'{condition.column}' is not a numeric column for this comparison.")
        if plan.limit and plan.limit > 500:
            raise QueryValidationError("Please request 500 or fewer displayed records.")
        return plan
