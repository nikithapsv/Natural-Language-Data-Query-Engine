"""Generate deterministic demo workbooks used by the app and test suite."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent / "sample"
RNG = np.random.default_rng(20260927)
FIRST_NAMES = ["Aarav", "Ananya", "Vihaan", "Diya", "Arjun", "Kavya", "Rahul", "Priya", "Rohan", "Meera"]
LAST_NAMES = ["Sharma", "Patel", "Reddy", "Singh", "Kumar", "Nair", "Das", "Iyer"]
DEPARTMENTS = ["IT", "HR", "Finance", "Sales", "Operations", "Marketing"]
LOCATIONS = ["Bengaluru", "Hyderabad", "Mumbai", "Pune", "Chennai"]
JOB_TITLES = ["Analyst", "Engineer", "Manager", "Specialist", "Director"]


def employees() -> pd.DataFrame:
    count = 1000
    departments = RNG.choice(DEPARTMENTS, count, p=[.28, .12, .16, .18, .14, .12])
    salary_base = {"IT": 78000, "HR": 52000, "Finance": 70000, "Sales": 64000, "Operations": 58000, "Marketing": 61000}
    salaries = np.array([salary_base[department] for department in departments]) + RNG.normal(0, 12000, count)
    frame = pd.DataFrame({
        "employee_id": np.arange(10001, 10001 + count),
        "first_name": RNG.choice(FIRST_NAMES, count),
        "last_name": RNG.choice(LAST_NAMES, count),
        "age": RNG.integers(22, 62, count),
        "gender": RNG.choice(["Female", "Male", "Non-binary"], count, p=[.46, .5, .04]),
        "department": departments,
        "job_title": RNG.choice(JOB_TITLES, count),
        "salary": np.maximum(28000, salaries).round(2),
        "location": RNG.choice(LOCATIONS, count),
        "joining_date": pd.Timestamp("2018-01-01") + pd.to_timedelta(RNG.integers(0, 3000, count), unit="D"),
        "performance_score": np.clip(RNG.normal(3.5, .7, count), 1, 5).round(1),
    })
    for column, fraction in {"salary": .025, "location": .015, "performance_score": .02}.items():
        frame.loc[RNG.choice(frame.index, int(count * fraction), replace=False), column] = np.nan
    return pd.concat([frame, frame.iloc[[4, 23, 101]]], ignore_index=True)


def sales() -> pd.DataFrame:
    count = 1200
    product_catalog = {"Laptop": ("Electronics", 68000), "Phone": ("Electronics", 30000), "Headphones": ("Electronics", 4500), "Office Chair": ("Furniture", 12000), "Notebook": ("Stationery", 250), "Coffee Maker": ("Appliances", 7000)}
    products = RNG.choice(list(product_catalog), count)
    unit_price = np.array([product_catalog[item][1] for item in products]) * RNG.uniform(.88, 1.12, count)
    quantity = RNG.integers(1, 8, count)
    discount = RNG.choice([0, .05, .1, .15], count, p=[.4, .3, .2, .1])
    frame = pd.DataFrame({
        "order_id": np.arange(50001, 50001 + count),
        "order_date": pd.Timestamp("2022-01-01") + pd.to_timedelta(RNG.integers(0, 1350, count), unit="D"),
        "customer": [f"Customer {value:04d}" for value in RNG.integers(1, 350, count)],
        "product": products,
        "category": [product_catalog[item][0] for item in products],
        "region": RNG.choice(["North", "South", "East", "West"], count),
        "quantity": quantity,
        "unit_price": unit_price.round(2),
        "discount": discount,
        "revenue": (quantity * unit_price * (1 - discount)).round(2),
    })
    frame.loc[RNG.choice(frame.index, 18, replace=False), "discount"] = np.nan
    return pd.concat([frame, frame.iloc[[11, 85]]], ignore_index=True)


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    employee_data = employees()
    with pd.ExcelWriter(ROOT / "employees.xlsx", engine="openpyxl") as writer:
        employee_data.to_excel(writer, sheet_name="Employees", index=False)
        employee_data.groupby("department", dropna=False).size().reset_index(name="employee_count").to_excel(writer, sheet_name="Department Summary", index=False)
    sales().to_excel(ROOT / "sales.xlsx", sheet_name="Sales", index=False)
    print(f"Generated workbooks in {ROOT}")


if __name__ == "__main__":
    main()

