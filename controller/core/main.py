import os
import threading
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from handlers.executor import Executor
import argparse
from utils.global_store import GlobalStore, LocalStore
from utils.file_utils import (cleanup_logs,
cleanup_merge_util_reports,
get_folder_root_path,
read_json_file,
create_and_merge_configs,
cleanup_merged_config)
from manager.env_manager import EnvManager
from manager.config_manager import ConfigLoader
from constants.logs.log_messages_constants import MainLogMessages
from utils.html_report_parser import HTMLReportParser
from constants.framework_constants.all_configs import (
GlobalConfigKey,
LocalConfigKey,
PathEnum,
EnvironmentKeys,
ChannelKeys,
ExecTestMode,
ConditionalEnvSwitchKeys
)


class EnumConstants:
    # Test Execution Modes
    TEST_MODE = ExecTestMode

    # Global Config Keys
    SELECTED_REGION = GlobalConfigKey.SELECTED_REGION.value
    ENV_DATA = GlobalConfigKey.ENV_DATA.value
    REGION_CONFIG_PATH = GlobalConfigKey.REGION_CONFIG_PATH.value
    BASE_URL = GlobalConfigKey.BASE_URL.value
    REGION_PATH = GlobalConfigKey.REGION_PATH.value
    PATH_CONFIG = GlobalConfigKey.PATH_CONFIG.value
    GLOBAL_CONFIG = GlobalConfigKey.GLOBAL_CONFIG.value
    SELECTED_SCENARIOS = GlobalConfigKey.SELECTED_SCENARIOS.value
    USE_RANDOM_OFFSET = GlobalConfigKey.USE_RANDOM_OFFSET.value
    MERGED_DIR_PATH = GlobalConfigKey.MERGED_DIR_PATH.value
    EXEC_TEST_MODE = GlobalConfigKey.EXEC_TEST_MODE.value

    # Local Config Keys
    SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value
    SCENARIO_NAME = LocalConfigKey.SCENARIO_NAME.value
    CASE_NAME = LocalConfigKey.CASE_NAME.value
    CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value
    LOG_PATH = LocalConfigKey.LOG_PATH.value
    MERGED_CONFIG_PATH = LocalConfigKey.MERGED_CONFIG_PATH.value

    # Path Enum
    CONFIG = PathEnum.CONFIG.value
    PATH_CONFIG_FILE = PathEnum.PATH_CONFIG.value
    GLOBAL_CONFIG_FILE = PathEnum.GLOBAL_CONFIG.value
    SCENARIOS = PathEnum.SCENARIOS.value
    MERGED_CONFIG = PathEnum.MERGED_CONFIG.value
    DEPENDENCY = PathEnum.DEPENDENCY.value

    # Environment Keys
    ENVIRONMENTS = EnvironmentKeys.KEY.value
    EXECUTION_MODE= EnvironmentKeys.EXECUTION_MODE.value
    # Conditional Environment Switch Keys
    BASE_URL_KEY = ConditionalEnvSwitchKeys.BASE_URL.value

    # Channel Keys
    CHANNEL_KEY = ChannelKeys.KEY.value


