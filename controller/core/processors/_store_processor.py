from processors._base_action_handler import OperationHandler
from typing import Dict, Any, List, Optional, Set, Tuple, Union, Callable
from processors.strategy._extraction_strategy import ExtractionStrategy, UniqueValuesStrategy, DefaultStrategy
from utils import error_handling
from processors.common._base_process_handler import BaseOperationUtil, EnumConstants


class StoreOperationHandler(OperationHandler, BaseOperationUtil):
    """
    Handler for 'store' operations that extracts and stores values from API responses.
    
    This class is responsible for processing response data according to extraction configurations,
    applying filtering conditions, and storing the resulting values in the global or local store.
    It supports various extraction strategies and processing types based on the structure of the
    response data and JSON paths.
    
    Attributes:
        Inherits attributes from BaseOperationUtil
    
    Raises:
        KeyError: When specified JSON paths or keys cannot be found in the response
        ValueError: When extraction configurations are invalid or improperly formatted
        TypeError: When object types don't match expected types during processing
        Exception: For other unexpected errors during extraction and storage operations
    """

    def __init__(self):
        """Initialize the StoreOperationHandler with base utility methods."""
        BaseOperationUtil.__init__(self)
        
    def process(self, response: Dict[str, Any], 
               extraction_map: Dict[str, Any], request_name: str) -> None:
        """
        Process store operations by extracting and storing values from response.
        
        This is the main entry point for the handler, which delegates to appropriate
        processing methods based on the extraction configuration.
        
        Args:
            response: The full API response as a dictionary
            extraction_map: Configuration map defining what values to extract and how
            request_name: Name of the request being processed
            
        Raises:
            Exception: If any processing errors occur, handled at the process_extraction_config level
        """
        try:
            self._process_extraction_config(response, extraction_map, self.process_and_store_value)
        except Exception as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"Error processing store operation for {request_name}: {str(e)}")
            raise

    def process_and_store_value(self, 
                        response: Dict[str, Any], 
                        group_key: str, 
                        json_paths: Dict[str, str], 
                        conditions: List[Dict[str, Any]], 
                        **flags: Any) -> None:
        """
        Process and store grouped values that must belong to the same object.
        
        This method determines the appropriate extraction strategy and processing type
        based on the JSON paths and flags, then delegates to the appropriate processing method.
        
        Args:
            response: Full API response dictionary
            group_key: Key group being processed, used as namespace for stored values
            json_paths: Mapping of keys to JSON paths for value extraction
            conditions: List of conditions to filter objects (may be empty)
            **flags: Additional processing flags that control extraction behavior
            
        Raises:
            ValueError: If json_paths is empty or improperly formatted
            KeyError: If required JSON paths are missing in the response
            TypeError: If object types don't match expectations during processing
            Exception: For other processing errors not specifically caught
        """
        try:
            # Input validation
            if not json_paths:
                raise ValueError(f"Empty json_paths for group_key: {group_key}")
                
            # Get first path to determine processing approach
            first_key, first_path = next(iter(json_paths.items()))
            if not isinstance(first_path, str):
                raise TypeError(f"JSON path must be a string, got {type(first_path)}")
                
            first_path_cleaned = first_path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)

            # Create appropriate strategy based on flags
            strategy = ExtractionStrategy.from_flags(**flags)
            
            # Determine processing type and execute appropriate method
            processing_type = self._determine_processing_type(first_path_cleaned)
            self._execute_processing_strategy(processing_type, response, json_paths, 
                                            first_path_cleaned, conditions, strategy, group_key)
            
        except ValueError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"ValueError in process_and_store_value for '{group_key}': {str(e)}")
            raise
        except KeyError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"KeyError in process_and_store_value for '{group_key}': {str(e)}")
            raise
        except TypeError as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"TypeError in process_and_store_value for '{group_key}': {str(e)}")
            raise
        except Exception as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"Unexpected error in process_and_store_value for '{group_key}': {str(e)}")
            raise

    def _determine_processing_type(self, path: str) -> str:
        """
        Determine the appropriate processing type based on the JSON path pattern.
        
        Args:
            path: The cleaned JSON path string without prefix
            
        Returns:
            str: Enum constant indicating the processing type to use
            
        Raises:
            ValueError: If the path format is invalid or cannot be parsed
        """
        try:
            if not path:
                raise ValueError("Empty JSON path provided")
                
            if EnumConstants.QUERY_PARAM in path:
                return EnumConstants.PROCESSING_TYPE_QUERY_BASED
            elif not self.extract_parent_path(path):
                return EnumConstants.PROCESSING_TYPE_DIRECT_VALUES
            else:
                return EnumConstants.PROCESSING_TYPE_OBJECT_LIST
        except Exception as e:
            self.logger.log_error(f"Error determining processing type: {str(e)}")
            raise ValueError(f"Failed to determine processing type from path '{path}': {str(e)}")
        
    def _execute_processing_strategy(self, 
                                    processing_type: str, 
                                    response: Dict[str, Any],
                                    json_paths: Dict[str, str], 
                   
                                    first_path_cleaned: str,
                                    conditions: List[Dict[str, Any]],
                                    strategy: ExtractionStrategy,
                                    group_key: str) -> None:
        """
        Execute the appropriate processing method based on determined type.
        
        Args:
            processing_type: Type of processing to perform (from EnumConstants)
            response: Full API response dictionary
            json_paths: Mapping of keys to JSON paths
            first_path_cleaned: First JSON path without prefix
            conditions: List of conditions to filter objects
            strategy: Strategy to use for extraction and filtering
            group_key: Key group being processed
            
        Raises:
            ValueError: If the processing_type is not recognized
            Exception: If the selected processing method raises an exception
        """
        try:
            if processing_type == EnumConstants.PROCESSING_TYPE_QUERY_BASED:
                self._process_query_based(response, json_paths, first_path_cleaned, group_key)
            elif processing_type == EnumConstants.PROCESSING_TYPE_DIRECT_VALUES:
                self.store_direct_values(self.global_store, response, json_paths, group_key)
            elif processing_type == EnumConstants.PROCESSING_TYPE_OBJECT_LIST:
                self._process_object_list(response, json_paths, first_path_cleaned, conditions, strategy, group_key)
            else:
                raise ValueError(f"Unknown processing type: {processing_type}")
        except Exception as e:
            self.logger.log_error(f"Error executing processing strategy '{processing_type}': {str(e)}")
            raise

    def _process_query_based(self, 
                           response: Dict[str, Any],
                           json_paths: Dict[str, str],
                           first_path_cleaned: str,
                           group_key: str) -> None:
        """
        Process using query-based extraction from the response.
        
        Extracts a parameter value using the first path and stores it for all keys.
        
        Args:
            response: Full API response dictionary
            json_paths: Mapping of keys to JSON paths
            first_path_cleaned: First JSON path without prefix
            group_key: Key group being processed
            
        Raises:
            KeyError: If the parameter cannot be extracted from the response
            ValueError: If the parameter extraction fails
        """
        try:
            param_value = self.extract_query_param(response, first_path_cleaned)
            if param_value is None:
                raise ValueError(f"Failed to extract query parameter from path '{first_path_cleaned}'")
                
            for key, _ in json_paths.items():
                if not self.local_store.get_value(f"{key}"):
                    self.local_store.set_value(f"{key}", param_value)

        except Exception as e:
            self.logger.log_error(f"Error processing query-based extraction for '{group_key}': {str(e)}")
            raise

    def store_direct_values(self, 
                          global_store, 
                          response: Dict[str, Any], 
                          json_paths: Dict[str, str],
                          group_key: str) -> None:
        """
        Store direct values in global storage when no parent path exists.
        
        This method handles simple, direct extraction of values from the response
        without traversing object hierarchies.
        
        Args:
            global_store: Global store to use for persistence
            response: API response dictionary
            json_paths: Mapping of keys to JSON paths
            group_key: Key group being processed
            
        Raises:
            KeyError: If referenced keys don't exist in the response
            TypeError: If the response is not a dictionary
            Exception: For other unexpected errors during storage
        """
        if not isinstance(response, dict):
            raise TypeError(f"Expected response to be a dictionary, got {type(response)}")
            
        # Collect all values first to avoid partial updates
        values_to_store = {}
            
        try:
            for sub_key, sub_path in json_paths.items():
                sub_path_cleaned = sub_path.replace(EnumConstants.JSON_PATH_PREFIX, "", 1)
                if sub_path_cleaned not in response:
                    raise KeyError(f"Key '{sub_path_cleaned}' not found in response")
                values_to_store[sub_key] = response[sub_path_cleaned]
                
            # Store all collected values
            for sub_key, value in values_to_store.items():
                self.local_store.set_value(f"{group_key}.{sub_key}", value)
                
        except KeyError as e:
            self.logger.log_error(f"KeyError in store_direct_values: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error while storing direct values: {str(e)}")
            raise

    def _process_object_list(self, 
                           response: Dict[str, Any],
                           json_paths: Dict[str, str],
                           first_path_cleaned: str,
                           conditions: List[Dict[str, Any]],
                           strategy: ExtractionStrategy,
                           group_key: str) -> None:
        """
        Process a list of objects that match the given conditions.
        
        This method extracts a parent path from the first JSON path, resolves it to a list of objects,
        filters them by conditions, and stores the extracted values according to the strategy.
        
        Args:
            response: Full API response dictionary
            json_paths: Mapping of keys to JSON paths
            first_path_cleaned: First JSON path without prefix
            conditions: List of conditions to filter objects
            strategy: Strategy to use for extraction and filtering
            group_key: Key group being processed
            
        Raises:
            ValueError: If the parent path cannot be extracted or resolved
            TypeError: If the resolved objects are not of the expected type
            Exception: For other unexpected errors during processing
        """
        try:
            parent_path = self.extract_parent_path(first_path_cleaned)
            if not parent_path:
                raise ValueError(f"Failed to extract parent path from '{first_path_cleaned}'")
            
            # Resolve array of objects
            objects = self.resolve_path_with_arrays(response, parent_path, return_list=True)
            if not objects:
                self.logger.log_debug(f"No objects found at path '{parent_path}'")
                return

            if not isinstance(objects, list):
                objects = [objects]

            # Prepare tracking context
            tracking_context = strategy.create_tracking_context()
            used_keys = set()

            # Derive leaf field names for json_paths once
            # E.g. full_path "OrderItemDetails[*].uuid" -> leaf "uuid"
            relative_paths = {}
            for store_key, full_path in json_paths.items():
                # strip any leading "$." if present
                path_no_prefix = full_path
                if path_no_prefix.startswith(EnumConstants.JSON_PATH_PREFIX):
                    path_no_prefix = path_no_prefix[len(EnumConstants.JSON_PATH_PREFIX):]
                # remove parent_path prefix if present
                rel = path_no_prefix
                if parent_path and rel.startswith(parent_path):
                    after = rel[len(parent_path):]
                    if after.startswith("."):
                        after = after[1:]
                    rel = after
                # finally, keep only last segment if still contains dots
                leaf = rel.split(".")[-1]
                relative_paths[store_key] = leaf

            # Process each object
            for obj in objects:
                try:
                    if not isinstance(obj, dict):
                        continue
                    if self.check_conditions(obj, conditions, parent_path):
                        # For each key to store, extract from obj via relative leaf
                        for store_key, leaf in relative_paths.items():
                            # Attempt direct lookup first
                            if leaf in obj:
                                value = obj.get(leaf)
                            else:
                                # fallback to resolver in case of nested/wildcard inside object
                                value = self.resolve_path_with_arrays(obj, leaf, return_list=False)
                            # Store value; if multiple matches expected, user can adjust to accumulate
                            storage_name = f"{group_key}.{store_key}"
                            self.local_store.set_value(storage_name, value)
                            self.logger.log_debug(f"Stored {storage_name} = {value}")
                        # Track used_keys if needed by strategy
                        used_keys.update(relative_paths.keys())
                except Exception as e:
                    self.logger.log_error(f"Error processing object in list: {str(e)}")
                    continue
        except ValueError as e:
            self.logger.log_error(f"ValueError in _process_object_list: {str(e)}")
            raise
        except TypeError as e:
            self.logger.log_error(f"TypeError in _process_object_list: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Error processing object list: {str(e)}")
            raise


    def _store_collected_values(self, 
                              values_to_store: Dict[str, Any],
                              used_keys: Set[str],
                              group_key: str) -> None:
        """
        Store all collected values in the local store and update tracking of used keys.
        
        Args:
            values_to_store: Dictionary mapping keys to values to store
            used_keys: Set of keys already processed, updated by this method
            group_key: Key group being processed, used as namespace
            
        Raises:
            Exception: If storing any value fails
        """
        try:
            for sub_key, value in values_to_store.items():
                self.local_store.set_value(f"{group_key}.{sub_key}", value)
                used_keys.add(sub_key)
        except Exception as e:
            self.logger.log_error(f"Error storing collected values for '{group_key}': {str(e)}")
            raise

    def store_extracted_values(self, 
                         global_store, 
                         obj: Dict[str, Any], 
                         json_paths: Dict[str, str],
                         tracking_context: Any, 
                         used_keys: Set[str], 
                         group_key: str,
                         strategy: Optional[ExtractionStrategy] = None) -> None:
        """
        Extract and store values according to the provided strategy.
        
        This method extracts values from an object based on JSON paths and
        stores them according to the provided strategy, which may filter
        or transform the values before storage.
        
        Args:
            global_store: Global store to use for persistence
            obj: Object to extract values from
            json_paths: Mapping of keys to JSON paths
            tracking_context: Strategy-specific tracking context
            used_keys: Set of keys already processed
            group_key: Key group being processed, used as namespace
            strategy: Strategy object controlling extraction behavior
            
        Raises:
            TypeError: If object types don't match expectations
            KeyError: If referenced keys don't exist in the object
            ValueError: If strategy application fails
            Exception: For other unexpected errors during extraction
        """
        try:
            # Use default strategy if none provided
            strategy = strategy or DefaultStrategy()
            
            # Validate input object type
            if not isinstance(obj, dict):
                raise TypeError(f"Expected dict for extraction but got {type(obj)}")
            
            # Collect values first to avoid partial updates
            values_to_store = self._collect_values_to_store(obj, json_paths, used_keys, tracking_context, strategy)
            
            # Store all collected values
            self._store_collected_values(values_to_store, used_keys, group_key)
                
        except TypeError as e:
            self.logger.log_error(f"Type error while extracting values: {str(e)}")
            raise
        except KeyError as e:
            self.logger.log_error(f"Key error while extracting values: {str(e)}")
            raise
        except ValueError as e:
            self.logger.log_error(f"Value error while applying strategy: {str(e)}")
            raise
        except Exception as e:
            self.logger.log_error(f"Error while extracting and storing values: {str(e)}")
            raise

    def _collect_values_to_store(self, 
                            obj: Dict[str, Any], 
                            json_paths: Dict[str, str],
                            used_keys: Set[str],
                            tracking_context: Any,
                            strategy: ExtractionStrategy) -> Dict[str, Any]:
        """
        Collect values to store based on JSON paths and strategy.
        
        This method applies the extraction strategy to determine which values
        should be collected and stored based on the JSON paths and object content.
        
        Args:
            obj: Object to extract values from
            json_paths: Mapping of keys to JSON paths
            used_keys: Set of keys already processed
            tracking_context: Strategy-specific tracking context
            strategy: Strategy object controlling extraction behavior
            
        Returns:
            Dict[str, Any]: Dictionary of collected values to store
            
        Raises:
            ValueError: If field name extraction fails
            KeyError: If a required field doesn't exist in the object
            Exception: For other unexpected errors during collection
        """
        values_to_store: Dict[str, Any] = {}
        
        try:
            for sub_key, sub_path in json_paths.items():
                # Skip already processed keys
                if sub_key in used_keys:
                    continue

                # Extract field name from path and validate
                field_name = self._get_field_name_from_path(sub_path)
                if not field_name:
                    self.logger.log_debug(f"Skipping empty field name from path '{sub_path}'")
                    continue
                
                # Skip if field doesn't exist in object
                if field_name not in obj:
                    self.logger.log_debug(f"Field '{field_name}' not found in object, skipping")
                    continue
                    
                value = obj[field_name]
                
                # Apply strategy to determine if we should include this value
                if not strategy.should_include_value(value, tracking_context):
                    self.logger.log_debug(f"Strategy excluded value for field '{field_name}'")
                    continue
                    
                # Update tracking for this value
                strategy.update_tracking(value, tracking_context)
                
                # Store the value for this key
                values_to_store[sub_key] = value
            
            return values_to_store
            
        except Exception as e:
            self.logger.log_error(f"Error collecting values to store: {str(e)}")
            raise

