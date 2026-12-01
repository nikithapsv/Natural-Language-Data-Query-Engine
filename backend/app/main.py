import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.routes_dataset import router as dataset_router
from app.api.routes_eda import router as eda_router
from app.api.routes_query import router as query_router
from app.api.routes_upload import router as upload_router
from app.core.config import get_settings
from app.core.exceptions import QueryEngineError

settings = get_settings()
logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = FastAPI(title=settings.app_name, version="1.0.0", description="Safe rule-based natural language analysis over uploaded Excel workbooks.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origin_list,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(QueryEngineError)
async def query_engine_error_handler(_: Request, error: QueryEngineError):
    return JSONResponse(status_code=400, content={"success": False, "type": "error", "error": str(error), "details": getattr(error, "candidates", [])})


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok", "app": settings.app_name}


app.include_router(upload_router)
app.include_router(dataset_router)
app.include_router(query_router)
app.include_router(eda_router)
