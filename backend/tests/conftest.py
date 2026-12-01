from pathlib import Path
import sys
import pandas as pd
import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


@pytest.fixture
def employees_df():
    return pd.DataFrame({
        "employee_id": range(1, 11),
        "first_name": ["Asha", "Bala", "Charu", "Dev", "Esha", "Farah", "Gopal", "Hari", "Ira", "Jai"],
        "department": ["IT", "IT", "HR", "Finance", "IT", "Sales", "HR", "Finance", "IT", "Sales"],
        "salary": [70000, 62000, 48000, 85000, 90000, 55000, 51000, 76000, 68000, 59000],
        "joining_date": pd.to_datetime(["2022-03-01", "2024-01-10", "2023-04-10", "2024-06-15", "2025-02-01", "2023-10-02", "2024-11-04", "2021-08-01", "2024-07-10", "2022-08-14"]),
    })

