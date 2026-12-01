# Architecture

The system holds a workbook only in an in-memory `DatasetSession`: original bytes, available sheets, active DataFrame, profile metadata, and previous plan. No endpoint exposes an uploaded filesystem path.

`RuleBasedInterpreter` turns English into a Pydantic `QueryPlan`. `QueryPlanValidator` validates every referenced column and operation. `PandasExecutor` dispatches to fixed Pandas operations. The formatter produces JSON-safe records and explanations, while `ChartService` returns Plotly JSON.

The `QueryInterpreter` abstraction keeps LLM integration optional. Any later LLM interpreter must return only a typed plan; it cannot bypass validation or execution controls.

