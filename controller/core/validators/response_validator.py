import importlib.util
import os
from pydantic import ValidationError, BaseModel
from manager.logger_manager import LoggerManager
from typing import Optional, Type


class SchemaValidator:
    """
    Validates API responses against dynamically loaded Pydantic models.
    """

    def __init__(self, enforce_class_match: bool = False) -> None:
        """
        Initialize SchemaValidator with optional class name enforcement.

        Args:
            enforce_class_match (bool): Whether to enforce class name matching.
        """
        self.enforce_class_match: bool = enforce_class_match
        self.logger: LoggerManager = LoggerManager(self.__class__.__name__)

    def load_model_from_file(self, model_file_path: str, model_class_name: str) -> Optional[Type[BaseModel]]:
        """
        Dynamically loads a Pydantic model from a Python file.

        Args:
            model_file_path (str): Path to the .py file containing the model.
            model_class_name (str): The name of the Pydantic model class to use.

        Returns:
            Optional[Type[BaseModel]]: The loaded model class, or None if failed.
        """
        if not os.path.exists(model_file_path):
            self.logger.log_error(f"Model file '{model_file_path}' not found.")
            return None

        try:
            module_name = os.path.splitext(os.path.basename(model_file_path))[0]
            spec = importlib.util.spec_from_file_location(module_name, model_file_path)
            if spec is None or spec.loader is None:
                self.logger.log_error(f"Failed to create module spec for '{model_file_path}'")
                return None
                
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # First, try to get the exact class name requested
            if hasattr(module, model_class_name):
                model_class = getattr(module, model_class_name)
                if isinstance(model_class, type) and issubclass(model_class, BaseModel):
                    self.logger.log_info(f"✅ Found exact model class: {model_class_name}")
                    return model_class
                else:
                    self.logger.log_error(f"Class '{model_class_name}' is not a Pydantic BaseModel")
                    return None

            # If enforce_class_match is True and exact class not found, return None
            if self.enforce_class_match:
                self.logger.log_error(f"Class '{model_class_name}' not found in '{model_file_path}' and enforce_class_match is True.")
                return None

            # Otherwise, find any Pydantic BaseModel in the module
            self.logger.log_warning(f"Class '{model_class_name}' not found, searching for any Pydantic model...")
            
            for attr_name in dir(module):
                if not attr_name.startswith('_'):  # Skip private attributes
                    obj = getattr(module, attr_name)
                    if (isinstance(obj, type) and 
                        issubclass(obj, BaseModel) and 
                        obj is not BaseModel):  # Don't return BaseModel itself
                        self.logger.log_info(f"✅ Found Pydantic model: {attr_name}")
                        return obj

            self.logger.log_error(f"No valid Pydantic BaseModel found in '{model_file_path}'.")
            return None
            
        except Exception as e:
            self.logger.log_error(f"Error loading model from file '{model_file_path}': {e}")
            return None

    def validate_schema(self, response_data: dict, model_file_path: str, model_class_name: str) -> bool:
        """
        Validates the API response against a dynamically loaded Pydantic model.

        Args:
            response_data (dict): The API response.
            model_file_path (str): The Python file containing the model.
            model_class_name (str): The Pydantic model class name.

        Returns:
            bool: True if valid, False otherwise.
        """
        if not isinstance(response_data, dict):
            self.logger.log_error(f"Response data must be a dictionary, got {type(response_data)}")
            return False
            
        schema_model = self.load_model_from_file(model_file_path, model_class_name)
        if not schema_model:
            return False

        try:
            # Log the model being used for debugging
            self.logger.log_info(f"🔄 Validating response with model: {schema_model.__name__}")
            
            # Create instance of the model with the response data
            validated_instance = schema_model(**response_data)
            
            self.logger.log_info(f"✅ Schema validation successful for {schema_model.__name__}")
            return True
            
        except ValidationError as e:
            self.logger.log_error(f"❌ Schema validation failed for {schema_model.__name__}:")
            self.logger.log_error(f"Validation errors: {e}")
            return False
        except TypeError as e:
            self.logger.log_error(f"❌ TypeError during model instantiation: {e}")
            self.logger.log_error(f"Model: {schema_model.__name__}")
            return False
        except Exception as e:
            self.logger.log_error(f"❌ Unexpected error during validation: {e}")
            return False

    def validate_and_return_model(self, response_data: dict, model_file_path: str, model_class_name: str) -> Optional[BaseModel]:
        """
        Validates the API response and returns the validated model instance.

        Args:
            response_data (dict): The API response.
            model_file_path (str): The Python file containing the model.
            model_class_name (str): The Pydantic model class name.

        Returns:
            Optional[BaseModel]: Validated model instance or None if validation fails.
        """
        if not isinstance(response_data, dict):
            self.logger.log_error(f"Response data must be a dictionary, got {type(response_data)}")
            return None
            
        schema_model = self.load_model_from_file(model_file_path, model_class_name)
        if not schema_model:
            return None

        try:
            validated_instance = schema_model(**response_data)
            self.logger.log_info(f"✅ Schema validation and model creation successful for {schema_model.__name__}")
            return validated_instance
            
        except ValidationError as e:
            self.logger.log_error(f"❌ Schema validation failed: {e}")
            return None
        except Exception as e:
            self.logger.log_error(f"❌ Error creating model instance: {e}")
            return None
