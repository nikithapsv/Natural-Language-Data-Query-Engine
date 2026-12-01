from io import BytesIO
import pandas as pd
from fastapi.testclient import TestClient
from app.main import app


def workbook_bytes():
    dataframe = pd.DataFrame({"first_name": ["Asha", "Bala", "Charu"], "department": ["IT", "HR", "IT"], "salary": [70000, 50000, 80000]})
    contents = BytesIO()
    with pd.ExcelWriter(contents, engine="openpyxl") as writer:
        dataframe.to_excel(writer, sheet_name="Employees", index=False)
        dataframe[["department"]].to_excel(writer, sheet_name="Teams", index=False)
    return contents.getvalue()


def test_health_upload_sheet_and_query():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    upload = client.post("/api/upload", files={"file": ("employees.xlsx", workbook_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert upload.status_code == 200
    body = upload.json()
    assert body["profile"]["sheets"] == ["Employees", "Teams"]
    query = client.post("/api/query", json={"dataset_id": body["dataset_id"], "question": "What is the average salary?"})
    assert query.status_code == 200
    assert query.json()["data"] == 66666.66666666667
    sheet = client.post(f"/api/dataset/{body['dataset_id']}/sheet", json={"sheet_name": "Teams"})
    assert sheet.status_code == 200


def test_upload_and_query_errors():
    client = TestClient(app)
    invalid = client.post("/api/upload", files={"file": ("not_excel.txt", b"nope", "text/plain")})
    assert invalid.status_code == 400
    missing = client.post("/api/query", json={"dataset_id": "missing", "question": "How many rows are there?"})
    assert missing.status_code == 400

