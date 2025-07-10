import os
from typing import List, Dict, Tuple, Optional
from jinja2 import Template
from manager.logger_manager import LoggerManager
from animations.spinner import Spinner
import datetime
from utils.global_store import GlobalStore, LocalStore
from reporting.html_template import HTML_TEMPLATE
from utils.file_utils import write_html_file
from constants.framework_constants.all_configs import LocalConfigKey, GlobalConfigKey, PathEnum


class HTMLReportConstants:
    """Constants used by the HTMLReportGenerator class."""
    
    # File and directory related constants
    class FileSystem:
        FILE_ENCODING = "utf-8"
        TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"
        REPORT_TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
        REPORT_FILE_NAME_TEMPLATE = "{scenario_name}_{timestamp}.html"
    
    # Log parsing related constants
    class LogParsing:
        LOG_PARTS_SEPARATOR = " - "
        MAX_SPLIT = 3
        MIN_PARTS_COUNT = 4
        
        # Log level identifiers
        LEVEL_INFO = "info"
        LEVEL_DEBUG = "debug"
        LEVEL_ERROR = "error"
    
    # Data structure keys
    class DataKeys:
        # Log entry keys
        TIMESTAMP = "timestamp"
        LEVEL = "level"
        MESSAGE = "message"
        
        # Overall stats keys
        TOTAL_CASES = "totalCases"
        TOTAL_PASSED = "totalPassed"
        FAILED_CASES = "failedCases"
        PASS_PERCENTAGE = "passPercentage"
    
    # Template context keys
    class TemplateKeys:
        LOGS = "logs"
        LOG_COUNT = "log_count"
        INFO_COUNT = "info_count"
        DEBUG_COUNT = "debug_count"
        ERROR_COUNT = "error_count"
        REGION = "region"
        SCENARIO_NAME = "scenario_name"
        LOG_FILE = "log_file"
        GENERATION_TIMESTAMP = "generation_timestamp"
        TEST_RESULTS = "test_results"
        OVERALL_STATS = "overall_stats"
    
    # Messages
    class Messages:
        DIRECTORY_NOT_FOUND = "⚠️ Could not locate {library_name} directory dynamically!"
        LOG_FILE_NOT_FOUND = "⚠️ Log file not found: {log_file}"
        SKIPPING_MALFORMED_LOG = "⚠️ Skipping malformed log line: {line}"
        REPORT_GENERATED = "✅ HTML Report generated : {report_file}"


