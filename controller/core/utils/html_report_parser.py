import glob
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Union
import re
from bs4 import BeautifulSoup
from jinja2 import Template

from utils.file_utils import read_file, write_html_file
from reporting.merged_html_template import HTML_MERGE_TEMPLATE
from utils.global_store import GlobalStore
from constants.framework_constants.html_report_keys import MetadataKeys, LogKeys, OverallStatsKeys
from constants.framework_constants.all_configs import PathEnum, LocalConfigKey


class HTMLReportParserConstants:
    """Constants used by the HTMLReportParser class."""
    
    # HTML Element Selectors
    class Selectors:
        METADATA_SCENARIO = '.metadata-item:nth-child(2) strong'
        METADATA_REGION = '.metadata-item:nth-child(1) strong'
        METADATA_LOG_FILE = '.metadata-item:nth-child(3) strong'
        TOTAL_CASES = '.total-cases .stat-value'
        PASSED_CASES = '.passed-cases .stat-value'
        FAILED_CASES = '.failed-cases .stat-value'
        TOTAL_LOGS = '.total-logs .stat-value'
        INFO_LOGS = '.info-logs .stat-value'
        DEBUG_LOGS = '.debug-logs .stat-value'
        ERROR_LOGS = '.error-logs .stat-value'
        ACCORDION_ITEMS = '.accordion-item'
        ACCORDION_HEADER = '.accordion-header'
        ACCORDION_TITLE = '.accordion-title'
        API_STAT_CARD = '.api-stat-card'
        API_STAT_VALUE = '.api-stat-value'
        LOG_ROWS = '#all-logs tbody tr'
    
    # Data Keys
    class DataKeys:
        METADATA = 'metadata'
        OVERALL_STATS = 'overall_stats'
        LOG_STATS = 'log_stats'
        TEST_RESULTS = 'test_results'
        LOGS = 'logs'
        TIMESTAMP = 'timestamp'
        LEVEL = 'level'
        MESSAGE = 'message'
        SOURCE = 'source'
    
    # Merged Report Keys
    class MergedReportKeys:
        SCENARIO_NAMES = 'scenario_names'
        REGIONS = 'regions'
        LOG_FILES = 'log_files'
        OVERALL_STATS = 'overall_stats'
        LOG_STATS = 'log_stats'
        TEST_RESULTS = 'test_results'
        LOGS = 'logs'
        LOGS_BY_SOURCE = 'logs_by_source'
        TOTAL_CASES = 'totalCases'
        TOTAL_PASSED = 'totalPassed'
        FAILED_CASES = 'failedCases'
        PASS_PERCENTAGE = 'passPercentage'
        ALL = 'all'
        INFO = 'info'
        DEBUG = 'debug'
        ERROR = 'error'
        TOTAL = 'total'
    
    # Template Context Keys
    class TemplateKeys:
        GENERATION_TIMESTAMP = 'generation_timestamp'
        SCENARIO_NAMES = 'scenario_names'
        REGIONS = 'regions'
        LOG_FILES = 'log_files'
        OVERALL_STATS = 'overall_stats'
        TEST_RESULTS = 'test_results'
        LOG_COUNT = 'log_count'
        INFO_COUNT = 'info_count'
        DEBUG_COUNT = 'debug_count'
        ERROR_COUNT = 'error_count'
        LOGS = 'logs'
        LOGS_BY_SOURCE = 'logs_by_source'
        REPORT_COUNT = 'report_count'
    
    # Formats
    class Formats:
        TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S'
        NUMERIC_PATTERN = r'(\d+(?:\.\d+)?)'


class EnumConstants:
    """Constants imported from defined enums in the project."""
    # Path Enum
    REPORTING_DIR = PathEnum.REPORTING_DIR.value
    REPORTING_SUB_DIR = PathEnum.REPORTING_SUB_DIR.value
    MERGED_REPORTS_DIR = PathEnum.MERGED_REPORTS_DIR.value
    MERGED_REPORT_FILE_NAME = PathEnum.MERGED_REPORT_FILE_NAME.value

    # Local Config Keys
    UTIL_REPORT_KEY = LocalConfigKey.UTIL_REPORT_KEY.value

    # Metadata Keys
    SCENARIO_NAME = MetadataKeys.SCENARIO_NAME.value
    REGION = MetadataKeys.REGION.value
    LOG_FILE = MetadataKeys.LOG_FILE.value

    # Overall Stats Keys
    TOTAL_CASES = OverallStatsKeys.TOTAL_CASES.value
    PASSED_CASES = OverallStatsKeys.PASSED_CASES.value
    FAILED_CASES = OverallStatsKeys.FAILED_CASES.value
    PASS_PERCENTAGE = OverallStatsKeys.PASS_PERCENTAGE.value

    # Log Keys
    TOTAL = LogKeys.TOTAL.value
    INFO = LogKeys.INFO.value
    DEBUG = LogKeys.DEBUG.value
    ERROR = LogKeys.ERROR.value


