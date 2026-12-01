from typing import Any, Literal
from pydantic import BaseModel, Field


class APIError(BaseModel):
    success: bool = False
    type: Literal["error"] = "error"
    error: str
    details: list[str] = Field(default_factory=list)


class QueryResponse(BaseModel):
    success: bool = True
    type: Literal["scalar", "table", "chart", "eda", "error"]
    answer: str
    explanation: str
    data: Any = None
    chart: dict[str, Any] | None = None
    confidence: float | None = None
    debug: dict[str, Any] | None = None

