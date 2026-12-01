from app.models.query_plan import Operation
from app.core.exceptions import UnsupportedQueryError
from app.services.dataset_profiler import DatasetProfiler
from app.services.pandas_executor import PandasExecutor
from app.services.query_interpreter import RuleBasedInterpreter
from app.services.query_planner import QueryPlanValidator


def run(question, dataframe):
    profile = DatasetProfiler().profile(dataframe, "employees.xlsx", ["Employees"], "Employees")
    plan = RuleBasedInterpreter().interpret(question, profile)
    QueryPlanValidator().validate(plan, profile)
    return plan, PandasExecutor().execute(dataframe, plan)


def test_average_salary(employees_df):
    plan, result = run("What is the average salary?", employees_df)
    assert plan.operation == Operation.AGGREGATION
    assert result.scalar == employees_df.salary.mean()


def test_it_salary_filter(employees_df):
    plan, result = run("Show IT employees with salary above 60000", employees_df)
    assert plan.operation == Operation.SELECTION
    assert len(result.dataframe) == 4
    assert set(result.dataframe.department) == {"IT"}


def test_grouped_average(employees_df):
    plan, result = run("What is the average salary by department?", employees_df)
    assert plan.operation == Operation.GROUPED_AGGREGATION
    assert result.dataframe.set_index("department").loc["IT", "value"] == 72500


def test_top_and_second_highest(employees_df):
    top_plan, top = run("Show the top 3 highest-paid employees", employees_df)
    rank_plan, ranked = run("Who has the second-highest salary?", employees_df)
    assert top_plan.operation == Operation.TOP_N
    assert top.dataframe.salary.tolist() == [90000, 85000, 76000]
    assert rank_plan.operation == Operation.RANK
    assert ranked.dataframe.salary.iloc[0] == 85000


def test_names_and_highest_group(employees_df):
    names_plan, names = run("Show all employee names", employees_df)
    winner_plan, winner = run("Find the department with the highest average salary", employees_df)
    assert names_plan.select == ["first_name"]
    assert names.dataframe.columns.tolist() == ["first_name"]
    assert winner_plan.limit == 1
    assert winner.dataframe.iloc[0].department == "Finance"


def test_currency_text_salary_is_profiled_and_aggregated(employees_df):
    employees_df["salary"] = employees_df["salary"].map(lambda value: f"₹{value:,.2f}")
    plan, result = run("What is the average salary?", employees_df)
    assert plan.aggregation.column == "salary"
    assert result.scalar == 66400.0


def test_unknown_calculation_column_lists_active_sheet_numeric_columns(employees_df):
    try:
        run("What is the average revenue?", employees_df)
    except UnsupportedQueryError as error:
        assert "Available numeric columns" in str(error)
        assert "salary" in str(error)
    else:
        raise AssertionError("Expected an unknown numeric-column error")


def test_aggregation_resolves_a_decorated_salary_header(employees_df):
    employees_df.rename(columns={"salary": "Salary (INR)"}, inplace=True)
    plan, result = run("What is the average salary?", employees_df)
    assert plan.aggregation.column == "Salary (INR)"
    assert result.scalar == 66400.0


def test_multiple_salary_aggregations_are_executed_together(employees_df):
    plan, result = run("Give me the mean, median, minimum and maximum salary", employees_df)
    assert [aggregation.function for aggregation in plan.aggregations] == ["mean", "median", "min", "max"]
    assert result.data == {"mean": 66400.0, "median": 65000.0, "min": 48000, "max": 90000}


def test_date_percentage_missing_and_eda(employees_df):
    date_plan, date = run("Show employees who joined after 2024", employees_df)
    percentage_plan, percentage = run("What percentage of employees work in IT?", employees_df)
    missing_plan, missing = run("Which columns contain missing values?", employees_df)
    assert date_plan.filters.conditions[0].operator == "after"
    assert len(date.dataframe) == 1  # default selection preview has 100 but fixture has 1 after 2024-12-31
    assert percentage_plan.operation == Operation.PERCENTAGE
    assert percentage.data["percentage"] == 40.0
    assert missing_plan.operation == Operation.MISSING_VALUES
    assert missing.dataframe.empty