class HTMLReportGenerator:
    """
    Generates HTML reports from test logs and results.
    
    This class handles parsing log files, calculating test statistics,
    and generating HTML reports with styling for easy analysis of test results.
    """

    def __init__(self, region: str, scenario_name: str, log_file: str) -> None:
        """
        Initialize the HTML report generator.
        
        Sets up paths for report generation, creates necessary directories,
        and initializes dependencies for logging and progress indication.
        
        Args:
            region: The region where tests were executed
            scenario_name: Name of the test scenario
            log_file: Path to the log file to be parsed
        
        Raises:
            FileNotFoundError: If the library directory cannot be located
        """
        self.region: str = region
        self.local_store: LocalStore = LocalStore()
        self.scenario_name: str = scenario_name
        self.HTML_TEMPLATE: str = HTML_TEMPLATE  # This is imported from reporting.html_template
        self.global_store: GlobalStore = GlobalStore()
        self.LIBRARY_NAME: str = self.global_store.get_value(GlobalConfigKey.LIBRARY_NAME.value)
        self.chain_api_path: Optional[str] = self._find_chainapi_dir()
        self.channel_name: str = self.local_store.get_value(LocalConfigKey.CURRENT_CHANNEL.value)
        
        if not self.chain_api_path:
            raise FileNotFoundError(
                HTMLReportConstants.Messages.DIRECTORY_NOT_FOUND.format(library_name=self.LIBRARY_NAME)
            )

        # Construct dynamic report path
        self.report_dir: str = os.path.join(
            self.chain_api_path, 
            self.region, 
            PathEnum.OUTPUT_REPORT_DIR.value, 
            self.scenario_name, 
            self.channel_name
        )
        self.merged_dir_path: str = os.path.join(
            self.chain_api_path, 
            self.region, 
            PathEnum.OUTPUT_REPORT_DIR.value, 
            PathEnum.MERGED_REPORTS_DIR.value
        )
        self.global_store.set_value(GlobalConfigKey.MERGED_DIR_PATH.value, self.merged_dir_path)
        
        # Create directories if they don't exist
        os.makedirs(self.report_dir, exist_ok=True)
        os.makedirs(self.merged_dir_path, exist_ok=True)
        
        # Generate timestamp for the report file name
        timestamp: str = datetime.datetime.now().strftime(HTMLReportConstants.FileSystem.TIMESTAMP_FORMAT)
        
        # Add both versions of the report file path for compatibility
        self.report_file: str = os.path.join(
            self.report_dir, 
            HTMLReportConstants.FileSystem.REPORT_FILE_NAME_TEMPLATE.format(
                scenario_name=self.scenario_name, 
                timestamp=timestamp
            )
        )
        self.merged_util_report_path: str = os.path.join(
            self.global_store.get_value(LocalConfigKey.UTIL_REPORT_KEY.value),
            HTMLReportConstants.FileSystem.REPORT_FILE_NAME_TEMPLATE.format(
                scenario_name=self.scenario_name, 
                timestamp=timestamp
            )
        )
        self.report_file_path: str = self.report_file  # Add this for compatibility with the second version
        
        self.log_file: str = log_file
        self.logger: LoggerManager = LoggerManager(self.__class__.__name__)
        self.spinner: Spinner = Spinner()

    def _find_chainapi_dir(self) -> Optional[str]:
        """
        Finds library directory dynamically by walking up the directory tree.
        
        Traverses up the directory structure from the current file location
        until it finds the specified library directory name.
        
        Returns:
            Path to the library directory if found, None otherwise
        """
        current_path = os.path.abspath(__file__)  # Get current script path
        while current_path:
            parent_dir = os.path.dirname(current_path)
            if os.path.basename(parent_dir) == self.LIBRARY_NAME:
                return parent_dir
            if parent_dir == current_path:  # Stop if we reach root
                break
            current_path = parent_dir
        return None  # If not found

    def parse_logs(self) -> Tuple[List[Dict[str, str]], int, int, int]:
        """
        Parses log file and extracts structured data safely.
        
        Processes the log file line by line, extracts timestamp, level, and message
        information, and counts occurrences of each log level.
        
        Returns:
            Tuple containing:
                - List of dictionaries with log entries
                - Count of info log entries
                - Count of debug log entries
                - Count of error log entries
        """
        C = HTMLReportConstants
        logs: List[Dict[str, str]] = []
        info_count: int = 0
        debug_count: int = 0
        error_count: int = 0

        if not os.path.exists(self.log_file):
            self.logger.log_debug(
                C.Messages.LOG_FILE_NOT_FOUND.format(log_file=self.log_file)
            )
            return logs, info_count, debug_count, error_count

        with open(self.log_file, "r", encoding=C.FileSystem.FILE_ENCODING) as file:
            for line in file:
                parts: List[str] = line.strip().split(
                    C.LogParsing.LOG_PARTS_SEPARATOR, 
                    maxsplit=C.LogParsing.MAX_SPLIT
                )

                if len(parts) < C.LogParsing.MIN_PARTS_COUNT:
                    self.logger.log_debug(
                        C.Messages.SKIPPING_MALFORMED_LOG.format(line=line.strip())
                    )
                    continue  # Skip badly formatted lines

                timestamp, logger_name, level, message = parts  # Extract correctly
                log_entry: Dict[str, str] = {
                    C.DataKeys.TIMESTAMP: timestamp, 
                    C.DataKeys.LEVEL: level.lower(), 
                    C.DataKeys.MESSAGE: message
                }
                logs.append(log_entry)

                level_lower = level.lower()
                if level_lower == C.LogParsing.LEVEL_INFO:
                    info_count += 1
                elif level_lower == C.LogParsing.LEVEL_DEBUG:
                    debug_count += 1
                elif level_lower == C.LogParsing.LEVEL_ERROR:
                    error_count += 1

        return logs, info_count, debug_count, error_count

    def calculate_overall_stats(self, test_results: Dict[str, Dict[str, int]]) -> Dict[str, float]:
        """
        Calculate overall statistics from test results.
        
        Aggregates test results from all API/channels and calculates
        summary statistics including pass percentage.
        
        Args:
            test_results: Dictionary mapping API/channel names to their test statistics
            
        Returns:
            Dictionary containing aggregated test statistics
        """
        C = HTMLReportConstants.DataKeys
        overall_stats: Dict[str, float] = {
            C.TOTAL_CASES: 0,
            C.TOTAL_PASSED: 0,
            C.FAILED_CASES: 0,
            C.PASS_PERCENTAGE: 0.0
        }
        
        # Sum up all statistics from each API/channel
        for api_channel, results in test_results.items():
            overall_stats[C.TOTAL_CASES] += results.get(C.TOTAL_CASES, 0)
            overall_stats[C.TOTAL_PASSED] += results.get(C.TOTAL_PASSED, 0)
            overall_stats[C.FAILED_CASES] += results.get(C.FAILED_CASES, 0)
            
        # Calculate overall pass percentage
        if overall_stats[C.TOTAL_CASES] > 0:
            overall_stats[C.PASS_PERCENTAGE] = (
                overall_stats[C.TOTAL_PASSED] / overall_stats[C.TOTAL_CASES]
            ) * 100
        
        return overall_stats

    def generate_html_report(self, test_results: Optional[Dict[str, Dict[str, int]]] = None) -> str:
        """
        Generates a styled HTML report from logs and test results.
        
        Parses logs, calculates statistics, and renders the HTML template
        with all the collected data. Writes the report to the file system.
        
        Args:
            test_results: Optional dictionary of test results by API/channel
            
        Returns:
            Path to the generated HTML report file
        """
        C = HTMLReportConstants
        logs, info_count, debug_count, error_count = self.parse_logs()
        
        # Calculate overall statistics from test results
        overall_stats: Dict[str, float] = self.calculate_overall_stats(test_results) if test_results else {
            C.DataKeys.TOTAL_CASES: 0,
            C.DataKeys.TOTAL_PASSED: 0,
            C.DataKeys.FAILED_CASES: 0,
            C.DataKeys.PASS_PERCENTAGE: 0.0
        }
        
        # Process test results by API and channel
        api_channel_results: Dict[str, Dict[str, int]] = test_results if test_results else {}
        
        # Generate timestamp for the report
        generation_timestamp: str = datetime.datetime.now().strftime(
            C.FileSystem.REPORT_TIMESTAMP_FORMAT
        )
        
        # Render the HTML template with all data
        template: Template = Template(self.HTML_TEMPLATE)
        report_content: str = template.render(
            logs=logs,
            log_count=len(logs),
            info_count=info_count,
            debug_count=debug_count,
            error_count=error_count,
            region=self.region,
            scenario_name=self.scenario_name,
            log_file=self.log_file,
            generation_timestamp=generation_timestamp,
            test_results=api_channel_results,
            overall_stats=overall_stats
        )

        # Write the HTML report to both locations
        write_html_file(self.report_file, report_content)
        write_html_file(self.merged_util_report_path, report_content)
        
        print(C.Messages.REPORT_GENERATED.format(report_file=self.report_file))
        return self.report_file_path