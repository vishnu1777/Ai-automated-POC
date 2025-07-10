from enum import Enum

class MetadataKeys(Enum):
    SCENARIO_NAME = "scenario_name"
    REGION = "region"
    LOG_FILE = "log_file"

class OverallStatsKeys(Enum):
    TOTAL_CASES = "totalCases"
    PASSED_CASES = "totalPassed"
    FAILED_CASES = "failedCases"
    PASS_PERCENTAGE = "passPercentage"

class LogKeys(Enum):
    TOTAL = "total"
    INFO = "info"
    DEBUG = "debug"
    ERROR = "error"

class TestResultKeys(Enum):
    API_CHANNEL = "api_channel"
    STATS = "stats"
