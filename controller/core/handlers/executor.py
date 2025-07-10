import os
import threading
from typing import List, Optional
from manager.execution_manager import ExecutionManager
from manager.logger_manager import LoggerManager
from animations.spinner import Spinner 
from reporting.report_generator import HTMLReportGenerator
from utils.global_store import GlobalStore, LocalStore
from constants.framework_constants.all_configs import LocalConfigKey,GlobalConfigKey,ExecutionStatus

class EnumConstants:
    # Global Config Keys
    SELECTED_REGION = GlobalConfigKey.SELECTED_REGION.value

    # Local Config Keys
    SCENARIO_NAME = LocalConfigKey.SCENARIO_NAME.value
    CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value
    SCENARIO_TEST_RESULTS = LocalConfigKey.SCENARIO_TEST_RESULTS.value

    # Execution Status
    EMPTY_SEQUENCE = ExecutionStatus.EMPTY_SEQUENCE.value
    START = ExecutionStatus.START.value
    API_EXECUTING = ExecutionStatus.API_EXECUTING.value
    API_FAILED = ExecutionStatus.API_FAILED.value
    API_SUCCESS = ExecutionStatus.API_SUCCESS.value
    COMPLETED = ExecutionStatus.COMPLETED.value
    ERROR = ExecutionStatus.ERROR.value

class Executor:
    """Executes API test scenarios in sequence with a circular loader."""
    
    def __init__(self, scenario_path: str) -> None:
        self.scenario_path: str = scenario_path
        self.logger: LoggerManager = LoggerManager(self.__class__.__name__)
        self.global_store: GlobalStore = GlobalStore()
        self.local_store: LocalStore = LocalStore()
        self.report_generator: HTMLReportGenerator = HTMLReportGenerator(
            self.global_store.get_value(EnumConstants.SELECTED_REGION),
            self.local_store.get_value(EnumConstants.SCENARIO_NAME),
            self.logger.LOG_FILE_PATH
        )
        self.execution_manager: ExecutionManager = ExecutionManager()
        self.spinner: Spinner = Spinner()  # Create an instance of the spinner
        self.thread_id: str = threading.current_thread().name

    def generate_report(self) -> None:
        """Generate HTML report after execution."""
        self.report_generator.generate_html_report(self.local_store.get_value(EnumConstants.SCENARIO_TEST_RESULTS))
    
    def run(self) -> None:
        """Executes the test scenario in the defined order."""
        try:
            execution_sequence: Optional[List[str]] = self.execution_manager.load_execution_sequence()
            
            scenario_name: str = os.path.basename(self.scenario_path)
            thread_prefix: str = f"[🧵 {self.thread_id}]"
            
            if not execution_sequence:
                print(f"\n{thread_prefix} {EnumConstants.EMPTY_SEQUENCE} [{scenario_name}]\n", flush=True)
                self.logger.log_info(f"{thread_prefix} {EnumConstants.EMPTY_SEQUENCE} [{scenario_name}]")
                return
            
            print(f"\n{thread_prefix} {EnumConstants.START}: [ {scenario_name} ]\n", flush=True)
            self.logger.log_info(f"{thread_prefix} {EnumConstants.START}: [ {scenario_name} ]")
            
            scenario_status: str = "success"  # Assume success unless any API fails
            total_apis: int = len(execution_sequence)
            current_api: int = 0
            
            for api in execution_sequence:
                current_api += 1
                request_api, method = api.split(":")
                current_channel: str = self.local_store.get_value(EnumConstants.CURRENT_CHANNEL)
                progress: str = f"[{current_api}/{total_apis}]"
                self.local_store.set_value("CURRENT_API",request_api)
                api_display: str = f"{thread_prefix} [{current_channel}] [{scenario_name}] {progress} {EnumConstants.API_EXECUTING}: {request_api} ({method})"
                print(api_display, flush=True)
                self.logger.log_info(api_display)
                
                result = self.execution_manager.execute_request(request_api, method)
                
                if not result or result.get("status") != "success":
                    fail_msg: str = f"{thread_prefix} [{scenario_name}] {EnumConstants.API_FAILED}: {request_api} ({method})"
                    print(fail_msg, flush=True)
                    self.logger.log_error(fail_msg)
                    scenario_status = "failed"
                else:
                    success_msg: str = f"{thread_prefix} [{scenario_name}] {EnumConstants.API_SUCCESS}: {request_api} ({method})"
                    print(success_msg, flush=True)
                    self.logger.log_info(success_msg)
            
            status_emoji: str = "🎉" if scenario_status == "success" else "❗"
            print(f"\n{thread_prefix} {EnumConstants.COMPLETED}: [ {scenario_name} ] → RESULT: {status_emoji} {scenario_status.upper()} {status_emoji}\n", flush=True)
            self.logger.log_info(f"{thread_prefix} {EnumConstants.COMPLETED}: [ {scenario_name} ] → RESULT: {status_emoji} {scenario_status.upper()} {status_emoji}")
        
        except Exception as e:
            err_msg: str = f"{thread_prefix} [{scenario_name}] {EnumConstants.ERROR}: {str(e)}"
            print(err_msg, flush=True)
            self.logger.log_error(err_msg)
        finally:
            self.generate_report()