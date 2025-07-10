from typing import Dict, Any, Type, get_type_hints, List, get_origin, get_args
from typing import TypeVar, cast, TypedDict, Union
from manager.logger_manager import LoggerManager

# Define a generic type variable for TypedDict
T = TypeVar('T')

class ResponseFilter:
    """
    A utility class for filtering data structures according to schema definitions.
    
    This class provides methods to extract and filter data based on type annotations,
    typically used for processing API responses or Kafka messages.
    Supports nested TypedDict structures for deep filtering.
    """
    
    def __init__(self):
        """
        Initialize the ResponseFilter with a logger.
        """
        self.logger = LoggerManager(self.__class__.__name__)
        
    def filter_by_schema(self, raw_data: Dict[str, Any], schema_cls: Type[T]) -> T:
        """
        Filter the raw data based on the provided schema class's type hints.
        
        Extracts only the fields from raw_data that are defined in the schema class,
        preserving nested structures defined in TypedDict hierarchies.
        
        Args:
            raw_data (Dict[str, Any]): The data to be filtered
            schema_cls (Type[T]): A TypedDict class defining the expected schema
            
        Returns:
            T: A dictionary containing only the fields present in the schema,
            preserving nested structure and matching the schema_cls type
        """
        if not raw_data:
            self.logger.log_debug("Empty raw data provided for filtering")
            try:
                # Attempt to create an empty instance
                return schema_cls()
            except (TypeError, ValueError) as e:
                self.logger.log_debug(f"Failed to create empty schema instance: {e}")
                return cast(T, {})
            
        try:
            filtered_data = self._filter_data_by_schema(raw_data, schema_cls)
            
            # Log information about the filtering process
            schema_hints = get_type_hints(schema_cls)
            missing_keys = [key for key in schema_hints.keys() if key not in raw_data]
            if missing_keys:
                self.logger.log_debug(f"Missing keys in raw data: {missing_keys}")
                
            self.logger.log_info(f"Successfully filtered data with {len(filtered_data)} matching fields")
            return cast(T, filtered_data)
            
        except TypeError as e:
            self.logger.log_error(f"Type error during schema filtering: {e}")
            return schema_cls()
        except KeyError as e:
            self.logger.log_error(f"Key error during schema filtering: {e}")
            return schema_cls()
        except Exception as e:
            self.logger.log_error(f"Unexpected error filtering data by schema: {e}")
            try:
                return schema_cls()
            except Exception:
                return cast(T, {})
            
    def _filter_data_by_schema(self, data: Dict[str, Any], schema_cls: Type) -> Dict[str, Any]:
        """
        Helper method that performs the actual data filtering based on schema.
        
        Args:
            data (Dict[str, Any]): Data to filter
            schema_cls (Type): Schema class to filter by
            
        Returns:
            Dict[str, Any]: Filtered data
        """
        try:
            schema_hints = get_type_hints(schema_cls)
        except TypeError as e:
            self.logger.log_error(f"Failed to get type hints from schema class: {e}")
            return {}
            
        filtered_data = {}
        
        for key, type_hint in schema_hints.items():
            if key not in data:
                continue
            
            try:
                filtered_data[key] = self._process_field(data[key], type_hint)
            except Exception as e:
                self.logger.log_debug(f"Error processing field '{key}': {e}")
                # Skip this field if processing fails
                continue
            
        return filtered_data
    
    def _process_field(self, field_value: Any, type_hint: Type) -> Any:
        """
        Process a single field based on its type hint.
        
        Args:
            field_value (Any): The field value to process
            type_hint (Type): The type hint to process against
            
        Returns:
            Any: Processed field value
        """
        try:
            # Handle None values
            if field_value is None:
                return None
                
            # Handle List[TypedDict] case
            if get_origin(type_hint) is list:
                return self._process_list_field(field_value, type_hint)
                
            # Handle nested TypedDict case
            elif hasattr(type_hint, "__annotations__") and isinstance(field_value, dict):
                return self._filter_data_by_schema(field_value, type_hint)
                
            # Regular field, return as is
            return field_value
            
        except Exception as e:
            self.logger.log_debug(f"Error in _process_field: {e}")
            # Return the original value if processing fails
            return field_value
    
    def _process_list_field(self, field_value: List, type_hint: Type) -> List:
        """
        Process a list field, handling lists of TypedDict items.
        
        Args:
            field_value (List): List value to process
            type_hint (Type): Type hint for the list
            
        Returns:
            List: Processed list
        """
        if not isinstance(field_value, list):
            self.logger.log_debug(f"Expected list but got {type(field_value).__name__}")
            return field_value
            
        try:
            list_item_type = get_args(type_hint)[0]
            
            # Check if the list item type is a TypedDict
            if hasattr(list_item_type, "__annotations__"):
                filtered_list = []
                for index, item in enumerate(field_value):
                    try:
                        if isinstance(item, dict):
                            filtered_item = self._filter_data_by_schema(item, list_item_type)
                            filtered_list.append(filtered_item)
                        else:
                            self.logger.log_debug(f"List item at index {index} is not a dict, skipping")
                    except Exception as item_error:
                        self.logger.log_debug(f"Error processing list item at index {index}: {item_error}")
                return filtered_list
            
            # Not a TypedDict list, return as is
            return field_value
            
        except (IndexError, AttributeError) as e:
            self.logger.log_debug(f"Error extracting list item type: {e}")
            return field_value
        except Exception as e:
            self.logger.log_debug(f"Unexpected error in _process_list_field: {e}")
            return field_value

    def process_kafka_message(
        self,
        kafka_messages: List[Dict[str, Any]],
        schema_cls: Type[T]
    ) -> T:
        """
        Process a list of Kafka messages to extract fields matching a schema class.
        
        Iterates through messages and returns the first one that can be successfully
        filtered by the schema. Supports nested TypedDict structures.
        
        Args:
            kafka_messages (List[Dict[str, Any]]): List of Kafka message dictionaries
            schema_cls (Type): Schema class with type annotations to filter by
            
        Returns:
            T: Filtered data matching the schema from the first valid message,
               or empty schema instance if no valid messages found
        """
        if not kafka_messages:
            self.logger.log_error("No Kafka messages available to process")
            try:
                return schema_cls()
            except Exception as e:
                self.logger.log_debug(f"Failed to create empty schema instance: {e}")
                return cast(T, {})

        try:
            required_keys = list(get_type_hints(schema_cls).keys())
            self.logger.log_info(f"Processing {len(kafka_messages)} Kafka messages against schema with keys: {required_keys}")

            return cast(T, self._find_all_valid_messages(kafka_messages, schema_cls, required_keys))
        except TypeError as e:
            self.logger.log_error(f"Type error in process_kafka_message: {e}")
            return schema_cls()
        except Exception as e:
            self.logger.log_error(f"Unexpected error in process_kafka_message: {e}")
            try:
                return schema_cls()
            except Exception:
                return cast(T, {})
        
    def _find_all_valid_messages(
        self, 
        messages: List[Dict[str, Any]], 
        schema_cls: Type, 
        required_keys: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Find all messages that contain all required keys.
        
        Args:
            messages (List[Dict[str, Any]]): Kafka messages to process
            schema_cls (Type): Schema to filter by
            required_keys (List[str]): Required keys to check for
            
        Returns:
            List[Dict[str, Any]]: List of valid filtered messages
        """
        valid_messages = []
        
        for index, message in enumerate(messages):
            if not isinstance(message, dict):
                self.logger.log_debug(f"Message {index} is not a dictionary, skipping")
                continue
                
            try:
                # Use our enhanced filter_by_schema method to handle nested structures
                filtered_data = self.filter_by_schema(message, schema_cls)
                
                # Check if we got all top-level required keys
                missing_keys = [key for key in required_keys if key not in filtered_data]
                if missing_keys:
                    self.logger.log_debug(f"Message {index} missing keys: {missing_keys}")
                    continue
                
                self.logger.log_info(f"Successfully processed Kafka message {index} with {len(filtered_data)} keys")
                valid_messages.append(filtered_data)
                
            except KeyError as ke:
                self.logger.log_error(f"Missing required key in Kafka message {index}: {ke}")
            except TypeError as te:
                self.logger.log_error(f"Type error processing Kafka message {index}: {te}")
            except Exception as e:
                self.logger.log_error(f"Error processing Kafka message {index}: {str(e)}")
        
        if not valid_messages:
            self.logger.log_error("No valid Kafka messages found with the given schema")
            return []
        
        return valid_messages
    
    def filter_by_expected_values(self, data: Type[T], expected_values: Dict[str, Any]) -> T:
        """
        Filters the input data by matching the expected values for specific fields.
        
        Args:
            data (T): The data to filter (could be a list or single dictionary/TyepdDict).
            expected_values (Dict[str, Any]): A dictionary with the expected field names and values to match.
        
        Returns:
            T: The filtered data (same type as input data).
        """
        try:
            if not expected_values:
                self.logger.log_debug("No expected values provided for filtering")
                return data
                
            filtered_data = []
            
            if isinstance(data, list):
                # If data is a list, filter each item in the list
                for index, item in enumerate(data):
                    try:
                        if isinstance(item, dict) and self._match_expected_values(item, expected_values):
                            self.logger.log_info(f"Matched item at index {index} with expected values")
                            return cast(T,item)
                    except Exception as e:
                        self.logger.log_debug(f"Error matching list item {index}: {e}")
            elif isinstance(data, dict):
                # If data is a single dictionary or TypedDict, match it directly
                if self._match_expected_values(data, expected_values):
                    self.logger.log_info(f"Matched item at index  with expected values")
                    return cast(T,data)
            else:
                # For unsupported types, raise an error
                raise ValueError(f"Unsupported data type for filtering: {type(data).__name__}")
            
            if not filtered_data:
                self.logger.log_debug("No matching items found after filtering by expected values")
                return cast(T, data.__class__() if hasattr(data, "__class__") else {})
                
            return cast(T, filtered_data)
            
        except ValueError as ve:
            self.logger.log_error(f"Value error in filter_by_expected_values: {ve}")
            raise
        except Exception as e:
            self.logger.log_error(f"Unexpected error in filter_by_expected_values: {e}")
            # Return the original data if filtering fails
            return data

    def _match_expected_values(self, item: Dict[str, Any], expected_values: Dict[str, Any]) -> bool:
        """
        Helper function to check if a dictionary or TypedDict matches the expected values.

        Args:
            item (Dict[str, Any]): A dictionary or TypedDict to match.
            expected_values (Dict[str, Any]): A dictionary of expected values to match against.
        
        Returns:
            bool: True if all expected values match, otherwise False.
        """
        try:
            for key, expected_value in expected_values.items():
                if key not in item:
                    return False
                    
                actual_value = item.get(key)
                if actual_value != expected_value:
                    return False
                    
            return True
            
        except Exception as e:
            self.logger.log_debug(f"Error matching expected values: {e}")
            return False