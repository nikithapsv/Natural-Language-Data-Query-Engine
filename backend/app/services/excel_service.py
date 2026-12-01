from __future__ import annotations

from io import BytesIO
from pathlib import Path
import pandas as pd
from app.core.exceptions import InvalidUploadError


class ExcelService:
    allowed_extensions = {".xlsx", ".xls"}

    def validate(self, filename: str | None, contents: bytes, maximum_bytes: int) -> None:
        suffix = Path(filename or "").suffix.lower()
        if suffix not in self.allowed_extensions:
            raise InvalidUploadError("Only .xlsx and .xls Excel files are supported.")
        if not contents:
            raise InvalidUploadError("The uploaded file is empty.")
        if len(contents) > maximum_bytes:
            raise InvalidUploadError("The uploaded file is larger than the allowed size.")

    def sheet_names(self, contents: bytes) -> list[str]:
        try:
            return pd.ExcelFile(BytesIO(contents)).sheet_names
        except Exception as error:
            raise InvalidUploadError("The uploaded file could not be read. Please upload a valid Excel file.") from error

    def load_sheet(self, contents: bytes, sheet_name: str) -> pd.DataFrame:
        try:
            dataframe = pd.read_excel(BytesIO(contents), sheet_name=sheet_name)
        except Exception as error:
            raise InvalidUploadError("The selected sheet could not be read.") from error
        dataframe.columns = [str(column).strip() for column in dataframe.columns]
        dataframe = dataframe.dropna(axis=1, how="all")
        if dataframe.empty or not len(dataframe.columns):
            raise InvalidUploadError("The selected sheet contains no usable data.")
        return dataframe

