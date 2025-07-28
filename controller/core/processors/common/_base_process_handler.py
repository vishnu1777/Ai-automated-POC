from typing import Any, Dict, Optional, Union, List, Callable
from constants.framework_constants.dependency_manager_enums import (
    ProcessingType,
    StrategyType,
    DateFormat,
    PathNotation,
    ConfigKey,
    DBConfigKeys
)
import re
import urllib
from constants.framework_constants.all_configs import LocalConfigKey
from processors.strategy._extraction_strategy import ExtractionStrategy, UniqueValuesStrategy, DefaultStrategy
from utils import error_handling
from utils.global_store import LocalStore, GlobalStore
from manager.logger_manager import LoggerManager
from utils.json_path_parser import JSONPathParser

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
    BOARDING_TIME = LocalConfigKey.BOARDING_TIME.value

    # Db config keys
    FETCH_FIRST = DBConfigKeys.FETCH_FIRST.value
    FETCH_ALL = DBConfigKeys.FETCH_ALL.value
    FETCH_RULE = DBConfigKeys.FETCH_RULE.value
    COLUMN_RULE = DBConfigKeys.COLUMN_RULE.value


class BaseOperationUtil:
    """
    Base class for operation handlers containing common functionality for JSON path resolution,
    extraction configuration processing, and condition evaluation.
    
    This class provides utility methods for working with complex JSON data structures,
    supporting array traversal, condition checking, and path extraction operations.
    It maintains logger, local store and global store instances.
    """

    def __init__(self):
        """
        Initialize base operation handler with utility instances for logging and data storage.
        
        Sets up:
        - Logger manager with class name for contextual logging
        - Local data store for scenario-specific data
        - Global data store for application-wide data
        """
        self.logger = LoggerManager(self.__class__.__name__)
        self.local_store = LocalStore()
        self.global_store = GlobalStore()
        self.logger.log_debug(f"Initialized {self.__class__.__name__}")
        self.jp_parser:JSONPathParser = JSONPathParser()  

    def detect_date_format(self, date_str: str) -> Optional[str]:
        """
        Detects the format of a date string and returns its datetime format string.
        
        Attempts to match the given date string against known patterns defined in the
        DateFormat enum and returns the corresponding format string if a match is found.
        
        Args:
            date_str (str): The date string to analyze and detect format for
            
        Returns:
            Optional[str]: The detected format string if recognized, None otherwise
            
        Raises:
            ValueError: If the date string has an unexpected format
            Exception: For other unexpected errors during format detection
            
        Example:
            >>> detect_date_format("2023-01-15")
            "%Y-%m-%d"
            >>> detect_date_format("invalid_date")
            None
        """
        if not date_str:
            self.logger.log_debug("Empty date string provided to detect_date_format")
            return None
            
        try:
            # Use EnumConstants for date formats
            for date_format in EnumConstants.DATE_FORMAT_1:
                fmt, pattern = date_format.value
                if re.fullmatch(pattern, date_str, re.IGNORECASE):
                    self.logger.log_debug(f"Detected date format '{fmt}' for string: {date_str}")
                    return fmt
            
            self.logger.log_error(f"Could not detect format for date string: {date_str}")
            return None
        
        except ValueError as e:
            self.logger.log_error(f"Invalid date string format: {e}")
            return None
        except Exception as e:
            self.logger.log_error(f"Error detecting date format: {str(e)}")
            return None
    
    def convert_time_format(self, time_str: str) -> str:
        """
        Convert time format from colon format (HH:MM) to dot format (HH.MM).
        
        This method specifically handles boarding time format conversion where
        the time format needs to be changed from "22:05" to "22.05" for API compatibility.
        
        Args:
            time_str (str): The time string in HH:MM format
            
        Returns:
            str: The time string converted to HH.MM format
            
        Raises:
            ValueError: If the time string has an invalid format
            TypeError: If the input is not a string
            Exception: For other unexpected errors during conversion
            
        Example:
            >>> convert_time_format("22:05")
            "22.05"
            >>> convert_time_format("04:30")
            "04.30"
        """
        try:
            if not isinstance(time_str, str):
                raise TypeError(f"Time value must be a string, got {type(time_str)}")
                
            if not time_str:
                raise ValueError("Empty time string provided")
            
            # Check if it's a valid time format (HH:MM)
            import re
            time_pattern = r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$'
            if not re.match(time_pattern, time_str):
                # If it doesn't match HH:MM format, return as-is
                self.logger.log_debug(f"Time string '{time_str}' doesn't match HH:MM format, returning unchanged")
                return time_str
            
            # Convert colon to dot
            converted_time = time_str.replace(':', '.')
            self.logger.log_debug(f"Converted time format from '{time_str}' to '{converted_time}'")
            return converted_time
            
        except (ValueError, TypeError) as e:
            self.logger.log_error(f"Error converting time format '{time_str}': {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in convert_time_format: {str(e)}")
            raise ValueError(f"Failed to convert time format '{time_str}': {str(e)}")
        
    def _process_extraction_config(self,
                             response_data: Dict[str, Any],
                             extraction_config: Dict[str, Any],
                             processor_func: Callable) -> None:
        """
        Process extraction configurations using the specified processor function.
        
        Common helper function that handles the extraction configuration processing logic
        used by both store and replace operations. Extracts values according to the config
        and calls the appropriate processor function to handle the extracted data.
        
        Args:
            response_data (Dict[str, Any]): The API response data to process
            extraction_config (Dict[str, Any]): Configuration mapping keys to extraction specifications
            processor_func (Callable): Function to call with extracted data (either store or update)
            
        Raises:
            KeyError: When a required configuration key is missing
            ValueError: When configuration format is invalid or incompatible
            Exception: For other extraction process errors
            
        Note:
            This method handles special processing for the 'location' key and normalizes
            configurations to a list format for uniform processing.
        """
        if not extraction_config:
            self.logger.log_error("Empty extraction configuration provided")
            return
            
        self.logger.log_debug(f"Processing extraction config with {len(extraction_config)} keys")
        
        for target_key, config in extraction_config.items():
            if target_key == EnumConstants.LOCATION:  # Special handling for location key
                self.logger.log_debug(f"Skipping special key: {target_key}")
                continue  
            try:
                # Normalize configuration to list format for uniform processing
                config_list = config if isinstance(config, list) else [config]
                self.logger.log_debug(f"Processing key '{target_key}' with {len(config_list)} rule(s)")
                
                for extraction_rule in config_list:
                    if not isinstance(extraction_rule, dict):
                        self.logger.log_error(
                            f"Invalid extraction rule format for key: {target_key}, expected dict but got {type(extraction_rule)}")
                        continue

                    # Extract configuration components
                    json_paths = extraction_rule.get(EnumConstants.JSON_PATHS, {})
                    conditions = extraction_rule.get(EnumConstants.CONDITION, [])
                    
                    # Extract additional configuration flags
                    additional_flags = {k: v for k, v in extraction_rule.items() 
                                    if k not in {EnumConstants.JSON_PATHS, EnumConstants.CONDITION}}
                    
                    # Call the appropriate processor function
                    self.logger.log_debug(f"Calling processor function for key: {target_key}")
                    processor_func(response_data, target_key, json_paths, conditions, **additional_flags)
                    
            except KeyError as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Missing required key in config for '{target_key}': {str(error)}")
            except ValueError as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Invalid value in config for '{target_key}': {str(error)}")
            except Exception as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Error processing key '{target_key}': {str(error)}")

    def _process_extraction_config_v2(self,
                             response_data: Dict[str, Any],
                             extraction_config: Dict[str, Any],
                             processor_func: Callable) -> None:
        """
        Process extraction configurations using the specified processor function.
        
        Common helper function that handles the extraction configuration processing logic
        used by both store and replace operations. Extracts values according to the config
        and calls the appropriate processor function to handle the extracted data.
        
        Args:
            response_data (Dict[str, Any]): The API response data to process
            extraction_config (Dict[str, Any]): Configuration mapping keys to extraction specifications
            processor_func (Callable): Function to call with extracted data (either store or update)
            
        Raises:
            KeyError: When a required configuration key is missing
            ValueError: When configuration format is invalid or incompatible
            Exception: For other extraction process errors
            
        Note:
            This method handles special processing for the 'location' key and normalizes
            configurations to a list format for uniform processing.
        """
        if not extraction_config:
            self.logger.log_error("Empty extraction configuration provided")
            return
            
        self.logger.log_debug(f"Processing extraction config with {len(extraction_config)} keys")
        
        for target_key, config in extraction_config.items():
            if target_key == EnumConstants.LOCATION:  # Special handling for location key
                self.logger.log_debug(f"Skipping special key: {target_key}")
                continue  
            try:
                # Normalize configuration to list format for uniform processing
                config_list = config if isinstance(config, list) else [config]
                self.logger.log_debug(f"Processing key '{target_key}' with {len(config_list)} rule(s)")
                
                for extraction_rule in config_list:
                    if not isinstance(extraction_rule, dict):
                        self.logger.log_error(
                            f"Invalid extraction rule format for key: {target_key}, expected dict but got {type(extraction_rule)}")
                        continue

                    # Extract configuration components
                    json_paths = extraction_rule.get(EnumConstants.JSON_PATHS, {})
                    conditions = extraction_rule.get(EnumConstants.CONDITION, [])
                    
                    # Extract additional configuration flags
                    additional_flags = {k: v for k, v in extraction_rule.items() 
                                    if k not in {EnumConstants.JSON_PATHS, EnumConstants.CONDITION}}
                    
                    # Call the appropriate processor function
                    self.logger.log_debug(f"Calling processor function for key: {target_key}")
                    processor_func(response_data, target_key, json_paths, conditions, **additional_flags)
                    
            except KeyError as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Missing required key in config for '{target_key}': {str(error)}")
            except ValueError as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Invalid value in config for '{target_key}': {str(error)}")
            except Exception as error:
                error_handling.set_status_failed(response_data)
                self.logger.log_error(f"Error processing key '{target_key}': {str(error)}")

    def resolve_path_with_arrays(self, 
                                json_response: Dict[str, Any], 
                                path_string: str, 
                                return_list: bool = False) -> Optional[Union[List[Any], Any]]:
        """
        Resolves JSON paths with array indices, handling both list and non-list values.
        
        This method navigates through a JSON structure using a dot-separated path,
        with special handling for array elements using the [*] notation for wildcard
        array traversal. It can return either a single value or list of values based on
        the path resolution and return_list parameter.
        
        Args:
            json_response (Dict[str, Any]): The JSON response to navigate
            path_string (str): Dot-separated path with optional [*] for array handling
            return_list (bool, optional): Whether to always return a list. Defaults to False.
        
        Returns:
            Optional[Union[List[Any], Any]]: 
                - If return_list=True: List of all matching values, empty list if none found
                - If return_list=False: First matching value, or None if none found
            
        Raises:
            KeyError: If a specified key doesn't exist in the JSON structure
            IndexError: If array indices are out of bounds
            TypeError: If an operation is performed on an incorrect type
            Exception: For other unexpected errors during path resolution
            
        Example:
            >>> data = {"users": [{"name": "Alice", "roles": ["admin", "user"]}, {"name": "Bob"}]}
            >>> resolve_path_with_arrays(data, "users[*].name", return_list=True)
            ["Alice", "Bob"]
            >>> resolve_path_with_arrays(data, "users[*].roles[*]", return_list=True)
            ["admin", "user"]
        """
        if not path_string:
            self.logger.log_debug("Empty path string provided")
            return None

        try:
            self.logger.log_debug(f"Resolving path: {path_string}")
            current_value = json_response
            parts = path_string.split('.')

            for i, part in enumerate(parts):
                # Handle array wildcard notation [*]
                if EnumConstants.ARRAY_WILDCARD in part:
                    array_key = part.split(EnumConstants.ARRAY_WILDCARD)[0]
                    self.logger.log_debug(f"Processing array wildcard for key: {array_key}")

                    # Check if the current part of the path exists
                    if not isinstance(current_value, dict) or array_key not in current_value:
                        self.logger.log_debug(f"Key '{array_key}' not found or not a dict")
                        return [] if return_list else None
                    
                    array_value = current_value[array_key]
                    # If not actually an array, return the value directly
                    if not isinstance(array_value, list):
                        self.logger.log_debug(f"Value at '{array_key}' is not a list, returning directly")
                        return array_value
                    
                    # Process remaining path parts for each array element
                    remaining_path = '.'.join(parts[i + 1:])
                    results: List[Any] = []

                    for item_index, item in enumerate(array_value):
                        if not remaining_path:
                            self.logger.log_debug(f"Adding array item at index {item_index} to results")
                            results.append(item)
                        else:
                            if EnumConstants.ARRAY_WILDCARD in remaining_path:
                                # Handle nested arrays recursively
                                self.logger.log_debug(f"Processing nested array for item at index {item_index}")
                                nested_results = self.resolve_path_with_arrays(item, remaining_path, return_list=True)
                                if nested_results is not None:
                                    if isinstance(nested_results, list):
                                        self.logger.log_debug(f"Extending results with {len(nested_results)} nested items")
                                        results.extend(nested_results)
                                    else:
                                        self.logger.log_debug("Adding single nested result")
                                        results.append(nested_results)
                            else:
                                # Handle simple nested path
                                self.logger.log_debug(f"Processing simple nested path for item {item_index}")
                                result = self.resolve_path_with_arrays(item, remaining_path, return_list=False)
                                if result is not None:
                                    results.append(result)

                    self.logger.log_debug(f"Array resolution complete with {len(results)} results")
                    return results if return_list else (results[0] if results else None)

                # Handle standard dictionary keys
                elif isinstance(current_value, dict) and part in current_value:
                    self.logger.log_debug(f"Navigating to dict key: {part}")
                    current_value = current_value[part]
                else:
                    self.logger.log_debug(f"Key '{part}' not found in current object")
                    return None

            self.logger.log_debug("Path resolution complete")
            return current_value
            
        except KeyError as e:
            self.logger.log_error(f"Key not found while resolving path: {str(e)}")
            return None
        except IndexError as e:
            self.logger.log_error(f"Index error while resolving path: {str(e)}")
            return None
        except TypeError as e:
            self.logger.log_error(f"Type error while resolving path: {str(e)}")
            return None
        except Exception as e:
            self.logger.log_error(f"Error resolving path '{path_string}': {str(e)}")
            return None

    def extract_parent_path(self, path: str) -> str:
        """
        Extracts the parent path from the given cleaned JSON path.
        
        Returns all but the last segment of a dot-separated path.
        
        Args:
            path (str): Cleaned JSON path (without "$.")
        
        Returns:
            str: Parent path or empty string if there's no parent
            
        Examples:
            >>> extract_parent_path("data.items.name")
            "data.items"
            >>> extract_parent_path("name")
            ""
            >>> extract_parent_path("very.deeply.nested.path.structure")
            "very.deeply.nested.path"
        """
        if not path:
            return ""
            
        try:
            result = '.'.join(path.split('.')[:-1]) if '.' in path else ""
            self.logger.log_debug(f"Extracted parent path '{result}' from '{path}'")
            return result
        except Exception as e:
            self.logger.log_error(f"Error extracting parent path from '{path}': {str(e)}")
            return ""

    def get_unique_suffix(self, base_path: str, full_path: str) -> str:
        """
        Extracts the unique suffix from full_path by removing the common prefix shared with base_path.
        
        Compares path segments to identify where the paths diverge and returns the unique
        suffix portion of the full path. Useful for determining relative paths.
        
        Args:
            base_path (str): The base JSON path to compare against
            full_path (str): The full JSON path to extract the suffix from
        
        Returns:
            str: The suffix of full_path after the common prefix
            
        Examples:
            >>> get_unique_suffix("data.items", "data.items.name")
            "name"
            >>> get_unique_suffix("data.items", "data.categories.name")
            "categories.name"
            >>> get_unique_suffix("", "data.items")
            "data.items"
        """
        if not full_path:
            self.logger.log_debug("Empty full path provided to get_unique_suffix")
            return ""
            
        if not base_path:
            self.logger.log_debug("Empty base path, returning full path as suffix")
            return full_path
            
        try:
            base_path_segments = base_path.split('.')
            full_path_segments = full_path.split('.')

            # Find index where paths start to differ
            divergence_index = next(
                (i for i, (base_segment, full_segment) in enumerate(zip(base_path_segments, full_path_segments)) 
                if base_segment != full_segment),
                min(len(base_path_segments), len(full_path_segments))
            )

            result = '.'.join(full_path_segments[divergence_index:])
            self.logger.log_debug(f"Extracted unique suffix '{result}' from base '{base_path}' and full '{full_path}'")
            return result
            
        except Exception as e:
            self.logger.log_error(f"Error getting unique suffix: {str(e)}")
            # Return the full path as a reasonable fallback
            return full_path

    def check_conditions(self, target_object: Dict[str, Any], condition_list: List[Dict[str, Any]], 
                     parent_path: str = "") -> bool:
        """
        Determines if an object meets all specified conditions.
        
        Acts as a filter function to identify objects that qualify for updates.
        All conditions must be satisfied for the function to return True.
        For each condition, it extracts the field path, resolves it against the target object,
        and checks if the resolved value matches any of the expected values.
        
        Args:
            target_object (Dict[str, Any]): Object to evaluate against conditions
            condition_list (List[Dict[str, Any]]): List of condition configurations defining expected field values
            parent_path (str, optional): Parent path in the JSON structure. Defaults to ""
            
        Returns:
            bool: True if all conditions are satisfied, False otherwise
        
        Example:
            condition_list = [{"flag_path": "$.type", "expected_values": ["A", "B"]}]
            Will return True only if target_object has a "type" field with value "A" or "B"
        """
        if not condition_list:
            self.logger.log_debug("No conditions specified, returning True")
            return True  # No conditions specified means all objects qualify
        
        if not target_object:
            self.logger.log_error("Empty target object provided to check_conditions")
            return False
            
        self.logger.log_debug(f"Checking {len(condition_list)} conditions against object")
        
        try:
            for condition_index, condition in enumerate(condition_list):
                raw_flag_path = condition.get(EnumConstants.FLAG_PATH, "")
                if not isinstance(raw_flag_path, str) or not raw_flag_path:
                    self.logger.log_error(f"Missing or invalid {EnumConstants.FLAG_PATH} in condition {condition_index}")
                    return False
                
                # Remove leading "$." if present
                path_no_prefix = raw_flag_path
                if path_no_prefix.startswith(EnumConstants.JSON_PATH_PREFIX):
                    path_no_prefix = path_no_prefix[len(EnumConstants.JSON_PATH_PREFIX):]
                
                # Normalize parent_path (strip leading "$." if present)
                parent = parent_path
                if parent.startswith(EnumConstants.JSON_PATH_PREFIX):
                    parent = parent[len(EnumConstants.JSON_PATH_PREFIX):]
                if parent.startswith("."):
                    parent = parent[1:]
                
                # Derive relative path on the target object
                rel_path = path_no_prefix
                if parent and rel_path.startswith(parent):
                    # Strip parent prefix and any leading dot
                    after = rel_path[len(parent):]
                    if after.startswith("."):
                        after = after[1:]
                    rel_path = after
                else:
                    # Fallback: keep only the last segment
                    rel_path = rel_path.split(".")[-1]
                
                allowed_values: List[Any] = condition.get(EnumConstants.EXPECTED_VALUES, [])
                self.logger.log_debug(f"Checking condition {condition_index}: relative path='{rel_path}', expected values={allowed_values}")
                
                # If wildcard array in rel_path, resolve against target_object as list
                if EnumConstants.ARRAY_WILDCARD in rel_path:
                    # e.g. nested arrays inside object
                    values = self.resolve_path_with_arrays(target_object, rel_path, return_list=True) or []
                    matched = False
                    for v in values:
                        if v in allowed_values:
                            matched = True
                            break
                    if not matched:
                        self.logger.log_debug(f"No matching value in array for path '{rel_path}'")
                        return False
                else:
                    # Simple field name
                    field_name = rel_path
                    if not isinstance(target_object, dict) or field_name not in target_object:
                        self.logger.log_debug(f"Field '{field_name}' not found in object or object is not a dict")
                        return False
                    actual_value: Any = target_object[field_name]
                    self.logger.log_debug(f"Found field '{field_name}' with value: {actual_value}")
                    if actual_value not in allowed_values:
                        self.logger.log_debug(f"Value '{actual_value}' not in expected values: {allowed_values}")
                        return False
            
            self.logger.log_debug("All conditions satisfied")
            return True  # All conditions were satisfied
            
        except Exception as e:
            self.logger.log_error(f"Error checking conditions: {str(e)}")
            return False


    def extract_query_param(self, obj: Dict[str, Any], path: str) -> Optional[str]:
        """
        Extracts a query parameter from a URL string using `[?query:...]` notation.
        
        This method parses URLs to extract specific query parameters. It first checks
        if the path includes query parameter notation, then resolves the base path to
        get the URL string, and finally extracts the specified parameter value.
        
        Args:
            obj (Dict[str, Any]): JSON object containing the URL field
            path (str): JSON path with query parameter extraction syntax
        
        Returns:
            Optional[str]: Extracted query parameter value or empty string if not found,
                          None if the path doesn't contain query parameter notation
            
        Raises:
            ValueError: If the path format is invalid
            urllib.parse.URLError: If URL parsing fails
            Exception: For other unexpected errors during extraction
            
        Example:
            >>> data = {"api_url": "https://example.com/api?id=123&type=user"}
            >>> extract_query_param(data, "api_url[?query:id]")
            "123"
            >>> extract_query_param(data, "api_url[?query:type]")
            "user"
        """
        if EnumConstants.QUERY_PARAM not in path:
            self.logger.log_debug(f"Path '{path}' does not contain query parameter notation")
            return None  # Not a query param path

        try:
            self.logger.log_debug(f"Extracting query parameter from path: {path}")
            # Extract base path and query parameter key
            base_path_parts = path.split(EnumConstants.QUERY_PARAM)
            if len(base_path_parts) != 2:
                error_msg = f"Invalid query parameter path format: {path}"
                self.logger.log_error(error_msg)
                raise ValueError(error_msg)
                
            base_path = base_path_parts[0]
            query_param = base_path_parts[1].rstrip("]")
            self.logger.log_debug(f"Base path: '{base_path}', query parameter: '{query_param}'")

            # Resolve the base path to get the URL string
            url = obj.get(base_path.strip())
            if not url:
                self.logger.log_error(f"URL not found at path: {base_path}")
                return ""

            # Parse the URL and extract query parameters
            self.logger.log_debug(f"Parsing URL: {url}")
            parsed_url = urllib.parse.urlparse(url)
            query_params = urllib.parse.parse_qs(parsed_url.query)

            result = query_params.get(query_param, [""])[0]  # Return first value or empty string
            self.logger.log_debug(f"Extracted query parameter '{query_param}' value: '{result}'")
            return result
            
        except ValueError as e:
            self.logger.log_error(f"Invalid path format: {str(e)}")
            return ""
        except Exception as e:
            self.logger.log_error(f"Error extracting query param from path '{path}': {str(e)}")
            return ""

    def _get_field_name_from_path(self, path: str) -> str:
        """
        Extract the field name from a JSON path.
        
        Returns the last segment of a dot-separated path, stripping any JSON path
        prefix if present.
        
        Args:
            path (str): The JSON path to extract the field name from
            
        Returns:
            str: The extracted field name
            
        Examples:
            >>> _get_field_name_from_path("$.data.items.name")
            "name"
            >>> _get_field_name_from_path("data.items.count")
            "count"
            >>> _get_field_name_from_path("single_field")
            "single_field"
        """
        if not path:
            self.logger.log_debug("Empty path provided to _get_field_name_from_path")
            return ""
            
        try:
            path_cleaned = path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)
            result = path_cleaned.split('.')[-1]
            self.logger.log_debug(f"Extracted field name '{result}' from path '{path}'")
            return result
        except Exception as e:
            self.logger.log_error(f"Error extracting field name from path '{path}': {str(e)}")
            return ""
            
    def parse_nested_json(self, json_data: Dict[str, Any], max_depth: int = 10) -> Dict[str, Any]:
        """
        Recursively parses and flattens a nested JSON structure into dot notation paths.
        
        This utility method is useful for debugging or analyzing complex JSON structures
        by flattening them into a dictionary where keys are dot-notated paths and values
        are the actual values at those paths.
        
        Args:
            json_data (Dict[str, Any]): The nested JSON data to parse
            max_depth (int, optional): Maximum recursion depth to prevent stack overflow. Defaults to 10.
            
        Returns:
            Dict[str, Any]: Dictionary with dot-notated paths as keys
            
        Example:
            >>> data = {"user": {"name": "John", "contacts": {"email": "john@example.com"}}}
            >>> parse_nested_json(data)
            {
                "user.name": "John",
                "user.contacts.email": "john@example.com"
            }
        """
        if not isinstance(json_data, dict) or max_depth <= 0:
            return {}
            
        try:
            self.logger.log_debug(f"Parsing nested JSON with max depth {max_depth}")
            result = {}
            
            def _traverse(obj: Dict[str, Any], path: str = "", depth: int = max_depth):
                if depth <= 0:
                    self.logger.log_error(f"Max recursion depth reached at path '{path}'")
                    return
                    
                if not isinstance(obj, dict):
                    return
                    
                for key, value in obj.items():
                    current_path = f"{path}.{key}" if path else key
                    
                    if isinstance(value, dict):
                        _traverse(value, current_path, depth - 1)
                    elif isinstance(value, list):
                        # Handle lists by adding an index to the path
                        for i, item in enumerate(value):
                            list_path = f"{current_path}[{i}]"
                            if isinstance(item, dict):
                                _traverse(item, list_path, depth - 1)
                            else:
                                result[list_path] = item
                    else:
                        result[current_path] = value
            
            _traverse(json_data)
            self.logger.log_debug(f"Parsed {len(result)} nested JSON paths")
            return result
            
        except Exception as e:
            self.logger.log_error(f"Error parsing nested JSON: {str(e)}")
            return {}