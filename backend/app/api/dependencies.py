from app.services.chart_service import ChartService
from app.services.dataset_profiler import DatasetProfiler
from app.services.eda_service import EDAService
from app.services.excel_service import ExcelService
from app.services.pandas_executor import PandasExecutor
from app.services.query_interpreter import RuleBasedInterpreter
from app.services.query_planner import QueryPlanValidator
from app.services.result_formatter import ResultFormatter

excel_service = ExcelService()
profiler = DatasetProfiler()
interpreter = RuleBasedInterpreter()
validator = QueryPlanValidator()
executor = PandasExecutor()
formatter = ResultFormatter()
chart_service = ChartService()
eda_service = EDAService()