class ScenarioExecutor:
    """
    Manages the execution of test scenarios across multiple channels.
    Handles environment setup, configuration loading, and parallel execution.
    """
    def __init__(self, max_workers: int, execution_mode: str ,exec_test:str) -> None:
        """
        Initialize the ScenarioExecutor with global storage and configuration components.
        Sets up the basic execution environment and cleans previous logs.
        """
        self.global_store: GlobalStore = GlobalStore()
        self.exec_test:str = exec_test.name
        self.global_store.set_value(EnumConstants.EXEC_TEST_MODE,self.exec_test)
        self.config_loader: ConfigLoader = ConfigLoader(self.global_store)
        self.max_workers: int = max_workers
        self.execution_mode: str = execution_mode
        self.root_path: str | None = None
        self.selected_env: str | None = None
        cleanup_logs()  # Remove old log files before starting new execution
        cleanup_merge_util_reports()
        # this will create new util report folder to merge
        self.html_merged_report_parser: HTMLReportParser = HTMLReportParser()

    def setup_environment(self) -> str:
        """
        Sets up the execution environment based on the selected region.
        Loads environment data, prompts for environment selection, and configures base URL.
        
        Returns:
            str: The root path of the execution directory
        """
        root_path = get_folder_root_path()
        try:
            selected_region = self.global_store.get_value(EnumConstants.SELECTED_REGION)
            env_manager = EnvManager(os.path.join(root_path, selected_region))
            env_data = env_manager.load_env()
            self.global_store.set_value(EnumConstants.ENV_DATA, env_data)
            self.global_store.set_value(
                EnumConstants.REGION_CONFIG_PATH,
                os.path.join(root_path, selected_region, EnumConstants.CONFIG)
            )
            selected_env = env_manager.prompt_env()
            self.selected_env = selected_env
            base_url = env_data[EnumConstants.ENVIRONMENTS].get(selected_env, {}).get(EnumConstants.BASE_URL_KEY, "")
            self.global_store.set_value(EnumConstants.BASE_URL, base_url)
            print(MainLogMessages.ENV_SETUP_SUCCESS.value, flush=True)
        except Exception as e:
            print(MainLogMessages.ENV_SETUP_ERROR.value.format(str(e)), flush=True)
            raise
        return root_path

    def setup_region_and_scenarios(self) -> str:
        """
        Prompts user to select region and scenarios, then configures the environment.
        Also loads channel selection and HTTP headers.
        
        Returns:
            str: The root path after environment is fully configured
        """
        root_path = get_folder_root_path()
        try:
            self.config_loader.prompt_region(self.global_store)
            self.config_loader.prompt_scenarios(self.global_store, root_path)
            self.root_path = self.setup_environment()
            self.config_loader.select_channels(self.global_store)
            self.config_loader.load_headers(self.global_store)
            print(MainLogMessages.REGION_SCENARIO_SETUP_SUCCESS.value, flush=True)
        except Exception as e:
            print(MainLogMessages.REGION_SCENARIO_SETUP_ERROR.value.format(str(e)), flush=True)
            raise
        return self.root_path

    def load_api_paths(self) -> None:
        """
        Loads API path configurations and global configuration settings.
        Sets up necessary paths in the global store for scenario execution.
        """
        try:
            selected_region = self.global_store.get_value(EnumConstants.SELECTED_REGION)
            region_path = os.path.join(self.root_path, selected_region)
            path_config_path = os.path.join(region_path, EnumConstants.CONFIG, EnumConstants.PATH_CONFIG_FILE)
            global_config_path = os.path.join(region_path, EnumConstants.CONFIG, EnumConstants.GLOBAL_CONFIG_FILE)
            path_config = read_json_file(path_config_path)
            self.global_store.set_value(EnumConstants.REGION_PATH, region_path)
            self.global_store.set_value(EnumConstants.PATH_CONFIG, path_config)
            self.config_loader.load_global_config(global_config_path, self.global_store)
            print(MainLogMessages.API_PATHS_LOADED.value, flush=True)
        except Exception as e:
            print(MainLogMessages.API_PATHS_ERROR.value.format(str(e)), flush=True)
            raise

    def set_scenario_paths(self) -> list[str]:
        """
        Builds and sets the complete scenario paths based on user selections.
        
        This function:
        1. Retrieves the selected region and scenarios from global store
        2. Constructs full scenario paths using the root path and selected items
        3. Sets the random offset flag based on scenario count
        4. Gets detailed case paths from the constructed scenario paths
        5. Logs the results for debugging
        
        Returns:
            list[str]: List of full paths to each selected scenario directory
            
        Raises:
            ValueError: If selected region or scenarios are missing
            OSError: If there are issues accessing the file system
            Exception: For any other unexpected errors during processing
        """
        try:
            # Retrieve selections from global store
            selected_region = self.global_store.get_value(EnumConstants.SELECTED_REGION)
            selected_scenarios = self.global_store.get_value(EnumConstants.SELECTED_SCENARIOS)
            
            if not selected_region:
                raise ValueError("No region selected")
            
            if not selected_scenarios:
                raise ValueError("No scenarios selected")
            
            # Set random offset flag based on scenario count
            self.global_store.set_value(EnumConstants.USE_RANDOM_OFFSET, len(selected_scenarios) > 1)
            
            # Construct full scenario paths
            full_scenario_paths = [
                os.path.join(self.root_path, selected_region, EnumConstants.SCENARIOS.format(TEST_DIR=self.exec_test), scenario_name) 
                for scenario_name in selected_scenarios
            ]
            
            print(MainLogMessages.SCENARIO_PATHS_SET.value, flush=True)
            
            return full_scenario_paths
        except ValueError as value_error:
            error_message = MainLogMessages.SCENARIO_PATHS_INPUT_ERROR.value.format(str(value_error))
            print(error_message, flush=True)
            raise
        except OSError as os_error:
            error_message = MainLogMessages.SCENARIO_PATHS_FS_ERROR.value.format(str(os_error))
            print(error_message, flush=True)
            raise OSError(error_message) from os_error
        except Exception as general_error:
            error_message = MainLogMessages.SCENARIO_PATHS_ERROR.value.format(str(general_error))
            print(error_message, flush=True)
            raise


    def execute_case(self, case_path: str, scenario_name: str, case_name: str, channel_name: str) -> None:
        """
        Executes a single case for a specific channel inside a scenario.

        Args:
            case_path (str): Path to the case directory
            scenario_name (str): Name of the parent scenario
            case_name (str): Name of the case to execute
            channel_name (str): Channel name
        """
        local_store = LocalStore()
        thread_id = threading.current_thread().name
        thread_prefix = f"[🧵 {thread_id}]"

        local_store.set_value(EnumConstants.SCENARIO_PATH, case_path)
        local_store.set_value(EnumConstants.SCENARIO_NAME, f"{case_name}")
        local_store.set_value(EnumConstants.CASE_NAME, case_name)
        local_store.set_value(EnumConstants.CURRENT_CHANNEL, channel_name)
        local_store.set_value(EnumConstants.LOG_PATH, os.path.join(f"{channel_name}_{scenario_name}_{case_name}_log.log"))

        selected_region = self.global_store.get_value(EnumConstants.SELECTED_REGION)
        merged_config_path = os.path.join(
            self.root_path,
            selected_region,
            EnumConstants.CONFIG,
            f"{EnumConstants.MERGED_CONFIG}_{channel_name}_{scenario_name}_{case_name}.json"
        )
        local_store.set_value(EnumConstants.MERGED_CONFIG_PATH, merged_config_path)

        dependency_path = os.path.join(case_path, EnumConstants.DEPENDENCY)

        try:
            print(f"{thread_prefix} {MainLogMessages.THREAD_PREPARING_CASE.value.format(case_name, scenario_name, channel_name)}", flush=True)

            create_and_merge_configs(
                self.global_store.get_value(EnumConstants.GLOBAL_CONFIG),
                dependency_path,
                merged_config_path
            )
            print(f"{thread_prefix} {MainLogMessages.THREAD_MERGED_CONFIG.value.format(case_name, channel_name)}", flush=True)

            executor = Executor(case_path)
            executor.run()
            print(f"{thread_prefix} {MainLogMessages.CASE_EXECUTION_COMPLETE.value.format(case_name, channel_name)}")

        except Exception as e:
            print(f"{thread_prefix} {MainLogMessages.CASE_EXECUTION_ERROR.value.format(case_name, channel_name, str(e))}", flush=True)

        finally:
            cleanup_merged_config(merged_config_path)
            print(f"{thread_prefix} {MainLogMessages.CASE_CLEANUP.value.format(case_name)}")

    def _get_case_directories(self, scenario_path: str) -> list:
        """
        Retrieves all case directories located within a scenario directory.
        
        Args:
            scenario_path (str): Path to the scenario directory
            
        Returns:
            list: List of full paths to case directories
            
        Raises:
            FileNotFoundError: If the scenario path does not exist
            PermissionError: If there are permission issues accessing the directory
        """
        try:
            if not os.path.exists(scenario_path):
                raise FileNotFoundError(f"Scenario path does not exist: {scenario_path}")
                
            return [
                os.path.join(scenario_path, case)
                for case in os.listdir(scenario_path)
                if os.path.isdir(os.path.join(scenario_path, case))
            ]
        except PermissionError as e:
            raise PermissionError(f"Permission denied when accessing scenario directory: {scenario_path}") from e
        except Exception as e:
            raise RuntimeError(MainLogMessages.CASE_DIRS_ERROR.value.format(scenario_path, str(e))) from e


    def _filter_cases_based_on_mode(self, case_dirs: list, scenario_name: str) -> list:
        """
        Filters the list of case directories based on execution mode.
        
        In test mode, prompts the user to select specific cases to run.
        In production mode, returns all cases unfiltered.
        
        Args:
            case_dirs (list): List of available case directories
            scenario_name (str): Name of the current scenario
            
        Returns:
            list: Filtered list of case directories to execute
            
        Raises:
            ValueError: If execution mode is not recognized
        """
        try:
            execution_mode = EnumConstants.EXECUTION_MODE.format(execution_mode=self.execution_mode)
            
            if not case_dirs:
                print(MainLogMessages.NO_CASE_DIRS_WARNING.value.format(scenario_name))
                return []
                
            if execution_mode == "test":
                return self.config_loader._prompt_user_for_cases(case_dirs, scenario_name)
            elif execution_mode == "prod":
                return case_dirs
            else:
                raise ValueError(f"Unrecognized execution mode: {execution_mode}")
        except Exception as e:
            print(MainLogMessages.FILTER_CASES_ERROR.value.format(scenario_name, str(e)))
            return []


    def execute_scenario_cases(self, scenario_path: str, selected_channels: dict) -> None:
        """
        Spawns threads for each case within a scenario. Each case is executed 
        independently for each selected channel.
        
        Args:
            scenario_path (str): Path to the scenario directory
            selected_channels (dict): Dictionary of channels to execute on, 
                                    where keys are channel names and values are booleans
                                    
        Raises:
            FileNotFoundError: If the scenario path does not exist
            ValueError: If no channels are selected
            RuntimeError: If thread execution fails
        """
        try:
            # Validate inputs
            if not os.path.exists(scenario_path):
                raise FileNotFoundError(f"Scenario path does not exist: {scenario_path}")
                
            if not any(selected_channels.values()):
                raise ValueError("No channels selected for execution")
                
            # Extract scenario name from path
            scenario_name = Path(scenario_path).name
            print(MainLogMessages.EXECUTING_SCENARIO_INFO.value.format(scenario_name))
            
            # Get and filter case directories
            case_dirs = self._get_case_directories(scenario_path)
            if not case_dirs:
                print(MainLogMessages.NO_CASES_SCENARIO_WARNING.value.format(scenario_name))
                return
                
            selected_case_dirs = self._filter_cases_based_on_mode(case_dirs, scenario_name)
            if not selected_case_dirs:
                print(MainLogMessages.NO_CASES_SELECTED_INFO.value.format(scenario_name))
                return
                
            # Calculate thread allocation
            active_channels = sum(1 for is_selected in selected_channels.values() if is_selected)
            total_combinations = len(selected_case_dirs) * active_channels
            case_workers = min(self.max_workers, total_combinations)
            
            print(MainLogMessages.EXECUTING_CASE_COUNT_INFO.value.format(
                len(selected_case_dirs), active_channels, case_workers))
            
            # Execute cases in parallel
            with ThreadPoolExecutor(max_workers=case_workers) as case_executor:
                futures = []

                for case_path in selected_case_dirs:
                    case_name = Path(case_path).name

                    for channel_name, is_selected in selected_channels.items():
                        if is_selected:
                            futures.append(
                                case_executor.submit(self.execute_case, case_path, scenario_name, case_name, channel_name)
                            )

                # Process results as they complete
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        print(f"❌ Error in case execution: {str(e)}", flush=True)

            print(MainLogMessages.ALL_CASES_COMPLETE.value.format(scenario_name))
            
        except FileNotFoundError as e:
            print(MainLogMessages.FILE_NOT_FOUND.value.format(str(e)))
        except ValueError as e:
            print(MainLogMessages.INVALID_INPUT.value.format(str(e)))
        except Exception as e:
            print(MainLogMessages.SCENARIO_EXECUTION_ERROR.value.format(Path(scenario_path).name, str(e)))


    def start_execution(self, scenario_paths: list[str]) -> None:
        """
        Launches execution of all selected scenarios across all selected channels.
        
        In test mode: Scenarios run sequentially, but cases within scenarios run in parallel
        In production mode: Both scenarios and their cases run in parallel
        
        Args:
            scenario_paths (list[str]): List of full paths to selected scenario directories
            
        Raises:
            ValueError: If no scenario paths or channels are provided
            Exception: For any errors during execution
        """
        try:
            # Validate inputs
            if not scenario_paths:
                raise ValueError("No scenario paths provided for execution")
                
            # Get environment data and channel selections
            env_data = self.global_store.get_value(EnumConstants.ENV_DATA)
            selected_channels = env_data.get(EnumConstants.CHANNEL_KEY, [])
            
            if not selected_channels:
                raise ValueError("No channels selected for execution")
            
            # Calculate optimal number of scenario threads based on available paths
            scenario_workers = min(self.max_workers, len(scenario_paths))
            
            # Display execution summary
            print(MainLogMessages.EXECUTION_SUMMARY.value.format(
                len(scenario_paths), len(selected_channels)))
            print(MainLogMessages.SCENARIO_PATHS_SUMMARY.value.format(
                ', '.join(os.path.basename(path) for path in scenario_paths)))
            print(MainLogMessages.CHANNELS_SUMMARY.value.format(
                ', '.join(selected_channels)))
            
            execution_mode = EnumConstants.EXECUTION_MODE.format(execution_mode=self.execution_mode)
            
            # Handle test mode (sequential scenarios, parallel cases)
            if execution_mode == "test":
                print(MainLogMessages.TEST_MODE_INFO.value)
                start_time = time.time()
                
                for index, scenario_path in enumerate(scenario_paths, 1):
                    scenario_name = os.path.basename(scenario_path)
                    print(MainLogMessages.SCENARIO_PROGRESS.value.format(
                        index, len(scenario_paths), scenario_name))
                    
                    try:
                        self.execute_scenario_cases(scenario_path, selected_channels)
                        print(MainLogMessages.SCENARIO_COMPLETE.value.format(scenario_name))
                    except Exception as scenario_error:
                        print(MainLogMessages.SCENARIO_ERROR.value.format(
                            scenario_name, str(scenario_error)), flush=True)
                        # Continue with next scenario despite errors
                
                execution_time = time.time() - start_time
                print(MainLogMessages.ALL_SCENARIOS_COMPLETE.value.format(execution_time))
                
            # Handle production mode (fully parallel)
            else:
                print(MainLogMessages.PROD_MODE_INFO.value.format(scenario_workers))
                start_time = time.time()
                
                with ThreadPoolExecutor(max_workers=scenario_workers) as executor:
                    # Submit all scenarios for execution
                    futures = {
                        executor.submit(self.execute_scenario_cases, scenario_path, selected_channels): 
                        os.path.basename(scenario_path) for scenario_path in scenario_paths
                    }
                    
                    # Process results as they complete
                    completed = 0
                    for future in as_completed(futures):
                        completed += 1
                        scenario_name = futures[future]
                        
                        try:
                            future.result()
                            print(MainLogMessages.SCENARIO_PROGRESS_COMPLETE.value.format(
                                completed, len(scenario_paths), scenario_name))
                        except Exception as scenario_error:
                            print(MainLogMessages.SCENARIO_ERROR.value.format(
                                scenario_name, str(scenario_error)), flush=True)
                
                execution_time = time.time() - start_time
                print(MainLogMessages.ALL_SCENARIOS_COMPLETE.value.format(execution_time))
                
        except ValueError as value_error:
            print(MainLogMessages.CONFIG_VALUE_ERROR.value.format(str(value_error)), flush=True)
            raise
        except Exception as general_error:
            print(MainLogMessages.EXECUTION_MANAGER_ERROR.value.format(str(general_error)), flush=True)
            raise


    def run(self) -> None:
        """
        Main execution method that orchestrates the entire scenario execution process.
        Follows these steps:
        1. Set up regions and scenarios through user prompts
        2. Load API paths and configurations
        3. Determine scenario paths
        4. Execute all scenarios in parallel
        """
        try:
            self.root_path = self.setup_region_and_scenarios()
            self.load_api_paths()
            scenario_paths = self.set_scenario_paths()
            self.start_execution(scenario_paths)
        except Exception as e:
            print(MainLogMessages.EXECUTION_ERROR.value.format(str(e)), flush=True)
        finally:
            merged_dir_path = self.global_store.get_value(EnumConstants.MERGED_DIR_PATH)
            self.html_merged_report_parser.merge_html_reports(merged_dir_path,self.selected_env)


if __name__ == "__main__":
    PARSER=argparse.ArgumentParser(description="Run scenarios with configurable max_workers.")
    PARSER.add_argument("--max_workers", type=int, default=8, help="Number of workers for parallel execution.")
    PARSER.add_argument("--mode",type=str,choices=["test", "prod"],default="test",help="Select execution mode: 'test' for testing mode (limited run), 'prod' for full production run.")
    PARSER.add_argument("--exec_test",type=int,choices=[mode.value for mode in EnumConstants.TEST_MODE],default=EnumConstants.TEST_MODE.WorkFlowTests.value,help="Select execution mode: 1 for CodeBaseTests, 2 for WorkFlowTests.")
    args = PARSER.parse_args()
    executor = ScenarioExecutor(max_workers=args.max_workers,execution_mode=args.mode, exec_test=EnumConstants.TEST_MODE.from_value(args.exec_test))
    executor.run()