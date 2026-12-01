from fastapi import APIRouter
from app.api.dependencies import eda_service
from app.models.requests import EDARequest
from app.models.responses import QueryResponse
from app.storage.session_store import session_store

router = APIRouter(prefix="/api", tags=["eda"])


@router.post("/eda", response_model=QueryResponse)
def perform_eda(request: EDARequest):
    session = session_store.get(request.dataset_id)
    report = eda_service.analyze(session.dataframe, session.profile)
    return QueryResponse(type="eda", answer="Dataset analysis is ready.", explanation="I calculated overview, missingness, numeric statistics, categorical frequencies, correlations, and IQR outliers.", data=report)

