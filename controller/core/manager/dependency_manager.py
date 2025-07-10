import json
import os
from manager.logger_manager import LoggerManager
from typing import Dict, Any, List, Optional, Union, Set,Callable
from utils.global_store import GlobalStore, LocalStore
from registry.orchestratror import Orchestrator
from utils import error_handling
from utils.file_utils import read_json_file
from constants.framework_constants.dependency_manager_enums import(
    ProcessingType,
    StrategyType,
    DateFormat,
    PathNotation,
    ConfigKey,
    DBConfigKeys
)
from processors._operation_factory import OperationHandlerFactory
from constants.framework_constants.all_configs import LocalConfigKey

class EnumConstants:
    # Processing Types
    PROCESSING_TYPE_QUERY_BASED = ProcessingType.QUERY_BASED.value
    PROCESSING_TYPE_DIRECT_VALUES = ProcessingType.DIRECT_VALUES.value
    PROCESSING_TYPE_OBJECT_LIST = ProcessingType.OBJECT_LIST.value

    # Strategy Types
    STRATEGY_TYPE_DEFAULT = StrategyType.DEFAULT.value
    STRATEGY_TYPE_UNIQUE = StrategyType.UNIQUE_VALUES.value

    # Date Formats
    DATE_FORMAT_1 = DateFormat
    

    # Path Notations
    ARRAY_WILDCARD = PathNotation.ARRAY_WILDCARD.value
    QUERY_PARAM = PathNotation.QUERY_PARAM.value
    JSON_PATH_PREFIX = PathNotation.JSON_PATH_PREFIX.value  

    # Config Keys
    STORE = ConfigKey.STORE.value
    REPLACE = ConfigKey.REPLACE.value
    SORT = ConfigKey.SORT.value
    LOCATION = ConfigKey.LOCATION.value
    JSON_PATHS = ConfigKey.JSON_PATHS.value
    CONDITION = ConfigKey.CONDITION.value
    FLAG_PATH = ConfigKey.FLAG_PATH.value
    EXPECTED_VALUES = ConfigKey.EXPECTED_VALUES.value
    UNIQUE_MULTI_SELECT = ConfigKey.UNIQUE_MULTI_SELECT.value

    # Local Config Keys
    SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value
    MERGED_CONFIG_PATH = LocalConfigKey.MERGED_CONFIG_PATH.value
    DOJ = LocalConfigKey.DOJ.value

    # Db config keys
    FETCH_FIRST = DBConfigKeys.FETCH_FIRST.value
    FETCH_ALL = DBConfigKeys.FETCH_ALL.value
    FETCH_RULE = DBConfigKeys.FETCH_RULE.value
    COLUMN_RULE = DBConfigKeys.COLUMN_RULE.value

    
