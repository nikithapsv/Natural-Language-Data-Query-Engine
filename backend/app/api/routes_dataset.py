from fastapi import APIRouter
from app.api.dependencies import excel_service, profiler
from app.models.requests import SheetSelectionRequest
from app.storage.session_store import session_store
from app.core.exceptions import QueryEngineError

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


@router.get("/{dataset_id}")
def get_dataset(dataset_id: str):
    return {"success": True, "dataset_id": dataset_id, "profile": session_store.get(dataset_id).profile}


@router.get("/{dataset_id}/profile")
def get_profile(dataset_id: str):
    return {"success": True, "dataset_id": dataset_id, "profile": session_store.get(dataset_id).profile}


@router.post("/{dataset_id}/sheet")
def select_sheet(dataset_id: str, request: SheetSelectionRequest):
    session = session_store.get(dataset_id)
    if request.sheet_name not in session.sheets:
        raise QueryEngineError("That sheet is not available in this workbook.")
    dataframe = excel_service.load_sheet(session.contents, request.sheet_name)
    profile = profiler.profile(dataframe, session.name, session.sheets, request.sheet_name)
    updated = session_store.update_sheet(dataset_id, request.sheet_name, dataframe, profile)
    return {"success": True, "dataset_id": updated.id, "profile": updated.profile}


@router.delete("/{dataset_id}")
def clear_dataset(dataset_id: str):
    session_store.clear(dataset_id)
    return {"success": True}

