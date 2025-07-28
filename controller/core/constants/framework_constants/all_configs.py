from enum import Enum
from typing import Set, Dict, Any, Optional


class ExecTestMode(Enum):
    APIValidationTest = 1
    ConfirmBookingFlowTest = 2
    CodeBaseTests = 3
    WorkFlowTests = 4
    latam = 5
    India = 6


    @classmethod
    def from_value(cls, value: int):
        for member in cls:
            if member.value == value:
                return member
        raise ValueError(f"Invalid value for ExecTestMode: {value}")

class GlobalConfigKey(Enum):
    """Enum for all keys used in GlobalStore to avoid hardcoded strings"""
    SELECTED_REGION = "selected_region"  # Currently selected region for test execution
    ENV_DATA = "env_data"  # Environment-specific configuration data
    REGION_CONFIG_PATH = "region_config_path"  # Path to the region configuration file
    BASE_URL = "base_url"  # Base URL for API requests
    SELECTED_SCENARIOS = "selected_scenarios"  # List of scenarios selected for execution
    REGION_PATH = "region_path"  # Path to region-specific resources
    PATH_CONFIG = "path_config"  # Configuration for various paths used in the system
    OVERRIDE_ENDPOINT = "override_endpoint"  # Flag to override default endpoints
    GLOBAL_CONFIG = "global_config"  # Global configuration settings
    USE_RANDOM_OFFSET = "use_random_offset"  # Whether to use random offsets in tests
    MERGED_DIR_PATH = "merged_dir_path"  # Path to directory with merged configurations
    HEADER_MAP = "header_map"  # Mapping of headers for different request types
    FINAL_TEST_RESULTS_KEY = "final_test_results"  # Key for storing final test results
    SELECTED_ENV = "selected_env"  # Currently selected environment (prod, test, etc.)
    REGIONS = "regions"  # Available regions for testing
    LIBRARY_NAME = "LIBRARY_NAME"  # Name of the testing library
    EXEC_TEST_MODE = "exec_test_mode"  # Execution test mode (CodeBaseTests, WorkFlowTests)
    # Keys that should be excluded from certain operations
    EXCLUDE_KEYS: Set[str] = {"regions"}
    
    @classmethod
    def should_exclude(cls, key: str) -> bool:
        """Check if a key should be excluded from operations"""
        return key in cls.EXCLUDE_KEYS


class LocalConfigKey(Enum):
    """Enum for all keys used in LocalStore to avoid hardcoded strings"""
    SCENARIO_PATH = "scenario_path"  # Path to the current scenario file
    SCENARIO_NAME = "scenario_name"  # Name of the current test scenario
    CURRENT_CHANNEL = "current_channel"  # Current channel being tested (web, mobile, etc.)
    LOG_PATH = "log_path"  # Path to log files
    MERGED_CONFIG_PATH = "merged_config_path"  # Path to merged configuration files
    SCENARIO_TEST_RESULTS = "scenario_test_results"  # Results for the current scenario
    DOJ = "doj"  # Date of journey
    RESCHEDULED_DOJ = "rescheduled_doj"  # Rescheduled date of journey
    IS_RESCHEDULED = "is_rescheduled"  # Flag indicating if journey was rescheduled
    BOARDING_TIME = "boardingTime"  # Boarding time for journey
    UTIL_REPORT_KEY = "util_reports_dir"  # Directory for utility reports
    CASE_NAME = "case_name"  # Name of the test case
    CUSTOM_INPUT_DATA = "CUSTOM_INPUT_DATA"
    CUSTOM_API_IDX = "CUSTOM_API_IDX"  # Index of the API in custom input iterations
    
class PathEnum(Enum):
    """Enum defining paths used throughout the system"""
    CONFIG = "config"  # Base configuration directory
    SCENARIOS = "{TEST_DIR}"  # Directory containing test scenarios
    MERGED_CONFIG = "merged_config"  # Directory for merged configurations
    DEPENDENCY = "dependency.json"  # Dependency configuration file
    PATH_CONFIG = "path_config.json"  # Path configuration file
    GLOBAL_CONFIG = "global_config.json"  # Global configuration file
    EXECUTION_SEQUENCE = "execution_sequence.json"  # Test execution sequence file
    REQUESTS = "requests"  # Directory containing request templates
    SCHEMA = "schema"  # Directory containing schema definitions
    CHANNEL_HEADERS_DIR = "channel_headers"  # Directory for channel-specific headers
    CODEBASE_MAP_FILE = "codebase_api_map.json"  # Mapping file for codebase to API
    ENV_FILE_NAME = "env.json"  # Environment configuration file
    REPORTING_DIR = "reporting"  # Base reporting directory
    REPORTING_SUB_DIR = "util_reports"  # Subdirectory for utility reports
    MERGED_REPORTS_DIR = "merged_reports"  # Directory for merged reports
    MERGED_REPORT_FILE_NAME = "merged_final_report.html"  # Final merged report filename
    OUTPUT_REPORT_DIR = "reports"  # Directory for output reports