class DependencyManager:
    """
    A comprehensive dependency management class for processing API responses,
    extracting and storing values, and handling complex JSON path resolving.
    
    This class manages dependencies between API requests, extracts values from
    responses based on JSON paths, and stores them for later use in subsequent requests.
    """

    def __init__(self) -> None:
        """
        Initialize the DependencyManager with local and global stores,
        scenario path, dependencies, and orchestrator.
        
        Raises:
            FileNotFoundError: If required dependency files are not found
            json.JSONDecodeError: If dependency files contain invalid JSON
            Exception: For other initialization errors
        """
        self.logger = LoggerManager(self.__class__.__name__)
        
        try:
            self.local_store: LocalStore = LocalStore()
            self.global_store: GlobalStore = GlobalStore()
            self.scenario_path: Optional[str] = self.local_store.get_value(EnumConstants.SCENARIO_PATH)
            self.dependencies: Dict[str, Any] = self.load_dependencies()
            self.orchestrator: Orchestrator = Orchestrator()
            self.operation_factory:OperationHandlerFactory = OperationHandlerFactory()
            
        except FileNotFoundError as e:
            self.logger.log_error(f"Required file not found during initialization: {e}")
            raise
        except json.JSONDecodeError as e:
            self.logger.log_error(f"Invalid JSON in dependency files: {e}")
            raise
        except Exception as e:
            self.logger.log_error(f"Error initializing DependencyManager: {e}")
            raise

    @staticmethod
    def extract_and_store_from_db_result(store_config: List[Dict[str, Dict[str, str]]], db_result: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extracts and stores values from database query results based on the provided configuration.
        
        This method processes a list of database results and extracts specific values according to
        the rules defined in the store_config. Each rule specifies which column to extract and
        whether to retrieve the first value or all values from that column.
        
        Args:
            store_config (List[Dict[str, Dict[str, str]]]): Configuration that defines extraction rules.
                Each rule consists of:
                - A key to use in the result dictionary
                - The database column name to extract from
                - A fetch type indicating whether to get "first" or "all" values
                
                Example:
                [
                    {
                        "AUTH_OTP": {
                            "column": "OTP",
                            "fetch": "first"
                        }
                    },
                    {
                        "AUTH_ID": {
                            "column": "ID",
                            "fetch": "all"
                        }
                    }
                ]
                
            db_result (List[Dict[str, Any]]): Database query result as a list of dictionaries,
                where each dictionary represents a row with column names as keys.
        
        Returns:
            Dict[str, Any]: Dictionary containing extracted values mapped to their respective keys
                from the store configuration.
        
        Raises:
            ValueError: If a specified column is not found in the database results or
                if an invalid fetch type is provided.
            TypeError: If the input parameters are not of the expected types.
            IndexError: If trying to access the first result when the db_result is empty.
        """
        # Return empty dict for empty results
        if not db_result:
            return {}
        
        # Validate input types
        if not isinstance(store_config, list):
            raise TypeError("store_config must be a list of dictionaries")
        
        if not isinstance(db_result, list):
            raise TypeError("db_result must be a list of dictionaries")
        
        # Dictionary to store extracted values
        extracted_values = {}
        
        # Get all column names from the first row for validation
        try:
            available_columns = set(db_result[0].keys())
        except (IndexError, AttributeError):
            raise ValueError("db_result is empty or first row is not a dictionary")
        # Process each entry in store_config
        local_store = LocalStore()
        for store_entry in store_config:
            if not isinstance(store_entry, dict):
                continue  # Skip invalid entries
                
            for store_key, rule in store_entry.items():
                try:
                    # Extract rule components with validation
                    if not isinstance(rule, dict):
                        raise TypeError(f"Rule for key '{store_key}' must be a dictionary")
                    
                    column_name = rule.get(EnumConstants.COLUMN_RULE)
                    if not column_name:
                        raise ValueError(f"Missing 'column' specification for key '{store_key}'")
                    
                    fetch_type = rule.get(EnumConstants.FETCH_RULE, EnumConstants.FETCH_FIRST).lower()
                    
                    # Validate column exists in result set
                    if column_name not in available_columns:
                        raise ValueError(f"Column '{column_name}' not found in DB result. Available columns: {', '.join(available_columns)}")
                    
                    # Extract values based on fetch type
                    if fetch_type ==  EnumConstants.FETCH_FIRST:
                        extracted_values[store_key] = db_result[0].get(column_name)
                        local_store.set_value(f"db_store.{store_key}",extracted_values[store_key])
                    elif fetch_type == EnumConstants.FETCH_ALL:
                        # Use list comprehension with safer get() method
                        extracted_values[store_key] = [row.get(column_name) for row in db_result]
                        local_store.set_value(f"db_store.{store_key}",extracted_values[store_key])
                    else:
                        raise ValueError(f"Invalid fetch type '{fetch_type}' for key '{store_key}'. Supported types: 'first', 'all'")
                        
                except (KeyError, ValueError, TypeError) as e:
                    # Add context to the error message
                    error_msg = f"Error processing rule for key '{store_key}': {str(e)}"
                    raise ValueError(error_msg) from e
        return extracted_values

    def load_dependencies(self) -> Dict[str, Any]:
        """
        Load dependencies from JSON file.
        
        Returns:
            Dict[str, Any]: Dictionary of loaded dependencies or empty dict if file not found
            
        Raises:
            FileNotFoundError: If dependencies file doesn't exist
            json.JSONDecodeError: If dependencies file contains invalid JSON
            Exception: For other unexpected errors during loading
        """
        try:
            dependencies_file = self.local_store.get_value(EnumConstants.MERGED_CONFIG_PATH)
            if not dependencies_file or not os.path.exists(dependencies_file):
                self.logger.log_error("Dependencies file not found or path is invalid.")
                return {}
                
            return read_json_file(dependencies_file)
            
        except FileNotFoundError as e:
            self.logger.log_error(f"Dependencies file not found: {e}")
            return {}
        except json.JSONDecodeError as e:
            self.logger.log_error(f"Invalid JSON in dependencies file: {e}")
            return {}
        except Exception as e:
            self.logger.log_error(f"Unexpected error loading dependencies: {e}")
            return {}


    def extract_values(self, response_data: Dict[str, Any], config_key: str, operation_name:str) -> Dict[str, Any]:
        """
        Extract values from API response based on operations defined in dependency configurations.
        
        Processes an API response by applying various extraction and transformation operations
        defined in the dependencies configuration. Each operation is processed by a registered
        handler that knows how to manipulate the response data according to specific rules.
        
        Args:
            response_data: The API response dictionary to process
            config_key: Identifier for the specific request configuration to use
        
        Returns:
            Dict[str, Any]: The processed response data with extracted or transformed values
            
        Raises:
            KeyError: When a required configuration key is missing
            ValueError: When configuration format is invalid or incompatible
            Exception: For other extraction process errors including unexpected failures
        """
        try:
            if not response_data:
                return response_data

            config_key = config_key.strip()
            self.logger.log_info(f"Processing request configuration: {config_key}")
            
            # Retrieve the configuration for this request
            request_config = self.dependencies.get(config_key, {})
            if not request_config:
                self.logger.log_debug(f"No configuration found for request key: '{config_key}'")
                return response_data
            operation_config = request_config.get(operation_name,{})
            handler = self.operation_factory.get_handler(operation_name=operation_name)
            if handler and operation_config:
                handler.process(response_data, operation_config, config_key)
            else:
                self.logger.log_debug(f"Storing direct configuration key: {operation_name}")
                self.local_store.set_value(f"{operation_name}_{config_key}", operation_config)
        except KeyError as error:
            error_handling.set_status_failed(response_data)
            self.logger.log_debug(f"Missing key in configuration: {error}")
        except ValueError as error:
            error_handling.set_status_failed(response_data)
            self.logger.log_debug(f"Invalid configuration format: {error}")
        except Exception as error:
            error_handling.set_status_failed(response_data)
            self.logger.log_debug(f"Critical failure in extract_values: {error}")
        return response_data
