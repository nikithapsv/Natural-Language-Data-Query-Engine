from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Any
from uuid import uuid4
import pandas as pd
from app.core.exceptions import DatasetNotFoundError
from app.models.query_plan import QueryPlan


@dataclass
class DatasetSession:
    id: str
    name: str
    contents: bytes
    sheets: list[str]
    active_sheet: str
    dataframe: pd.DataFrame
    profile: dict[str, Any]
    last_plan: QueryPlan | None = None
    last_result_columns: list[str] = field(default_factory=list)


class SessionStore:
    """Thread-safe in-memory dataset context; intentionally stores no files by path."""

    def __init__(self) -> None:
        self._sessions: dict[str, DatasetSession] = {}
        self._lock = RLock()

    def create(self, name: str, contents: bytes, sheets: list[str], active_sheet: str, dataframe: pd.DataFrame, profile: dict[str, Any]) -> DatasetSession:
        session = DatasetSession(str(uuid4()), name, contents, sheets, active_sheet, dataframe, profile)
        with self._lock:
            self._sessions[session.id] = session
        return session

    def get(self, dataset_id: str) -> DatasetSession:
        with self._lock:
            session = self._sessions.get(dataset_id)
        if not session:
            raise DatasetNotFoundError("This dataset session was not found. Please upload the workbook again.")
        return session

    def update_sheet(self, dataset_id: str, sheet_name: str, dataframe: pd.DataFrame, profile: dict[str, Any]) -> DatasetSession:
        session = self.get(dataset_id)
        with self._lock:
            session.active_sheet = sheet_name
            session.dataframe = dataframe
            session.profile = profile
            session.last_plan = None
            session.last_result_columns = []
        return session

    def remember_query(self, dataset_id: str, plan: QueryPlan, columns: list[str]) -> None:
        session = self.get(dataset_id)
        with self._lock:
            session.last_plan = plan
            session.last_result_columns = columns

    def clear(self, dataset_id: str) -> None:
        with self._lock:
            self._sessions.pop(dataset_id, None)


session_store = SessionStore()

