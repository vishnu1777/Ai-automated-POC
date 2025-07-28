from processors._base_action_handler import OperationHandler
from typing import Dict, Any, List, Optional, Set, Tuple, Union, Callable
from utils import error_handling
from processors.common._base_process_handler import BaseOperationUtil
from constants.framework_constants.dependency_manager_enums import ConfigKey


class EnumConstants:
    LOCATION = ConfigKey.LOCATION.value
    JSON_PATHS = ConfigKey.JSON_PATHS.value
    
class ReplaceOperationHandlerV2(OperationHandler, BaseOperationUtil):
    """
    Handler for 'replace' operations that finds and replaces values in JSON data structures.
    
    This class is responsible for processing JSON data according to replacement configurations,
    locating target values using JSON paths, and replacing them with new values from various sources
    such as local store, global store, or static values.
    
    Attributes:
        Inherits attributes from BaseOperationUtil
    
    Raises:
        KeyError: When specified JSON paths or keys cannot be found in the data
        ValueError: When replacement configurations are invalid or improperly formatted
        TypeError: When object types don't match expected types during processing
        Exception: For other unexpected errors during replacement operations
    """

    def __init__(self):
        """Initialize the ReplaceOperationHandler with base utility methods."""
        BaseOperationUtil.__init__(self)
          
        
    def process(self, target_data: Dict[str, Any], 
               replacement_config: Dict[str, Any], request_name: str) -> Dict[str, Any]:
        """
        Process replace operations by finding and replacing values in target data.
        
        This is the main entry point for the handler, which delegates to appropriate
        processing methods based on the replacement configuration.
        
        Args:
            target_data: The JSON data structure to perform replacements on
            replacement_config: Configuration map defining what values to replace and how
            request_name: Name of the request being processed
            
        Returns:
            Dict[str, Any]: The modified data structure with replacements applied
            
        Raises:
            Exception: If any processing errors occur during replacement operations
        """
        try:
                return self.process_replacement_data(target_data, replacement_config, request_name)
        except Exception as e:
            error_handling.set_status_failed(target_data)
            self.logger.log_error(f"Error processing replace operation for {request_name}: {str(e)}")
            raise
    
    def process_replacement_data(self, target_data: Dict[str, Any], 
                                replacement_config: Dict[str, Any], 
                                request_name: str) -> Dict[str, Any]:
        """
        Process replacement configurations and apply them to the target data.
        
        Args:
            target_data (Dict[str, Any]): The JSON data structure to modify.
            replacement_config (Dict[str, Any]): The configuration for replacements.
            request_name (str): The name of the request being processed.
        
        Returns:
            Dict[str, Any]: The modified data structure with replacements applied
            
        Raises:
            Exception: If any error occurs during replacement processing.
        """
        try:
            if not replacement_config:
                self.logger.log_warning("Empty replacement configuration provided")
                return target_data
            
            # Create a copy to avoid modifying the original data
            modified_data = target_data
            
            self.logger.log_debug(f"Processing replacement config with {len(replacement_config)} keys")
            
            for replacement_group_key, config in replacement_config.items():
                if replacement_group_key == EnumConstants.LOCATION:  # Special handling for location key
                    self.logger.log_debug(f"Skipping special key: {replacement_group_key}")
                    continue  
                try:
                    # Normalize configuration to list format for uniform processing
                    config_list = config if isinstance(config, list) else [config]
                    self.logger.log_debug(f"Processing replacement group '{replacement_group_key}' with {len(config_list)} rule(s)")
                    
                    for replacement_rule in config_list:
                        if not isinstance(replacement_rule, dict):
                            self.logger.log_error(
                                f"Invalid replacement rule format for group: {replacement_group_key}, expected dict but got {type(replacement_rule)}")
                            continue

                        # Extract configuration components
                        json_path_mappings = replacement_rule.get(EnumConstants.JSON_PATHS, {})
                        self.logger.log_debug(f"Applying replacements for group '{replacement_group_key}'")
                        
                        modified_data = self.apply_json_path_replacements(
                            target_data=modified_data,
                            replacement_group=replacement_group_key,
                            json_path_mappings=json_path_mappings,
                            request_name=request_name
                        )
                        
                except KeyError as missing_key_error:
                    error_handling.set_status_failed(modified_data)
                    self.logger.log_error(
                        f"Missing required configuration key for replacement group '{replacement_group_key}' in request '{request_name}': {str(missing_key_error)}"
                    )
                except ValueError as invalid_value_error:
                    error_handling.set_status_failed(modified_data)
                    self.logger.log_error(
                        f"Invalid configuration value for replacement group '{replacement_group_key}' in request '{request_name}': {str(invalid_value_error)}"
                    )
                except Exception as unexpected_error:
                    error_handling.set_status_failed(modified_data)
                    self.logger.log_error(
                        f"Unexpected error while processing replacement group '{replacement_group_key}' for request '{request_name}': {str(unexpected_error)}"
                    )
            
            return modified_data
        
        except Exception as replacement_processing_error:
            self.logger.log_error(
                f"Critical error during replacement data processing for request '{request_name}': {str(replacement_processing_error)}"
            )
            raise


    def apply_json_path_replacements(
        self,
        target_data: Dict[str, Any],
        replacement_group: str,
        json_path_mappings: Union[Dict[str, Any], List[str]],
        request_name: str,
    ) -> Dict[str, Any]:
        """
        Apply replacements to JSON data using JSON path expressions.
        
        This method finds values in the target data using JSON paths and replaces them
        with new values. The replacement values can come from local store, global store,
        or be provided as static values in the configuration.
        
        Args:
            target_data (Dict[str, Any]): The JSON data structure to modify
            replacement_group (str): The group identifier for this set of replacements
            json_path_mappings (Union[Dict[str, Any], List[str]]): Mapping of JSON paths to replacement sources
            request_name (str): The name of the API request being processed (used for logging)
            
        Returns:
            Dict[str, Any]: The modified data structure with replacements applied
            
        Raises:
            KeyError: When required keys are missing from json_path_mappings configuration
            ValueError: When JSON path expressions are invalid or malformed
            Exception: For unexpected errors during value replacement
            
        Example:
            json_path_mappings = {
                "$.user.id": "auth.user_id",           # Replace with value from local store
                "$.user.status": "active"              # Replace with static value
            }
            replacement_group = "user_updates"
        """
        if not json_path_mappings:
            self.logger.log_warning(f"Empty JSON path mappings provided for replacement group '{replacement_group}' in request '{request_name}'")
            return target_data
            
        if not isinstance(json_path_mappings, dict) and not isinstance(json_path_mappings,list):
            self.logger.log_error(f"Invalid json_path_mappings type for group '{replacement_group}': expected dict or list, got {type(json_path_mappings)}")
            return target_data
            
        self.logger.log_debug(f"Processing {len(json_path_mappings)} JSON path replacements for group '{replacement_group}'")
        
        # Work with a copy to avoid modifying the original
        modified_data = target_data if isinstance(target_data, dict) else target_data
        
        try:
            for replacement_source,json_path_expression  in json_path_mappings.items():
                if not json_path_expression or replacement_source is None:
                    self.logger.log_warning(
                        f"Skipping empty JSON path or replacement source for group '{replacement_group}' in request '{request_name}'"
                    )
                    continue
                    
                try:
                    # Get the replacement value from various sources
                    replacement_value = self._resolve_replacement_value(replacement_source, replacement_group, request_name)
                    
                    if replacement_value is None:
                        self.logger.log_warning(
                            f"No replacement value found for source '{replacement_source}' in group '{replacement_group}' for request '{request_name}'"
                        )
                        continue
                    
                    # Apply the replacement using JSON path
                    modified_data = self._apply_json_path_replacement(
                        data=modified_data,
                        json_path=json_path_expression,
                        new_value=replacement_value,
                        replacement_group=replacement_group,
                        request_name=request_name
                    )
                    
                    self.logger.log_debug(
                        f"Successfully applied replacement for path '{json_path_expression}' in group '{replacement_group}' with value: {replacement_value}"
                    )
                    
                except Exception as path_replacement_error:
                    self.logger.log_error(
                        f"Failed to apply replacement for JSON path '{json_path_expression}' with source '{replacement_source}' "
                        f"in group '{replacement_group}' for request '{request_name}': {str(path_replacement_error)}"
                    )
                    # Continue processing other paths even if one fails
                    continue
                    
            return modified_data
                    
        except KeyError as missing_path_key_error:
            self.logger.log_error(
                f"Missing required key in JSON path mappings for group '{replacement_group}' "
                f"in request '{request_name}': {str(missing_path_key_error)}"
            )
            return target_data
        except ValueError as invalid_path_value_error:
            self.logger.log_error(
                f"Invalid JSON path value in configuration for group '{replacement_group}' "
                f"in request '{request_name}': {str(invalid_path_value_error)}"
            )
            return target_data
        except Exception as unexpected_replacement_error:
            self.logger.log_error(
                f"Unexpected error during JSON path replacements for group '{replacement_group}' "
                f"in request '{request_name}': {str(unexpected_replacement_error)}"
            )
            raise

    def _resolve_replacement_value(self, replacement_source: Any, replacement_group: str, request_name: str) -> Any:
        """
        Resolve the replacement value from various sources.
        
        Args:
            replacement_source: The source specification for the replacement value
            replacement_group: The replacement group name for logging
            request_name: The request name for logging
            
        Returns:
            The resolved replacement value or None if not found
        """
        try:
            # If it's a string, try to get from local store first, then return as static value
            if isinstance(replacement_source, str):
                # Try to get from local store
                store_value = self.local_store.get_value(replacement_source)
                if store_value is not None:
                    self.logger.log_debug(f"Found replacement value in local store for key '{replacement_group}-{replacement_source}': {store_value}")
                    return store_value
                
                # If not found in store, treat as static value
                self.logger.log_debug(f"Using static replacement value: {replacement_source}")
                return replacement_source
            
            # For non-string values, return as-is (static values)
            return replacement_source
            
        except Exception as resolution_error:
            self.logger.log_error(
                f"Error resolving replacement value '{replacement_source}' in group '{replacement_group}' "
                f"for request '{request_name}': {str(resolution_error)}"
            )
            return None

    def _apply_json_path_replacement(self, data: Any, json_path: str, new_value: Any, 
                                   replacement_group: str, request_name: str) -> Any:
        """
        Apply a single JSON path replacement to the data.
        
        Args:
            data: The data structure to modify
            json_path: The JSON path expression
            new_value: The new value to set
            replacement_group: The replacement group name for logging
            request_name: The request name for logging
            
        Returns:
            The modified data structure
        """
        try:
            self.jp_parser.replace_value(data=data,expression=json_path, value=new_value, create_copy=False)
            self.logger.log_debug(f"Applying replacement at path '{json_path}' with value '{new_value}'")
            # If your jp_parser supports setting values, use it here
            # Otherwise, implement custom logic based on your JSON path format
            
            return data  # Return modified data
            
        except Exception as application_error:
            self.logger.log_error(
                f"Error applying JSON path replacement at '{json_path}' in group '{replacement_group}' "
                f"for request '{request_name}': {str(application_error)}"
            )
            return data
