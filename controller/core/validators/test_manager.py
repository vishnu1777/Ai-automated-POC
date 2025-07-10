from typing import Any
from utils.global_store import GlobalStore, LocalStore
from validators.legacy_test_validator.legacy_response_validator import LegacyAPIResponseValidator
from validators.response_validator import SchemaValidator
from utils.legacy_util_functions.legacy_validation_checker import genericValidations
from validators.sort_manager import SortManager
from manager.logger_manager import LoggerManager
from constants.framework_constants.all_configs import GlobalConfigKey,LocalConfigKey,FeatureConfigKeys
import os
import traceback
from constants.framework_constants.test_manager_const import (
    LegacyValidatorConfig,
    SchemaValidatorConfig,
    SortManagerConfig
)

class EnumConstants:
    # Global Config Keys
    ENV_DATA = GlobalConfigKey.ENV_DATA.value

    # Feature Config Keys
    LEGACY_TEST_ENABLED = FeatureConfigKeys.LEGACY_TEST_ENABLED.value
    ENABLE_SCHEMA = FeatureConfigKeys.ENABLE_SCHEMA.value
    SORT_FUNCTION_KEY = FeatureConfigKeys.SORT_FUNCTION_KEY.value

    # Local Config Keys
    CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value

    # Legacy Validator Config
    LEGACY_CLASS_NAME = LegacyValidatorConfig.CLASS_NAME.value
    LEGACY_METHOD_VALIDATE = LegacyValidatorConfig.METHOD_VALIDATE.value

    # Sort Manager Config
    SORT_PREFIX = SortManagerConfig.PREFIX.value
    SORT_CLASS_NAME = SortManagerConfig.CLASS_NAME.value
    SORT_METHOD_SORT = SortManagerConfig.METHOD_SORT.value

    # Schema Validator Config
    SCHEMA_CLASS_NAME = SchemaValidatorConfig.CLASS_NAME.value
    SCHEMA_METHOD_VALIDATE = SchemaValidatorConfig.METHOD_VALIDATE.value
    SCHEMA_FILE_EXTENSION = SchemaValidatorConfig.FILE_EXTENSION.value

class TestAPIValidation:
    def __init__(self, orchestrator: Any, schema_path: str) -> None:
        self.orchestrator = orchestrator
        self.global_store = GlobalStore()
        self.schema_path = schema_path
        self.local_store = LocalStore()
        self.validation_obj = genericValidations()
        self.logger = LoggerManager(self.__class__.__name__)
    
    def run_legacy_validation(self, response: dict, api_name: str) -> None:
        """Perform legacy validation using LegacyAPIResponseValidator."""
        try:
            if self.global_store.get_value(EnumConstants.ENV_DATA).get(EnumConstants.LEGACY_TEST_ENABLED):
                self.orchestrator.register_class(LegacyAPIResponseValidator(self.validation_obj, api_name))
                self.orchestrator.execute_method(
                    EnumConstants.LEGACY_CLASS_NAME, EnumConstants.LEGACY_METHOD_VALIDATE, response, api_name
                )
        except Exception as e:
            self.logger.log_error(f"Legacy validation failed for '{api_name}': {e}")
            self.logger.log_error(traceback.format_exc())
            raise

    def run_sort_test(self, response: dict, api_name: str) -> None:
        """Perform sorting validation for the API if configured."""
        try:
            sort_config = self.local_store.get_value(f"{EnumConstants.SORT_PREFIX}{api_name}")
            if not sort_config:
                self.logger.log_debug(f"Sort validation not enabled for API: '{api_name}'")
                return

            sort_function_name = sort_config.get(EnumConstants.SORT_FUNCTION_KEY)
            if not sort_function_name:
                self.logger.log_debug(f"No sort function defined for API: '{api_name}'")
                return

            self.orchestrator.register_class(SortManager())
            self.orchestrator.execute_method(
                EnumConstants.SORT_CLASS_NAME, EnumConstants.SORT_METHOD_SORT, response, api_name, sort_function_name.lower()
            )

        except KeyError as key_error:
            self.logger.log_error(f"Missing sort config key for API '{api_name}': {key_error}")
            self.logger.log_error(traceback.format_exc())
            raise

        except Exception as e:
            self.logger.log_error(f"Sort validation failed for API '{api_name}': {e}")
            self.logger.log_error(traceback.format_exc())
            raise RuntimeError(f"Sort validation encountered an error for API: {api_name}") from e
    
    def run_schema_validation(self, response: dict, api_name: str) -> None:
        """Validate the response schema using SchemaValidator."""
        try:
            if not self.global_store.get_value(EnumConstants.ENV_DATA).get(EnumConstants.ENABLE_SCHEMA):
                return

            schema_file_path = os.path.join(
                self.schema_path,
                self.local_store.get_value(EnumConstants.CURRENT_CHANNEL),
                f"{api_name}{EnumConstants.SCHEMA_FILE_EXTENSION}"
            )

            self.orchestrator.register_class(SchemaValidator())
            self.orchestrator.execute_method(
                EnumConstants.SCHEMA_CLASS_NAME, EnumConstants.SCHEMA_METHOD_VALIDATE, response, schema_file_path, api_name.upper()
            )

        except Exception as e:
            self.logger.log_error(f"Schema validation failed for '{api_name}': {e}")
            self.logger.log_error(traceback.format_exc())
            raise

    def test(self, response: dict, api_name: str) -> None:
        """
        Perform legacy, sort, and schema validation for an API.

        Args:
            response (dict): API response.
            api_name (str): API identifier.
        """
        try:
            self.run_sort_test(response, api_name)
            self.run_legacy_validation(response, api_name)
            self.run_schema_validation(response, api_name)
        except Exception as e:
            self.logger.log_error(f"Error during validation for API '{api_name}': {e}")
            self.logger.log_error(traceback.format_exc())
            raise RuntimeError(f"API validation failed for '{api_name}'") from e
