from __future__ import annotations

from typing import Any
import json
import pandas as pd
import plotly.express as px
from app.models.query_plan import QueryPlan


class ChartService:
    def build(self, dataframe: pd.DataFrame | None, plan: QueryPlan) -> dict[str, Any] | None:
        if dataframe is None or dataframe.empty or not plan.visualization.recommended:
            return None
        kind = plan.visualization.type
        if not kind:
            return None
        x = plan.visualization.x
        y = plan.visualization.y
        if kind == "histogram":
            x = x if x in dataframe.columns else dataframe.columns[0]
            figure = px.histogram(dataframe, x=x, title=f"Distribution of {x}")
        elif kind == "line":
            x = "period" if "period" in dataframe.columns else x
            y = "value" if "value" in dataframe.columns else y
            figure = px.line(dataframe, x=x, y=y, markers=True, title="Trend over time")
        elif kind in {"bar", "pie"}:
            x = x if x in dataframe.columns else dataframe.columns[0]
            y = y if y in dataframe.columns else ("value" if "value" in dataframe.columns else dataframe.columns[-1])
            figure = px.pie(dataframe, names=x, values=y, title=f"{y} by {x}") if kind == "pie" else px.bar(dataframe, x=x, y=y, title=f"{y} by {x}")
        elif kind == "scatter":
            if not x or not y or x not in dataframe or y not in dataframe:
                return None
            figure = px.scatter(dataframe, x=x, y=y)
        else:
            return None
        figure.update_layout(template="plotly_white", margin=dict(l=30, r=30, t=50, b=30))
        return json.loads(figure.to_json())

