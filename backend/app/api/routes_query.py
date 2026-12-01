from __future__ import annotations

import logging
from time import perf_counter
from uuid import uuid4
from fastapi import APIRouter
from app.api.dependencies import chart_service, eda_service, executor, formatter, interpreter, validator
from app.core.config import get_settings
from app.models.query_plan import Operation
from app.models.requests import QueryRequest
from app.models.responses import QueryResponse
from app.storage.session_store import session_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["query"])


@router.post("/query", response_model=QueryResponse)
def query_dataset(request: QueryRequest):
    request_id = str(uuid4())
    started = perf_counter()
    session = session_store.get(request.dataset_id)
    plan = interpreter.interpret(request.question, session.profile, session.last_plan)
    if plan.operation == Operation.EDA:
        report = eda_service.analyze(session.dataframe, session.profile)
        return QueryResponse(type="eda", answer="Dataset analysis is ready.", explanation="I calculated overview, missingness, numeric statistics, categorical frequencies, correlations, and IQR outliers.", data=report, confidence=plan.confidence)
    validator.validate(plan, session.profile)
    execution = executor.execute(session.dataframe, plan)
    payload = formatter.format(request.question, plan, execution)
    payload["chart"] = chart_service.build(execution.dataframe, plan)
    elapsed_ms = round((perf_counter() - started) * 1000, 2)
    session_store.remember_query(request.dataset_id, plan, list(execution.dataframe.columns) if execution.dataframe is not None else [])
    logger.info("query_completed request_id=%s dataset_id=%s operation=%s rows=%s type=%s duration_ms=%s", request_id, request.dataset_id, plan.operation.value, len(session.dataframe), payload["type"], elapsed_ms)
    if request.debug and get_settings().debug:
        payload["debug"] = {"request_id": request_id, "detected_intent": plan.detected_intent, "query_plan": plan.model_dump(mode="json"), "execution": "Pandas", "execution_time_ms": elapsed_ms, "rows_processed": len(session.dataframe)}
    payload["confidence"] = plan.confidence
    return QueryResponse(**payload)

