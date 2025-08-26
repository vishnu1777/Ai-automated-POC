from processors._base_action_handler import OperationHandler
from typing import Dict, Any, List, Union, Optional, Set
from utils import error_handling
import datetime
from processors.strategy._extraction_strategy import ExtractionStrategy, UniqueValuesStrategy
from processors.common._base_process_handler import BaseOperationUtil, EnumConstants


class ReplaceOperationHandler(OperationHandler, BaseOperationUtil):
    """
    Handler for 'replace' operations that updates response values based on extraction configurations.
    
    This class is responsible for replacing or updating values in API responses according to 
    extraction configurations. It supports both direct updates to the response and updates to 
    nested objects within collections. The handler can filter objects based on conditions and 
    apply different update strategies based on configuration flags.
    
    Attributes:
        Inherits attributes from BaseOperationUtil
        
    Raises:
        ValueError: When extraction configurations are invalid or improperly formatted
        KeyError: When specified JSON paths or keys cannot be found in the response
        TypeError: When object types don't match expected types during processing
        Exception: For other unexpected errors during extraction and update operations
    """
    
    def __init__(self):
        """Initialize the ReplaceOperationHandler with base utility methods."""
        BaseOperationUtil.__init__(self)

    def process(self, response: Dict[str, Any], 
               extraction_map: Dict[str, Any], request_name: str) -> None:
        """
        Process replace operations by extracting and updating response values.
        
        This is the main entry point for the handler, which delegates to appropriate
        processing methods based on the extraction configuration.
        
        Args:
            response: The full API response as a dictionary
            extraction_map: Configuration map defining what values to extract and update
            request_name: Name of the request being processed
            
        Raises:
            Exception: If any processing errors occur, handled at the process_extraction_config level
        """
        try:
            self._process_extraction_config(response, extraction_map, self.process_and_update_obj)
        except Exception as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"Error processing replace operation for {request_name}: {str(e)}")
            raise

    def process_and_update_obj(self, 
                           response: Dict[str, Any], 
                           group_key: str, 
                           json_paths: Dict[str, str], 
                           conditions: List[Dict[str, Any]], 
                           **flags: Any) -> None:
        """
        Process and update grouped values that must belong to the same object.
        
        This method determines whether to update direct keys in the response or
        to update nested objects based on the JSON paths and conditions.
        
        Args:
            response: Full API response dictionary
            group_key: Key group being processed
            json_paths: Mapping of keys to JSON paths for field updates
            conditions: Conditions to filter objects
            flags: Additional processing flags
            
        Raises:
            ValueError: If JSON paths or conditions have invalid format
            KeyError: If referenced paths don't exist in the response
            TypeError: If object types don't match expectations
            Exception: For other unexpected errors during processing
        """
        try:
            # Input validation
            if not json_paths:
                raise ValueError(f"Empty json_paths for group_key: {group_key}")
                
            # Determine parent path
            parent_path = self._get_parent_path(json_paths)
            
            # If there is no parent path, update response directly
            if not parent_path or parent_path == "[*]":
                self._update_direct_keys(response if not parent_path == "[*]" else response[0], json_paths, **flags)
                return
            
            # Get all objects that could contain grouped values
            objects = self.resolve_path_with_arrays(response, parent_path, return_list=True)
            if not objects:
                self.logger.log_debug(f"No objects found at path '{parent_path}'")
                return
            
            # Ensure objects is a list for uniform processing
            if not isinstance(objects, list):
                objects = [objects]

            # Update nested objects
            self._update_nested_objects(objects, json_paths, conditions, **flags)
        
        except ValueError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"ValueError in process_and_update_obj for '{group_key}': {str(e)}")
            raise
        except KeyError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"KeyError in process_and_update_obj for '{group_key}': {str(e)}")
            raise
        except TypeError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"TypeError in process_and_update_obj for '{group_key}': {str(e)}")
            raise
        except Exception as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"Unexpected error in process_and_update_obj for '{group_key}': {str(e)}")
            raise

    def _get_parent_path(self, json_paths: Dict[str, str]) -> str:
        """
        Extract and return the parent path before the last dot.
        
        This method determines the parent path for nested object updates
        by extracting everything before the last segment in the first JSON path.
        
        Args:
            json_paths: Mapping of keys to JSON paths
        
        Returns:
            str: Parent path or empty string if no parent exists
            
        Raises:
            ValueError: If json_paths is empty
            TypeError: If json_paths contains non-string values
            Exception: For other unexpected errors
        """
        try:
            if not json_paths:
                raise ValueError("Empty json_paths provided")
                
            key, first_path = next(iter(json_paths.items()))
            
            if not isinstance(first_path, str):
                raise TypeError(f"JSON path must be a string, got {type(first_path)}")
                
            first_path_cleaned = first_path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)
            return '.'.join(first_path_cleaned.split('.')[:-1]) if '.' in first_path_cleaned else ""
            
        except (ValueError, TypeError) as e:
            self.logger.log_error(f"Error extracting parent path: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _get_parent_path: {str(e)}")
            raise ValueError(f"Failed to extract parent path: {str(e)}")
    
    def _update_direct_keys(self, target_dict: Dict[str, Any], json_paths: Dict[str, str], **flags) -> None:
        """
        Update a target dictionary with stored values using direct JSON paths.
        
        This method handles the top-level updates to a dictionary (payload/query/header) by 
        mapping keys from the local store to the target dictionary using JSON paths.
        
        Args:
            target_dict: Dictionary to update with values from local store
            json_paths: Mapping of local store keys to JSON paths in target dictionary
            flags: Additional processing options:
                - unique_multi_select: When True, handles fields as multi-select values
        
        Example:
            If json_paths contains {"doj": "$.date"} and local store has "doj" = "2023-01-01",
            then target_dict will have {"date": "2023-01-01"} (possibly formatted differently)
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            TypeError: If target_dict is not a dictionary
            Exception: For other unexpected errors during updates
        """
        try:
            if not isinstance(target_dict, dict):
                raise TypeError(f"Expected target_dict to be a dictionary, got {type(target_dict)}")
                
            is_multi_select = flags.get(EnumConstants.UNIQUE_MULTI_SELECT, False)
            
            if is_multi_select:
                self._update_with_multi_select(target_dict, json_paths)
            else:
                self._update_with_direct_assignment(target_dict, json_paths)
                
        except KeyError as e:
            error_handling.set_status_failed(target_dict)
            self.logger.log_error(f"KeyError in _update_direct_keys: {str(e)}")
            raise
        except TypeError as e:
            error_handling.set_status_failed(target_dict)
            self.logger.log_error(f"TypeError in _update_direct_keys: {str(e)}")
            raise
        except Exception as e:
            error_handling.set_status_failed(target_dict)
            self.logger.log_error(f"Unexpected error in _update_direct_keys: {str(e)}")
            raise

    def _update_nested_objects(self, objects: List[Dict[str, Any]], json_paths: Dict[str, str], 
                        conditions: List[Dict[str, Any]], **flags) -> None:
        """
        Update nested objects in a collection that meet specified conditions.
        
        This method allows selective updating of items within a collection based on
        filter conditions. Only objects matching all conditions will be updated.
        
        Args:
            objects: Collection of dictionary objects to potentially update
            json_paths: Mapping of local store keys to JSON paths for field updates
            conditions: List of condition dictionaries to filter qualifying objects
            flags: Additional processing flags that determine update behavior
        
        Note:
            Each condition in conditions should have:
            - "flag_path": Path to the field to check
            - "expected_values": List of valid values for that field
            
        Raises:
            TypeError: If objects is not a list or contains non-dictionary items
            ValueError: If conditions have invalid format
            KeyError: If referenced paths don't exist in the objects
            Exception: For other unexpected errors during updates
        """
        try:
            if not isinstance(objects, list):
                raise TypeError(f"Expected objects to be a list, got {type(objects)}")
                
            # Validate conditions format
            for condition in conditions:
                if not isinstance(condition, dict):
                    raise TypeError(f"Expected condition to be a dictionary, got {type(condition)}")
                if "flag_path" not in condition or "expected_values" not in condition:
                    raise ValueError("Condition must have 'flag_path' and 'expected_values' keys")
            
            # Create appropriate strategy based on configuration flags
            strategy: ExtractionStrategy = ExtractionStrategy.from_flags(**flags)
            self._process_objects_with_strategy(objects, json_paths, conditions, strategy)
            
        except (TypeError, ValueError) as e:
            self.logger.log_error(f"Error in _update_nested_objects: {str(e)}")
            raise
        except KeyError as e:
            self.logger.log_error(f"KeyError in _update_nested_objects: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _update_nested_objects: {str(e)}")
            raise
    
    def _update_with_multi_select(self, target_dict: Dict[str, Any], json_paths: Dict[str, str]) -> None:
        """
        Update target dictionary with multi-select value handling.
        
        This method updates the target dictionary by handling values that may need
        to be collected into lists or comma-separated strings before being assigned.
        
        Args:
            target_dict: Dictionary to update with values
            json_paths: Mapping of store keys to JSON paths
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            Exception: For other unexpected errors during updates
        """
        try:
            temp_values: Dict[str, Union[str, List[Any]]] = {}
            
            for store_key, json_path in json_paths.items():
                if not json_path or not isinstance(json_path, str):
                    self.logger.log_error(f"Invalid JSON path for key '{store_key}'")
                    continue
                    
                dict_key = json_path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)
                
                # Verify existence of the key in local store
                if not self.local_store.has_key(store_key):
                    self.logger.log_debug(f"Key '{store_key}' not found in local store, skipping")
                    continue
                    
                value = self.local_store.get_value(store_key)
                
                # Special handling for date of journey values
                if store_key == EnumConstants.DOJ:
                    try:
                        value = self._format_date_value(value, target_dict.get(dict_key, ""))
                    except (ValueError, TypeError) as e:
                        self.logger.log_error(f"Error formatting date for '{store_key}': {str(e)}")
                        continue
                
                # Special handling for boarding time values (convert HH:MM to HH.MM)
                if store_key.endswith(EnumConstants.BOARDING_TIME):
                    try:
                        value = self.convert_time_format(value)
                    except (ValueError, TypeError) as e:
                        self.logger.log_error(f"Error converting time format for '{store_key}': {str(e)}")
                        continue
                
                # Append or create multi-select values
                if dict_key in temp_values:
                    if isinstance(temp_values[dict_key], list):
                        temp_values[dict_key].append(value)
                    else:
                        temp_values[dict_key] = f"{temp_values[dict_key]},{value}"
                else:
                    temp_values[dict_key] = [value] if isinstance(value, list) else value
            
            # Batch update the target dictionary
            target_dict.update(temp_values)
            
        except KeyError as e:
            self.logger.log_error(f"KeyError in _update_with_multi_select: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _update_with_multi_select: {str(e)}")
            raise

    def _update_with_direct_assignment(self, target_dict: Dict[str, Any], json_paths: Dict[str, str]) -> None:
        """
        Update target dictionary with direct key assignment.
        
        This method performs straightforward updates of the target dictionary using
        direct key-to-value assignments from the local store.
        
        Args:
            target_dict: Dictionary to update with values
            json_paths: Mapping of store keys to JSON paths
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            Exception: For other unexpected errors during updates
        """
        try:
            for store_key, json_path in json_paths.items():
                if not json_path or not isinstance(json_path, str):
                    self.logger.log_error(f"Invalid JSON path for key '{store_key}'")
                    continue
                    
                dict_key = json_path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)
                dict_key = dict_key.split(".")[-1]
                # Verify existence of the key in local store
                if not self.local_store.has_key(store_key):
                    self.logger.log_debug(f"Key '{store_key}' not found in local store, skipping")
                    continue
                    
                value = self.local_store.get_value(store_key)
                
                # Special handling for date of journey values
                if store_key == EnumConstants.DOJ:
                    try:
                        value = self._format_date_value(value, target_dict.get(dict_key, ""))
                    except (ValueError, TypeError) as e:
                        self.logger.log_error(f"Error formatting date for '{store_key}': {str(e)}")
                        continue
                
                # Special handling for boarding time values (convert HH:MM to HH.MM)
                if store_key.endswith(EnumConstants.BOARDING_TIME):
                    try:
                        value = self.convert_time_format(value)
                    except (ValueError, TypeError) as e:
                        self.logger.log_error(f"Error converting time format for '{store_key}': {str(e)}")
                        continue
                    
                target_dict[dict_key] = value
                
        except KeyError as e:
            self.logger.log_error(f"KeyError in _update_with_direct_assignment: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _update_with_direct_assignment: {str(e)}")
            raise
    
    def _format_date_value(self, value: str, target_format_example: str) -> str:
        """
        Format date value according to detected target format.
        
        This method converts a date string from its original format to the target format
        determined by examining an example date string from the target.
        
        Args:
            value: Date string to format
            target_format_example: Example date string to determine target format
            
        Returns:
            str: Formatted date string
            
        Raises:
            ValueError: If date strings are invalid or cannot be parsed
            TypeError: If inputs are not strings
            Exception: For other unexpected errors during formatting
        """
        try:
            if not isinstance(value, str):
                raise TypeError(f"Date value must be a string, got {type(value)}")
                
            if not value:
                raise ValueError("Empty date value provided")
                
            # Detect format from example if provided
            if target_format_example and isinstance(target_format_example, str):
                detected_format = self.detect_date_format(target_format_example)
                if not detected_format:
                    raise ValueError(f"Could not detect date format from example: {target_format_example}")
            else:
                # Default format if no example is provided
                detected_format = "%Y-%m-%d"
                
            # Parse and format the date
            return datetime.datetime.strptime(value, "%Y-%m-%d").strftime(detected_format)
            
        except (ValueError, TypeError) as e:
            self.logger.log_error(f"Error formatting date value '{value}': {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _format_date_value: {str(e)}")
            raise ValueError(f"Failed to format date value '{value}': {str(e)}")

    def _process_objects_with_strategy(self, objects: List[Dict[str, Any]], 
                                json_paths: Dict[str, str],
                                conditions: List[Dict[str, Any]],
                                strategy: ExtractionStrategy) -> None:
        """
        Process objects according to the chosen strategy.
        
        This method applies the appropriate update strategy to objects that
        meet the specified conditions, either using unique or standard strategies.
        
        Args:
            objects: List of objects to process
            json_paths: Mapping of store keys to JSON paths
            conditions: List of condition dictionaries to filter objects
            strategy: Strategy object controlling update behavior
            
        Raises:
            TypeError: If strategy is not an ExtractionStrategy
            ValueError: If conditions have invalid format
            Exception: For other unexpected errors during processing
        """
        try:
            if not isinstance(strategy, ExtractionStrategy):
                raise TypeError(f"Expected strategy to be an ExtractionStrategy, got {type(strategy)}")
                
            # Create tracking context using the strategy's method if available,
            # otherwise default to traditional approach for backward compatibility
            if hasattr(strategy, 'create_tracking_context'):
                tracking_context = strategy.create_tracking_context()
                visited_keys: Set[str] = set()  # Keys are always tracked regardless of strategy
                
                # Process each object with the strategy's tracking context
                for obj_index, obj in enumerate(objects):
                    try:
                        if not isinstance(obj, dict):
                            self.logger.log_debug(f"Skipping non-dictionary object at index {obj_index}")
                            continue
                            
                        if not self.check_conditions(obj, conditions):
                            continue  # Skip objects that don't match filtering criteria
                        
                        # Use the tracking context with the strategy
                        self._apply_strategy_with_tracking(obj, json_paths, visited_keys, tracking_context, strategy)
                            
                    except Exception as e:
                        # Log error but continue processing other objects
                        self.logger.log_error(f"Error processing object at index {obj_index}: {str(e)}")
                        continue
            else:
                # Backward compatibility mode
                is_unique_multi: bool = isinstance(strategy, UniqueValuesStrategy)
                visited_keys: Set[str] = set()
                
                for obj_index, obj in enumerate(objects):
                    try:
                        if not isinstance(obj, dict):
                            self.logger.log_debug(f"Skipping non-dictionary object at index {obj_index}")
                            continue
                            
                        if not self.check_conditions(obj, conditions):
                            continue  # Skip objects that don't match filtering criteria
                        
                        if is_unique_multi:
                            self._apply_unique_strategy(obj, json_paths, visited_keys)
                        else:
                            self._apply_standard_strategy(obj, json_paths)
                            
                    except Exception as e:
                        self.logger.log_error(f"Error processing object at index {obj_index}: {str(e)}")
                        continue
                    
        except TypeError as e:
            self.logger.log_error(f"TypeError in _process_objects_with_strategy: {str(e)}")
            raise
        except ValueError as e:
            self.logger.log_error(f"ValueError in _process_objects_with_strategy: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _process_objects_with_strategy: {str(e)}")
            raise

    def _apply_strategy_with_tracking(self, 
                                   obj: Dict[str, Any], 
                                   json_paths: Dict[str, str],
                                   visited_keys: Set[str],
                                   tracking_context: Any,
                                   strategy: ExtractionStrategy) -> None:
        """
        Apply strategy with tracking context to update object values.
        
        This method uses the strategy's tracking context to determine how values
        should be updated in the target object.
        
        Args:
            obj: Object to update
            json_paths: Mapping of store keys to JSON paths
            visited_keys: Set of already processed keys
            tracking_context: Strategy-specific tracking context
            strategy: Strategy object controlling update behavior
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            Exception: For other unexpected errors during updates
        """
        try:
            temp_values: Dict[str, List[Any]] = {}
            
            for store_key, path in json_paths.items():
                field_name: str = self._extract_field_name(path)
                
                if not field_name:
                    self.logger.log_debug(f"Empty field name extracted from path '{path}', skipping")
                    continue
                    
                if not isinstance(obj, dict) or field_name not in obj:
                    continue
                
                # Verify existence of the key in local store
                if not self.local_store.has_key(store_key):
                    self.logger.log_debug(f"Key '{store_key}' not found in local store, skipping")
                    continue
                    
                value: Any = self.local_store.get_value(store_key)

                # Use strategy to determine if value should be included
                if not strategy.should_include_value(value, tracking_context):
                    self.logger.log_debug(f"Strategy excluded value for field '{field_name}'")
                    continue
                
                # Update tracking for this value
                strategy.update_tracking(value, tracking_context)
                
                if isinstance(obj[field_name], list):
                    # Collect values for list fields
                    temp_values.setdefault(field_name, []).append(value)
                elif store_key not in visited_keys:
                    # Only update once for unique fields
                    visited_keys.add(store_key)
                    if isinstance(obj[field_name], str):
                        obj[field_name] = str(value)
                    else:
                        obj[field_name] = value
                    
                    # For unique strategies, we might want to stop after first match
                    if isinstance(strategy, UniqueValuesStrategy):
                        return
            
            # Apply collected multi-select values in batch
            obj.update(temp_values)
            
        except KeyError as e:
            self.logger.log_error(f"KeyError in _apply_strategy_with_tracking: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _apply_strategy_with_tracking: {str(e)}")
            raise

    def _apply_unique_strategy(self, obj: Dict[str, Any], 
                        json_paths: Dict[str, str], 
                        visited_keys: Set[str]) -> None:
        """
        Apply the unique values strategy to an object.
        
        This strategy ensures that each key is only updated once across all objects,
        and handles multi-select values by collecting them into lists.
        
        Args:
            obj: Object to update
            json_paths: Mapping of store keys to JSON paths
            visited_keys: Set of already processed keys
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            Exception: For other unexpected errors during updates
        """
        try:
            temp_values: Dict[str, List[Any]] = {}
            
            for store_key, path in json_paths.items():
                field_name: str = self._extract_field_name(path)
                
                if not field_name:
                    self.logger.log_debug(f"Empty field name extracted from path '{path}', skipping")
                    continue
                    
                if not isinstance(obj, dict) or field_name not in obj:
                    continue
                
                # Verify existence of the key in local store
                if not self.local_store.has_key(store_key):
                    self.logger.log_debug(f"Key '{store_key}' not found in local store, skipping")
                    continue
                    
                value: Any = self.local_store.get_value(store_key)

                if isinstance(obj[field_name], list):
                    # Collect values for list fields
                    temp_values.setdefault(field_name, []).append(value)
                elif store_key not in visited_keys:
                    # Only update once for unique fields
                    visited_keys.add(store_key)
                    if isinstance(obj[field_name], str):
                        obj[field_name] = str(value)
                    else:
                        obj[field_name] = value
                    return  # Stop after first match for unique strategy
            
            # Apply collected multi-select values in batch
            obj.update(temp_values)
            
        except KeyError as e:
            self.logger.log_error(f"KeyError in _apply_unique_strategy: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _apply_unique_strategy: {str(e)}")
            raise

    def _apply_standard_strategy(self, obj: Dict[str, Any], json_paths: Dict[str, str]) -> None:
        """
        Apply the standard update strategy to an object.
        
        This strategy updates each matching field in the object directly,
        preserving the field's type (list or scalar).
        
        Args:
            obj: Object to update
            json_paths: Mapping of store keys to JSON paths
            
        Raises:
            KeyError: If referenced keys don't exist in the local store
            Exception: For other unexpected errors during updates
        """
        try:
            for store_key, path in json_paths.items():
                field_name: str = self._extract_field_name(path)
                
                if not field_name:
                    self.logger.log_debug(f"Empty field name extracted from path '{path}', skipping")
                    continue
                    
                if not isinstance(obj, dict) or field_name not in obj:
                    continue
                
                # Verify existence of the key in local store
                if not self.local_store.has_key(store_key):
                    self.logger.log_debug(f"Key '{store_key}' not found in local store, skipping")
                    continue
                    
                value: Any = self.local_store.get_value(store_key)
                
                if isinstance(obj[field_name],str):
                    obj[field_name] = str(value)
                elif isinstance(obj[field_name],list):
                    obj[field_name] = [value]
                else:
                    obj[field_name] = value
                
        except KeyError as e:
            self.logger.log_error(f"KeyError in _apply_standard_strategy: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _apply_standard_strategy: {str(e)}")
            raise

    def _extract_field_name(self, path: str) -> str:
        """
        Extract the field name from a JSON path.
        
        This method extracts the last segment of a JSON path to get the field name
        that should be updated in the target object.
        
        Args:
            path: JSON path string
            
        Returns:
            str: Extracted field name
            
        Raises:
            TypeError: If path is not a string
            ValueError: If path format is invalid
            Exception: For other unexpected errors during extraction
        """
        try:
            if not isinstance(path, str):
                raise TypeError(f"Path must be a string, got {type(path)}")
                
            if not path:
                raise ValueError("Empty path provided")
                
            # Handle JSON path prefix if present
            cleaned_path = path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1) if path.startswith(EnumConstants.JSON_PATH_PREFIX) else path
            
            # Split and get last segment
            path_segments = cleaned_path.split('.')
            if not path_segments:
                raise ValueError(f"Invalid path format: {path}")
                
            field_name = path_segments[-1]
            
            # Handle array notation if present
            if '[' in field_name:
                field_name = field_name.split('[')[0]
                
            return field_name
            
        except (TypeError, ValueError) as e:
            self.logger.log_error(f"Error extracting field name from path '{path}': {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in _extract_field_name for path '{path}': {str(e)}")
            raise ValueError(f"Failed to extract field name from path '{path}': {str(e)}")