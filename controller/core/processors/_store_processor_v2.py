from processors._base_action_handler import OperationHandler
from typing import Dict, Any, List, Optional, Set, Tuple, Union, Callable
from utils import error_handling
from processors.common._base_process_handler import BaseOperationUtil
from constants.framework_constants.dependency_manager_enums import ConfigKey

"""
***************************************
IMP - Handle store logic now storing entire Dict - make it to store individual values
"""
class EnumConstants:
    LOCATION = ConfigKey.LOCATION.value
    JSON_PATHS = ConfigKey.JSON_PATHS.value
class StoreOperationHandlerV2(OperationHandler, BaseOperationUtil):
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
            self.process_extraction_data(response,extraction_map,request_name)
        except Exception as e:
            error_handling.set_status_failed(response)
            self.logger.log_error(f"Error processing store operation for {request_name}: {str(e)}")
            raise
    
    def process_extraction_data(self,response: Dict[str, Any], 
                                extraction_map: Dict[str, Any], 
                                request_name: str) -> None:
        """
        Extracts and stores values from the response based on the extraction map.
        
        Args:
            response (Dict[str, Any]): The API response data.
            extraction_map (Dict[str, Any]): The configuration for extraction.
            request_name (str): The name of the api being processed.
        
        Raises:
            Exception: If any error occurs during extraction or storage.
        """
        try:
            if not extraction_map:
                self.logger.log_error("Empty extraction configuration provided")
                return
            
            self.logger.log_debug(f"Processing extraction config with {len(extraction_map)} keys")
            
            for target_key, config in extraction_map.items():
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
                        self.logger.log_debug(f"Extracting values for key '{target_key}")
                        self.extract_and_store_values(
                            response=response,
                            group_key=target_key,
                            json_paths=json_paths,
                            request_name=request_name
                        )
                        
                except KeyError as missing_key_error:
                    error_handling.set_status_failed(response)
                    self.logger.log_error(
                        f"Missing required configuration key for target '{target_key}' in request '{request_name}': {str(missing_key_error)}"
                    )
                except ValueError as invalid_value_error:
                    error_handling.set_status_failed(response)
                    self.logger.log_error(
                        f"Invalid configuration value for target '{target_key}' in request '{request_name}': {str(invalid_value_error)}"
                    )
                except Exception as unexpected_error:
                    error_handling.set_status_failed(response)
                    self.logger.log_error(
                        f"Unexpected error while processing target key '{target_key}' for request '{request_name}': {str(unexpected_error)}"
                    )
        
        except Exception as extraction_processing_error:
            self.logger.log_error(
                f"Critical error during extraction data processing for request '{request_name}': {str(extraction_processing_error)}"
            )
            raise


    def extract_and_store_values(
        self,
        response: Dict[str, Any],
        group_key: str,
        json_paths: Union[Dict[str, Any], List[str]],
        request_name: str,
    ) -> None:
        """
        Extract values from response using JSON paths and store them in the local store.
        
        This method iterates through the provided JSON path mappings, extracts values
        from the API response using JSONPath expressions, and stores the extracted
        values in the local store with keys formatted as 'group_key.store_key'.
        
        Args:
            response (Dict[str, Any]): The complete API response data to extract values from
            group_key (str): The group identifier used as a prefix for stored keys
            json_paths (Union[Dict[str, Any], List[str]]): Mapping of store keys to JSON path expressions
            request_name (str): The name of the API request being processed (used for logging)
            
        Returns:
            None
            
        Raises:
            KeyError: When required keys are missing from json_paths configuration
            ValueError: When JSON path expressions are invalid or malformed
            Exception: For unexpected errors during value extraction or storage
            
        Example:
            json_paths = {"user_id": "$.data.user.id", "username": "$.data.user.name"}
            group_key = "authentication"
            # Results in stored keys: "authentication.user_id", "authentication.username"
        """
        if not json_paths:
            self.logger.log_warning(f"Empty JSON paths provided for group '{group_key}' in request '{request_name}'")
            return
            
        if not isinstance(json_paths, dict):
            self.logger.log_error(f"Invalid json_paths type for group '{group_key}': expected dict, got {type(json_paths)}")
            return
            
        self.logger.log_debug(f"Processing {len(json_paths)} JSON path extractions for group '{group_key}'")
        
        try:
            for storage_key, json_path_expression in json_paths.items():
                if not storage_key or not json_path_expression:
                    self.logger.log_warning(
                        f"Skipping empty storage key or JSON path for group '{group_key}' in request '{request_name}'"
                    )
                    continue
                    
                try:
                    extracted_data = self.jp_parser.parse_expression(data=response, expression=json_path_expression)
                    extracted_value = extracted_data.get("values_only",None)
                    if extracted_value is None or (isinstance(extracted_value, (list, dict, str)) and not extracted_value):
                        self.logger.log_warning(
                            f"No value found for JSON path '{json_path_expression}' (key: '{storage_key}') "
                            f"in response for request '{request_name}'"
                        )
                        continue
                        
                    # Construct the full storage key with group prefix
                    full_storage_key = f"{group_key}.{storage_key}"
                    
                    self.logger.log_debug(
                        f"Successfully extracted value for group '{group_key}', key '{storage_key}': {extracted_value[0]}"
                    )
                    
                    # Store the extracted value in local store
                    self.local_store.set_value(full_storage_key, extracted_value[0])
                    
                    self.logger.log_debug(f"Stored value under key '{full_storage_key}' in local store")
                    
                except Exception as path_extraction_error:
                    self.logger.log_error(
                        f"Failed to extract value using JSON path '{json_path_expression}' for key '{storage_key}' "
                        f"in group '{group_key}' for request '{request_name}': {str(path_extraction_error)}"
                    )
                    # Continue processing other paths even if one fails
                    continue
                    
        except KeyError as missing_path_key_error:
            self.logger.log_error(
                f"Missing required key in JSON paths configuration for group '{group_key}' "
                f"in request '{request_name}': {str(missing_path_key_error)}"
            )
        except ValueError as invalid_path_value_error:
            self.logger.log_error(
                f"Invalid JSON path value in configuration for group '{group_key}' "
                f"in request '{request_name}': {str(invalid_path_value_error)}"
            )
        except Exception as unexpected_extraction_error:
            self.logger.log_error(
                f"Unexpected error during value extraction and storage for group '{group_key}' "
                f"in request '{request_name}': {str(unexpected_extraction_error)}"
            )
            raise
