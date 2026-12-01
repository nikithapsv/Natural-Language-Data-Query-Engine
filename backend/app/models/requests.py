from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    dataset_id: str = Field(min_length=1)
    question: str = Field(min_length=2, max_length=2000)
    debug: bool = False


class EDARequest(BaseModel):
    dataset_id: str = Field(min_length=1)


class SheetSelectionRequest(BaseModel):
    sheet_name: str = Field(min_length=1)