class ExecutionStatus(Enum):
    """Enum defining execution status codes and messages"""
    START = "🚀 Starting Scenario"
    EMPTY_SEQUENCE = "⚠️ Execution sequence is empty. Skipping execution."
    API_EXECUTING = "⏳ Executing API"
    API_SUCCESS = "✅ succeeded"
    API_FAILED = "❌ failed"
    COMPLETED = "🏁 Completed Scenario"
    ERROR = "🚨 Unexpected error during execution"
    
    @property
    def is_success(self) -> bool:
        """Returns True if the status indicates success"""
        return self in {self.START, self.API_SUCCESS, self.COMPLETED}
    
    @property
    def is_error(self) -> bool:
        """Returns True if the status indicates an error"""
        return self in {self.EMPTY_SEQUENCE, self.API_FAILED, self.ERROR}


class EnvironmentKeys(Enum):
    """Enum defining keys related to execution environments"""
    KEY = "environments"  # Top-level key for environments in config
    PROD = "prod"  # Production environment
    RELEASE = "release"  # Release environment
    TEST = "test"  # Test environment
    CONDITIONAL_ENV_SWITCH = "conditional_env_switch"  # Key for conditional environment switching
    EXECUTION_MODE = "{execution_mode}"  # Placeholder for execution mode 

class ConditionalEnvSwitchKeys(Enum):
    """Enum defining keys for conditional environment switching"""
    CORE_RELEASE_SANITY = "core_release_sanity"  # Core release sanity test
    CORE_IP_SANITY = "core_ip_sanity"  # Core IP sanity test
    PIVOT_RELEASE_SANITY = "pivot_release_sanity"  # Pivot release sanity test
    CODE_BASE = "code_base"  # Codebase identifier
    BASE_URL = "base_url"  # Base URL for the environment
    CODEBASE_MAP_KEY = "codebases"  # Key for codebase mappings


class DateConfigKeys(Enum):
    """Enum defining keys related to date configuration"""
    KEY = "date"  # Top-level key for date configuration
    FORMAT = "format"  # Date format string
    DEFAULT = "default"  # Default date value
    CUSTOM = "custom"  # Custom date value


class RescheduleDateKeys(Enum):
    """Enum defining keys related to reschedule date configuration"""
    KEY = "reschedule_date"  # Top-level key for reschedule date
    FORMAT = "format"  # Date format string
    DEFAULT = "default"  # Default reschedule date
    CUSTOM = "custom"  # Custom reschedule date


class ChannelKeys(Enum):
    """Enum defining keys for different channels"""
    KEY = "channels"  # Top-level key for channels in config
    MWEB = "mweb"  # Mobile web channel
    WEB = "web"  # Desktop web channel
    ANDROID = "android"  # Android app channel
    IOS = "ios"  # iOS app channel
    
    @classmethod
    def get_mobile_channels(cls) -> list:
        """Returns a list of mobile channels"""
        return [cls.MWEB.value, cls.ANDROID.value, cls.IOS.value]


class FeatureConfigKeys(Enum):
    """Enum defining keys for feature configuration"""
    ENABLE_SCHEMA = "enable_schema"  # Whether schema validation is enabled
    LEGACY_TEST_ENABLED = "legacy_test_enabled"  # Whether legacy tests are enabled
    ACTIVE_LANGUAGE = "active_language"  # Currently active language for testing
    SORT_FUNCTION_KEY = "function"  # Key for sort function configuration
    APIS_TRIGGERING_RESCHEDULE = ["v2iscancellable","checkcancel"] # add the api which starts the reschedule


class FileExtension(Enum):
    """
    Enum for supported file extensions used in API request files.
    Each enum value represents a file extension that can be processed by the system.
    """
    CURL = "curl"
    DB_JSON = "db.json"
    # Add other file types as needed


class UrlConfig(Enum):
    OMEGA_ROUTES = "http://omega-india-public-search-b2c.redbus.in:8001/IASPublic/getAvRoutesForBPDP/"
    OMEGA_SL = "    http://omegapp.redbus.in:8001/IASPublic/getRouteDetailsObject/"
    ADX_URL = "http://adx.redbus.com/www/delivery/ajsonmp.php?zoneid=1&s-d="
    NEON_ORDERS = "v4/orders/e23aacb43a05e0069ad0cec801010100?showThirdPartyDetails=true&isUnhashed=true"
    NEON_TIN = "v4/ticket?a=12&tin=TU8D97037188&ou=1"

class EndPoints(Enum):
    NEON_PP = "http://neon-dom-oms-stage-1.redbus.in:8000/"
    NEON_PROD = "http://neon.omsproxy.redbus.in/"
