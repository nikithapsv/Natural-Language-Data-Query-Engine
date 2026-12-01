# Natural Language Data Query Engine

A production-style, LLM-optional web application that lets non-technical users upload an Excel workbook and safely query its active sheet in plain English. Every answer is calculated from the uploaded Pandas DataFrame.

## Features

- Excel-only upload (`.xlsx`, `.xls`), file-size checks, workbook sheet selection, and data profiling.
- Rule-based interpretation for filters, selection, aggregation, grouping, ranking, dates, percentages, missingness, charts, and EDA.
- Typed `QueryPlan`, validation, deterministic Pandas execution, Plotly charts, explanations, confidence, follow-ups, and safe errors.
- React/Vite chat UI with responsive tables, sheet picker, suggestions, and EDA results.

## Architecture

```mermaid
flowchart LR
    UI[React chat UI] --> API[FastAPI]
    API --> XL[Excel service]
    XL --> Profile[Dataset profiler]
    API --> Interpret[Rule-based interpreter]
    Interpret --> Plan[Typed QueryPlan]
    Plan --> Validate[Plan validator]
    Validate --> Execute[Allowed Pandas executor]
    Execute --> Format[Formatter / Plotly / EDA]
    Format --> UI
```

## Quick start

Prerequisites: Python 3.11+ and Node.js 20+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
python data\generate_samples.py
cd backend
uvicorn app.main:app --reload
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`, upload `data/sample/employees.xlsx`, and ask a question. API docs: `http://localhost:8000/docs`.

## API

| Endpoint | Description |
|---|---|
| `POST /api/upload` | Upload a workbook and create a dataset session. |
| `GET /api/dataset/{dataset_id}` | Read active-sheet metadata. |
| `POST /api/dataset/{dataset_id}/sheet` | Select another worksheet. |
| `POST /api/query` | Execute a natural-language query. |
| `POST /api/eda` | Generate the EDA report. |
| `GET /api/health` | Check service status. |

## Tests

```powershell
cd backend
pytest -q
```

## Security

The interpreter emits data-only Pydantic plans. `QueryPlanValidator` checks columns, operations, types, and limits before `PandasExecutor` dispatches to an allow-list. No `eval`, `exec`, dynamic expressions, or executable Python are accepted from a query.

=======
# Natural-Language-Data-Query-Engine
>>>>>>> a9323a007d0ca57942d7831254798b557635569c
