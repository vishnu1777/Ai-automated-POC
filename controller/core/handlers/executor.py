import os
import threading
from typing import List, Optional
from manager.execution_manager import ExecutionManager
from manager.logger_manager import LoggerManager
from animations.spinner import Spinner 
from reporting.report_generator import HTMLReportGenerator
from utils.global_store import GlobalStore, LocalStore
from constants.framework_constants.all_configs import LocalConfigKey,GlobalConfigKey,ExecutionStatus
from utils.custom_parser import CustomYamlParser
class EnumConstants:
    # Global Config Keys
    SELECTED_REGION = GlobalConfigKey.SELECTED_REGION.value

    # Local Config Keys
    SCENARIO_NAME = LocalConfigKey.SCENARIO_NAME.value
    CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value
    SCENARIO_TEST_RESULTS = LocalConfigKey.SCENARIO_TEST_RESULTS.value
    CUSTOM_API_IDX = LocalConfigKey.CUSTOM_API_IDX.value
    CUSTOM_INPUT_DATA = LocalConfigKey.CUSTOM_INPUT_DATA.value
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
        self.custom_iterations: int = 0

    def generate_report(self) -> None:
        """Generate HTML report after execution."""
        self.report_generator.generate_html_report(self.local_store.get_value(EnumConstants.SCENARIO_TEST_RESULTS))
    
    def run(self) -> None:
        """Executes the test scenario in the defined order."""
        try:
            execution_sequence: Optional[List[str]] = self.execution_manager.load_execution_sequence()
            scenario_name: str = os.path.basename(self.scenario_path)
            thread_prefix: str = f"[🧵 {self.thread_id}]"

            # Process custom inputs if available
            custom_inputs_data = self._load_custom_inputs(scenario_name, thread_prefix)
            
            # Validate execution sequence
            if not self._validate_execution_sequence(execution_sequence, scenario_name, thread_prefix):
                self.logger.log_debug("Missing or empty execution sequence. Skipping execution.")
                print(f"{thread_prefix}- Missing Execution sequence", flush=True)
                return
            
            # Initialize execution variables
            execution_context = self._initialize_execution_context(scenario_name, thread_prefix, execution_sequence)
            
            # Execute APIs based on custom inputs availability
            if custom_inputs_data:
                self._execute_with_custom_inputs(custom_inputs_data, execution_sequence, execution_context)
            else:
                self._execute_standard_flow(execution_sequence, execution_context)
            
            # Log completion status
            self._log_execution_completion(execution_context)
            
        except Exception as e:
            self._handle_execution_error(e, scenario_name, thread_prefix)
        finally:
            self.generate_report()

    def _load_custom_inputs(self, scenario_name: str, thread_prefix: str) -> Optional[dict]:
        """Load and process custom input YAML file if it exists."""
        custom_input_path: str = os.path.join(self.scenario_path, "custom", "input.yaml")
        
        if not os.path.exists(custom_input_path):
            return None
        
        try:
            custom_yaml_parser: CustomYamlParser = CustomYamlParser(custom_input_path)
            custom_inputs,_ = custom_yaml_parser.parse()
            
            if custom_inputs:
                self.custom_iterations: int = custom_yaml_parser.max_test_cases
                self.local_store.set_value(EnumConstants.CUSTOM_INPUT_DATA, custom_inputs)
                
                success_msg = f"{thread_prefix} Custom inputs loaded for scenario: {scenario_name}"
                print(success_msg, flush=True)
                self.logger.log_info(success_msg)
                
                return custom_inputs
            else:
                no_inputs_msg = f"{thread_prefix} No custom inputs found for scenario: {scenario_name}"
                print(no_inputs_msg, flush=True)
                self.logger.log_info(no_inputs_msg)
                
        except Exception as e:
            error_msg = f"{thread_prefix} Error loading custom inputs: {str(e)}"
            print(error_msg, flush=True)
            self.logger.log_error(error_msg)
        
        return None

    def _validate_execution_sequence(self, execution_sequence: Optional[List[str]], 
                                   scenario_name: str, thread_prefix: str) -> bool:
        """Validate if execution sequence exists and is not empty."""
        if not execution_sequence:
            empty_msg = f"\n{thread_prefix} {EnumConstants.EMPTY_SEQUENCE} [{scenario_name}]\n"
            print(empty_msg, flush=True)
            self.logger.log_info(f"{thread_prefix} {EnumConstants.EMPTY_SEQUENCE} [{scenario_name}]")
            return False
        return True

    def _initialize_execution_context(self, scenario_name: str, thread_prefix: str, 
                                    execution_sequence: List[str]) -> dict:
        """Initialize execution context with necessary variables."""
        start_msg = f"\n{thread_prefix} {EnumConstants.START}: [ {scenario_name} ]\n"
        print(start_msg, flush=True)
        self.logger.log_info(f"{thread_prefix} {EnumConstants.START}: [ {scenario_name} ]")
        
        return {
            'scenario_name': scenario_name,
            'thread_prefix': thread_prefix,
            'scenario_status': "failed",  # Assume failed unless any API succeeded
            'total_apis': len(execution_sequence),
            'current_api': 0
        }

    def _execute_with_custom_inputs(self, custom_inputs: dict, execution_sequence: List[str], 
                                  context: dict) -> None:
        """Execute APIs with custom input iterations."""
        for iteration_idx in range(self.custom_iterations):
            context['current_api'] = 0  # Reset for each iteration
            
            for api in execution_sequence:
                context['current_api'] += 1
                self.local_store.set_value(EnumConstants.CUSTOM_API_IDX,iteration_idx)
                # Execute single API call with custom input index
                api_result = self._execute_single_api(api, context)
                # Update scenario status based on result
                if api_result and api_result.get("status") == "success":
                    context['scenario_status'] = "success"

            ## Reset local store for next iteration Only for custom iterations
            Scenario_results = self.local_store.get_value(EnumConstants.SCENARIO_TEST_RESULTS)
            curr_channel:str = self.local_store.get_value(EnumConstants.CURRENT_CHANNEL)
            log_path: str = self.local_store.get_value("log_path")
            self.local_store.reset()
            self.local_store.set_value(EnumConstants.CURRENT_CHANNEL, curr_channel)
            self.local_store.set_value("log_path", log_path)
            self.local_store.set_value(EnumConstants.SCENARIO_TEST_RESULTS, Scenario_results)

    def _execute_standard_flow(self, execution_sequence: List[str], context: dict) -> None:
        """Execute APIs in standard flow without custom inputs."""
        for api in execution_sequence:
            context['current_api'] += 1
            
            # Execute single API call without custom input index
            api_result = self._execute_single_api(api, context)
            # Update scenario status based on result
            if api_result and api_result.get("status") == "success":
                context['scenario_status'] = "success"

    def _execute_single_api(self, api: str, context: dict) -> Optional[dict]:
        """Execute a single API call and handle logging."""
        try:
            # Parse API configuration
            request_api, method = api.split(":")
            current_channel: str = self.local_store.get_value(EnumConstants.CURRENT_CHANNEL)
            
            # Prepare execution context
            progress: str = f"[{context['current_api']}/{context['total_apis']}]"
            self.local_store.set_value("CURRENT_API", request_api)
            
            # Log API execution start
            api_display = (f"{context['thread_prefix']} [{current_channel}] "
                          f"[{context['scenario_name']}] {progress} "
                          f"{EnumConstants.API_EXECUTING}: {request_api} ({method})")
            print(api_display, flush=True)
            self.logger.log_info(api_display)
            
            # Execute the API request
            result = self.execution_manager.execute_request(request_api, method)
            
            # Log execution result
            self._log_api_result(result, request_api, method, context)
            
            return result
            
        except Exception as e:
            error_msg = f"{context['thread_prefix']} Error executing API {api}: {str(e)}"
            print(error_msg, flush=True)
            self.logger.log_error(error_msg)
            return None

    def _log_api_result(self, result: Optional[dict], request_api: str, method: str, 
                       context: dict) -> None:
        """Log the result of API execution."""
        if not result or result.get("status") != "success":
            fail_msg = (f"{context['thread_prefix']} [{context['scenario_name']}] "
                       f"{EnumConstants.API_FAILED}: {request_api} ({method})")
            print(fail_msg, flush=True)
            self.logger.log_error(fail_msg)
            context['scenario_status'] = "failed"
        else:
            success_msg = (f"{context['thread_prefix']} [{context['scenario_name']}] "
                          f"{EnumConstants.API_SUCCESS}: {request_api} ({method})")
            print(success_msg, flush=True)
            self.logger.log_info(success_msg)

    def _log_execution_completion(self, context: dict) -> None:
        """Log the completion status of the execution."""
        status_emoji: str = "🎉" if context['scenario_status'] == "success" else "❗"
        completion_msg = (f"\n{context['thread_prefix']} {EnumConstants.COMPLETED}: "
                         f"[ {context['scenario_name']} ] → RESULT: "
                         f"{status_emoji} {context['scenario_status'].upper()} {status_emoji}\n")
        print(completion_msg, flush=True)
        self.logger.log_info(f"{context['thread_prefix']} {EnumConstants.COMPLETED}: "
                            f"[ {context['scenario_name']} ] → RESULT: "
                            f"{status_emoji} {context['scenario_status'].upper()} {status_emoji}")

    def _handle_execution_error(self, error: Exception, scenario_name: str, thread_prefix: str) -> None:
        """Handle and log execution errors."""
        err_msg = f"{thread_prefix} [{scenario_name}] {EnumConstants.ERROR}: {str(error)}"
        print(err_msg, flush=True)
        self.logger.log_error(err_msg)