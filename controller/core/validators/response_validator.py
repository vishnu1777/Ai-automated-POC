import importlib.util
import os
from pydantic import ValidationError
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

    def load_model_from_file(self, model_file_path: str, model_class_name: str) -> Optional[Type]:
        """
        Dynamically loads a Pydantic model from a Python file.

        Args:
            model_file_path (str): Path to the .py file containing the model.
            model_class_name (str): The name of the Pydantic model class to use.

        Returns:
            Optional[Type]: The loaded model class, or None if failed.
        """
        if not os.path.exists(model_file_path):
            self.logger.log_error(f"Model file '{model_file_path}' not found.")
            return None

        try:
            module_name = os.path.splitext(os.path.basename(model_file_path))[0]
            spec = importlib.util.spec_from_file_location(module_name, model_file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            if self.enforce_class_match and not hasattr(module, model_class_name):
                self.logger.log_warning(f"Class '{model_class_name}' not found in '{model_file_path}', but validation will proceed.")

            for attr in dir(module):
                obj = getattr(module, attr)
                if isinstance(obj, type) and hasattr(obj, "__annotations__"):
                    return obj

            self.logger.log_error(f"No valid Pydantic model found in '{model_file_path}'.")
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
        schema_model = self.load_model_from_file(model_file_path, model_class_name)
        if not schema_model:
            return False

        try:
            schema_model(**response_data)
            return True
        except ValidationError as e:
            self.logger.log_error(f"Schema validation failed:\n{e}")
            return False
