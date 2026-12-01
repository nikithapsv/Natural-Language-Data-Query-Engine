from pathlib import Path
from fastapi import APIRouter, File, UploadFile
from app.api.dependencies import excel_service, profiler
from app.core.config import get_settings
from app.storage.session_store import session_store

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload")
async def upload_workbook(file: UploadFile = File(...)):
    settings = get_settings()
    contents = await file.read()
    excel_service.validate(file.filename, contents, settings.max_upload_size_mb * 1024 * 1024)
    sheets = excel_service.sheet_names(contents)
    active_sheet = sheets[0]
    dataframe = excel_service.load_sheet(contents, active_sheet)
    safe_name = Path(file.filename or "dataset.xlsx").name
    profile = profiler.profile(dataframe, safe_name, sheets, active_sheet)
    session = session_store.create(safe_name, contents, sheets, active_sheet, dataframe, profile)
    return {"success": True, "dataset_id": session.id, "profile": profile}