class HTMLReportParser:
    """
    Parser for HTML test reports that extracts metrics, merges multiple reports,
    and generates a consolidated report with combined statistics.
    
    This class handles reading HTML test reports, extracting key metrics and 
    statistical data, and combining multiple reports into a single comprehensive
    view for analysis.
    """

    def __init__(self):
        """
        Initialize the parser with required file paths and create necessary directories.
        
        Sets up the directory structure for processing and storing reports.
        Creates output directories if they don't exist.
        Initializes the merged report template file.
        """
        # Set up directory structure
        self.current_file_path = Path(__file__).resolve()  # Get absolute path
        self.global_store = GlobalStore()
        self.project_root_dir = self.current_file_path.parent.parent
        self.reports_dir = self.project_root_dir / EnumConstants.REPORTING_DIR / EnumConstants.REPORTING_SUB_DIR
        self.global_store.set_value(EnumConstants.UTIL_REPORT_KEY, self.reports_dir)
        self.merged_reports_dir = self.reports_dir / EnumConstants.MERGED_REPORTS_DIR
        
        # Create directories if they don't exist
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.merged_reports_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize the merged report template
        self.merged_report_path = self.merged_reports_dir / EnumConstants.MERGED_REPORT_FILE_NAME
        write_html_file(self.merged_report_path, HTML_MERGE_TEMPLATE)

    def extract_numeric_value(self, element) -> Union[int, float]:
        """
        Extract a numeric value from an HTML element containing stats.
        
        Uses regex to find numeric values within the element's text content,
        handling both integer and floating-point numbers.
        
        Args:
            element: BeautifulSoup element containing a numeric value
            
        Returns:
            The extracted integer or float value, or 0 if no value is found
        """
        if element:
            text = element.text.strip()
            match = re.search(HTMLReportParserConstants.Formats.NUMERIC_PATTERN, text)
            if match:
                value = float(match.group(1))
                # Return as integer if it's a whole number, otherwise as float
                return int(value) if value.is_integer() else value
        return 0

    def extract_metadata(self, soup: BeautifulSoup) -> Dict[str, str]:
        """
        Extract report metadata including scenario name, region, and log file.
        
        Searches for specific HTML elements containing metadata information
        and extracts the values for scenario name, region, and log file path.
        
        Args:
            soup: BeautifulSoup object of the parsed HTML
            
        Returns:
            Dictionary containing metadata values with standardized keys
        """
        C = HTMLReportParserConstants.Selectors
        metadata = {
            EnumConstants.SCENARIO_NAME: "Unknown",
            EnumConstants.REGION: "Unknown",
            EnumConstants.LOG_FILE: "Unknown"
        }
        
        # Extract scenario name
        scenario_element = soup.select_one(C.METADATA_SCENARIO)
        if scenario_element:
            metadata[EnumConstants.SCENARIO_NAME] = scenario_element.next_sibling.strip()
        
        # Extract region
        region_element = soup.select_one(C.METADATA_REGION)
        if region_element:
            metadata[EnumConstants.REGION] = region_element.next_sibling.strip()
        
        # Extract log file
        log_file_element = soup.select_one(C.METADATA_LOG_FILE)
        if log_file_element:
            metadata[EnumConstants.LOG_FILE] = log_file_element.next_sibling.strip()
            
        return metadata

    def extract_overall_stats(self, soup: BeautifulSoup) -> Dict[str, Union[int, float]]:
        """
        Extract overall test statistics from the HTML report.
        
        Finds and extracts key test metrics including total cases, passed cases,
        failed cases, and calculates the pass percentage.
        
        Args:
            soup: BeautifulSoup object of the parsed HTML
            
        Returns:
            Dictionary containing test statistics with standardized keys
        """
        C = HTMLReportParserConstants.Selectors
        # Extract raw counts
        total_cases = self.extract_numeric_value(soup.select_one(C.TOTAL_CASES))
        passed_cases = self.extract_numeric_value(soup.select_one(C.PASSED_CASES))
        failed_cases = self.extract_numeric_value(soup.select_one(C.FAILED_CASES))
        
        # Calculate pass percentage
        pass_percentage = (passed_cases / total_cases * 100) if total_cases > 0 else 0
        
        return {
            EnumConstants.TOTAL_CASES: total_cases,
            EnumConstants.PASSED_CASES: passed_cases,
            EnumConstants.FAILED_CASES: failed_cases,
            EnumConstants.PASS_PERCENTAGE: pass_percentage
        }

    def extract_log_stats(self, soup: BeautifulSoup) -> Dict[str, int]:
        """
        Extract statistics about log entries from the HTML report.
        
        Finds and extracts log counts by type (total, info, debug, error).
        
        Args:
            soup: BeautifulSoup object of the parsed HTML
            
        Returns:
            Dictionary containing log counts by type with standardized keys
        """
        C = HTMLReportParserConstants.Selectors
        return {
            EnumConstants.TOTAL: self.extract_numeric_value(soup.select_one(C.TOTAL_LOGS)),
            EnumConstants.INFO: self.extract_numeric_value(soup.select_one(C.INFO_LOGS)),
            EnumConstants.DEBUG: self.extract_numeric_value(soup.select_one(C.DEBUG_LOGS)),
            EnumConstants.ERROR: self.extract_numeric_value(soup.select_one(C.ERROR_LOGS))
        }

    def extract_test_results(self, soup: BeautifulSoup) -> Dict[str, Dict[str, Union[int, float]]]:
        """
        Extract detailed test results for each API/Channel.
        
        Processes accordion sections in the HTML report to extract statistics
        for individual APIs or channels being tested.
        
        Args:
            soup: BeautifulSoup object of the parsed HTML
            
        Returns:
            Dictionary mapping API/Channel names to their statistics
        """
        C = HTMLReportParserConstants.Selectors
        test_results = {}
        accordion_items = soup.select(C.ACCORDION_ITEMS)
        
        for item in accordion_items:
            header = item.select_one(C.ACCORDION_HEADER)
            if header:
                # Get the API or channel name
                api_channel_name = header.select_one(C.ACCORDION_TITLE).text.strip()
                
                # Collect statistics for this API/channel
                channel_stats = {}
                stat_cards = item.select(C.API_STAT_CARD)
                
                for card in stat_cards:
                    stat_label = card.select_one('h4').text.strip().lower().replace(' ', '_')
                    stat_value = self.extract_numeric_value(card.select_one(C.API_STAT_VALUE))
                    channel_stats[stat_label] = stat_value
                    
                test_results[api_channel_name] = channel_stats
                
        return test_results

    def extract_logs(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """
        Extract individual log entries from the HTML report.
        
        Processes the logs table in the HTML report to extract each log entry
        with its timestamp, level, and message.
        
        Args:
            soup: BeautifulSoup object of the parsed HTML
            
        Returns:
            List of dictionaries representing log entries with standardized keys
        """
        C = HTMLReportParserConstants
        logs = []
        log_rows = soup.select(C.Selectors.LOG_ROWS)
        
        for row in log_rows:
            cells = row.select('td')
            if len(cells) >= 3:
                log_entry = {
                    C.DataKeys.TIMESTAMP: cells[0].text.strip(),
                    C.DataKeys.LEVEL: cells[1].text.strip().lower(),
                    C.DataKeys.MESSAGE: cells[2].text.strip()
                }
                logs.append(log_entry)
                
        return logs

    def parse_html_report(self, file_path: str) -> Dict[str, Union[Dict, List]]:
        """
        Parse a single HTML report file and extract all relevant data.
        
        Reads the HTML file, creates a BeautifulSoup object, and calls
        various extraction methods to collect all report components.
        
        Args:
            file_path: Path to the HTML report file
            
        Returns:
            Dictionary containing all extracted report data with standardized keys
        """
        C = HTMLReportParserConstants.DataKeys
        html_content = read_file(file_path)
        soup = BeautifulSoup(html_content, 'html.parser')

        return {
            C.METADATA: self.extract_metadata(soup),
            C.OVERALL_STATS: self.extract_overall_stats(soup),
            C.LOG_STATS: self.extract_log_stats(soup),
            C.TEST_RESULTS: self.extract_test_results(soup),
            C.LOGS: self.extract_logs(soup)
        }

    def merge_reports(self, report_files: List[str]) -> Dict[str, Union[Dict, List]]:
        """
        Combine data from multiple HTML reports into a consolidated structure.
        
        Processes each report file, accumulates statistics, and organizes
        logs by source for comprehensive reporting and analysis.
        
        Args:
            report_files: List of paths to HTML report files
            
        Returns:
            Dictionary containing merged data from all reports with standardized keys
        """
        C = HTMLReportParserConstants.MergedReportKeys
        
        # Initialize structure for merged data
        merged_data = {
            C.SCENARIO_NAMES: [],
            C.REGIONS: set(),
            C.LOG_FILES: [],
            C.OVERALL_STATS: {
                C.TOTAL_CASES: 0, 
                C.TOTAL_PASSED: 0, 
                C.FAILED_CASES: 0, 
                C.PASS_PERCENTAGE: 0
            },
            C.LOG_STATS: {
                C.TOTAL: 0, 
                C.INFO: 0, 
                C.DEBUG: 0, 
                C.ERROR: 0
            },
            C.TEST_RESULTS: {},
            C.LOGS: [],
            C.LOGS_BY_SOURCE: {}
        }

        # Process each report file
        for file_path in report_files:
            report_data = self.parse_html_report(file_path)
            
            # --- Merge metadata ---
            merged_data[C.SCENARIO_NAMES].append(report_data[HTMLReportParserConstants.DataKeys.METADATA][EnumConstants.SCENARIO_NAME])
            merged_data[C.REGIONS].add(report_data[HTMLReportParserConstants.DataKeys.METADATA][EnumConstants.REGION])
            merged_data[C.LOG_FILES].append(report_data[HTMLReportParserConstants.DataKeys.METADATA][EnumConstants.LOG_FILE])

            # --- Accumulate overall statistics ---
            overall_stats = report_data[HTMLReportParserConstants.DataKeys.OVERALL_STATS]
            merged_data[C.OVERALL_STATS][C.TOTAL_CASES] += overall_stats[EnumConstants.TOTAL_CASES]
            merged_data[C.OVERALL_STATS][C.TOTAL_PASSED] += overall_stats[EnumConstants.PASSED_CASES]
            merged_data[C.OVERALL_STATS][C.FAILED_CASES] += overall_stats[EnumConstants.FAILED_CASES]

            # --- Accumulate log statistics ---
            log_stats = report_data[HTMLReportParserConstants.DataKeys.LOG_STATS]
            merged_data[C.LOG_STATS][C.TOTAL] += log_stats[EnumConstants.TOTAL]
            merged_data[C.LOG_STATS][C.INFO] += log_stats[EnumConstants.INFO]
            merged_data[C.LOG_STATS][C.DEBUG] += log_stats[EnumConstants.DEBUG]
            merged_data[C.LOG_STATS][C.ERROR] += log_stats[EnumConstants.ERROR]

            # --- Merge test results for each API/Channel ---
            for api_channel, stats in report_data[HTMLReportParserConstants.DataKeys.TEST_RESULTS].items():
                if api_channel not in merged_data[C.TEST_RESULTS]:
                    # First encounter of this API/Channel
                    merged_data[C.TEST_RESULTS][api_channel] = stats.copy()
                else:
                    # Add to existing stats for this API/Channel
                    for stat_key, stat_value in stats.items():
                        current_value = merged_data[C.TEST_RESULTS][api_channel].get(stat_key, 0)
                        merged_data[C.TEST_RESULTS][api_channel][stat_key] = current_value + stat_value

            # --- Organize logs by source ---
            source_name = report_data[HTMLReportParserConstants.DataKeys.METADATA][EnumConstants.SCENARIO_NAME]
            
            # Initialize log structure for this source if it doesn't exist
            if source_name not in merged_data[C.LOGS_BY_SOURCE]:
                merged_data[C.LOGS_BY_SOURCE][source_name] = {
                    C.ALL: [], 
                    C.INFO: [], 
                    C.DEBUG: [], 
                    C.ERROR: []
                }
            
            # Add each log entry to both the main log list and source-specific lists
            for log_entry in report_data[HTMLReportParserConstants.DataKeys.LOGS]:
                log_entry[HTMLReportParserConstants.DataKeys.SOURCE] = source_name
                merged_data[C.LOGS].append(log_entry)
                merged_data[C.LOGS_BY_SOURCE][source_name][C.ALL].append(log_entry)
                level = log_entry[HTMLReportParserConstants.DataKeys.LEVEL]
                merged_data[C.LOGS_BY_SOURCE][source_name][level].append(log_entry)

        # Calculate overall pass percentage after merging all data
        total_cases = merged_data[C.OVERALL_STATS][C.TOTAL_CASES]
        if total_cases > 0:
            passed_cases = merged_data[C.OVERALL_STATS][C.TOTAL_PASSED]
            merged_data[C.OVERALL_STATS][C.PASS_PERCENTAGE] = (passed_cases / total_cases * 100)

        return merged_data

    def generate_merged_html(self, merged_data: Dict, template_string: str) -> str:
        """
        Generate HTML for the merged report using the template.
        
        Prepares a context dictionary with all the data needed by the template
        and renders the final HTML content using Jinja2.
        
        Args:
            merged_data: Dictionary containing all merged report data
            template_string: HTML template string (Jinja2 format)
            
        Returns:
            Final HTML content for the merged report
        """
        C = HTMLReportParserConstants.TemplateKeys
        M = HTMLReportParserConstants.MergedReportKeys
        template = Template(template_string)

        # Prepare template context with all required data
        context = {
            C.GENERATION_TIMESTAMP: datetime.now().strftime(HTMLReportParserConstants.Formats.TIMESTAMP_FORMAT),
            C.SCENARIO_NAMES: ', '.join(merged_data[M.SCENARIO_NAMES]),
            C.REGIONS: ', '.join(merged_data[M.REGIONS]),
            C.LOG_FILES: ', '.join(merged_data[M.LOG_FILES]),
            C.OVERALL_STATS: merged_data[M.OVERALL_STATS],
            C.TEST_RESULTS: merged_data[M.TEST_RESULTS],
            C.LOG_COUNT: merged_data[M.LOG_STATS][M.TOTAL],
            C.INFO_COUNT: merged_data[M.LOG_STATS][M.INFO],
            C.DEBUG_COUNT: merged_data[M.LOG_STATS][M.DEBUG],
            C.ERROR_COUNT: merged_data[M.LOG_STATS][M.ERROR],
            C.LOGS: merged_data[M.LOGS],
            C.LOGS_BY_SOURCE: merged_data[M.LOGS_BY_SOURCE],
            C.REPORT_COUNT: len(merged_data[M.SCENARIO_NAMES])
        }

        # Render the template with the context data
        return template.render(**context)
    
    def merge_html_reports(self, output_directory: str,selected_env:str| None)->None:
        """
        Find all HTML reports, merge them, and save the result to the specified directory.
        Also sends an email report to Google Chat.
        
        Locates all HTML reports in the reports directory, processes them to extract
        and merge data, and generates a consolidated report in the output directory.
        
        Args:
            output_directory: Directory path where the merged report will be saved
        """
        try:
            # Get all HTML report files
            html_report_files = glob.glob(os.path.join(self.reports_dir, '*.html'))
            
            if not html_report_files:
                print("No HTML report files found to merge.")
                return
                
            # Merge the data from all reports
            merged_data = self.merge_reports(html_report_files)
            
            # Read the template file
            template_content = read_file(self.merged_report_path)
            
            # Generate the merged HTML
            output_html = self.generate_merged_html(merged_data, template_content)
            
            # Write the merged report to the specified directory
            output_path = os.path.join(output_directory, EnumConstants.MERGED_REPORT_FILE_NAME)
            write_html_file(output_path, output_html)
            print(f"✅ Merged HTML Report generated : {output_path}")
            
            # Send report via email and Google Chat
            try:
                # Import here to avoid circular imports
                from utils.email_utils import EmailReporter
                
                print("Sending test results report...")
                email_reporter = EmailReporter()
                result = email_reporter.send_report(merged_data,selected_env, method="chat")
                
                if result["email"]:
                    print("✅ Email report sent successfully")
                if result["chat"]:
                    print("✅ Google Chat report sent successfully")
                
            except ImportError:
                print("Email utility not found. Make sure utils/email_utils.py exists.")
            except Exception as email_error:
                print(f"Failed to send report: {str(email_error)}")
                
        except Exception as e:
            print(f"Error merging HTML reports: {str(e)}")