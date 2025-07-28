import csv
import os
from utils.global_store import LocalStore, GlobalStore
from manager.logger_manager import LoggerManager
from constants.framework_constants.all_configs import LocalConfigKey, GlobalConfigKey


# Constants separated for better readability
class ValidationConstants:
    # Default summary values
    DEFAULT_SUMMARY = {
        "totalCases": 0,
        "totalPassed": 0,
        "failedCases": 0,
        "passPercentage": 0.0,
    }
    
    # Local and Global Config Keys
    class Store:
        SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value
        CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value
        SCENARIO_TEST_RESULTS = LocalConfigKey.SCENARIO_TEST_RESULTS.value
        FINAL_TEST_RESULTS_KEY = GlobalConfigKey.FINAL_TEST_RESULTS_KEY.value
    
    # CSV related constants
    class CSV:
        READ_ROW_FIELD = 'ReadRow'
        READ_ROW_ENABLED = 'yes'
        FILE_ENCODING = 'utf8'


class LegacyAPIResponseValidator:
    """
    Validates API responses against predefined validation rules from CSV files.
    
    This class handles loading validation rules, executing validations,
    and generating validation summaries for both scenario-specific and overall test results.
    """
    
    def __init__(self, validation_obj, api_name):
        """
        Initialize the validator with validation object and API name.
        
        Args:
            validation_obj: Object that performs the actual validation operations
            api_name (str): Name of the API being validated
        """
        try:
            self.validation_obj = validation_obj
            self.api_name = api_name
            self.local_store = LocalStore()
            self.global_store = GlobalStore()
            self.logger = LoggerManager(self.__class__.__name__)
            self.custom_input_validation = None
            # Get required paths and settings from the store
            self.scenario_path = self.local_store.get_value(ValidationConstants.Store.SCENARIO_PATH)
            self.current_channel = self.local_store.get_value(ValidationConstants.Store.CURRENT_CHANNEL)
            
            if not self.scenario_path:
                self.logger.log_error("No scenario path found in local store")
            if not self.current_channel:
                self.logger.log_error("No current channel found in local store")
                
            self.logger.log_info(f"Initialized validator for API: {api_name}, Channel: {self.current_channel}")
            
        except Exception as e:
            self.logger.log_error(f"Error initializing LegacyAPIResponseValidator: {str(e)}")
            # Still initialize the basic properties to avoid attribute errors
            self.validation_obj = validation_obj
            self.api_name = api_name
            self.local_store = LocalStore()
            self.global_store = GlobalStore()
            self.logger = LoggerManager(self.__class__.__name__)
            self.scenario_path = None
            self.current_channel = None

    def load_csv_file(self, filename: str) -> dict:
        """
        Load validation rules from a CSV file, filtering only enabled rows.
        
        Args:
            filename (str): Path to the CSV file containing validation rules
            
        Returns:
            dict: Dictionary of validation rules indexed by row number,
                  or None if no enabled rows found
        """
        if not filename or not os.path.exists(filename):
            self.logger.log_error(f"CSV file not found: {filename}")
            return None
            
        try:
            self.logger.log_info(f"Loading validation rules from: {filename}")
            
            # Dictionary to store rows that have 'ReadRow' set to 'yes'
            search_data = {}
            index = 1
            
            # Open and read CSV file
            with open(filename, mode='r', encoding=ValidationConstants.CSV.FILE_ENCODING) as file:
                csv_file = csv.DictReader(file)
                
                # Process each row in the CSV
                for data in csv_file:
                    # Check if this row should be included in validation
                    if data.get(ValidationConstants.CSV.READ_ROW_FIELD, '').rstrip().lower() == ValidationConstants.CSV.READ_ROW_ENABLED:
                        search_data[index] = data
                        self.logger.log_debug(f"Added validation rule at row {index}")
                    index += 1
                    
            # Check if any enabled rows were found
            if search_data:
                self.logger.log_info(f"Loaded {len(search_data)} validation rules")
                return search_data
            else:
                self.logger.log_error("No enabled validation rules found in CSV file")
                return None
                
        except csv.Error as e:
            self.logger.log_error(f"CSV parsing error for file {filename}: {str(e)}")
            return None
        except UnicodeDecodeError as e:
            self.logger.log_error(f"Unicode decode error for file {filename}: {str(e)}")
            return None
        except Exception as e:
            self.logger.log_error(f"Error loading CSV file {filename}: {str(e)}")
            return None

    def calculate_validation_summary(self, validated_values):
        """
        Calculates validation statistics based on validation results.
        
        Args:
            validated_values (dict): Dictionary containing validation results
            
        Returns:
            dict: Summary containing total cases, passed cases, failed cases, and pass percentage
        """
        if not validated_values:
            self.logger.log_error("No validation values provided for summary calculation")
            return ValidationConstants.DEFAULT_SUMMARY.copy()
            
        try:
            self.logger.log_debug("Calculating validation summary")
            
            # Initialize counters
            total_cases = len(validated_values)
            failed_cases = 0
            structured_values = []

            # Extract validation results into a structured format for counting
            for main_key in validated_values:
                sub_values = [validated_values[main_key][sub_key] for sub_key in validated_values[main_key]]
                structured_values.append(sub_values)
                self.logger.log_debug(f"Processed validation group: {main_key} with {len(sub_values)} values")

            # Count failed validation cases
            for items in structured_values:
                if items:  # If there are validation items to check
                    if False in items or None in items:
                        failed_cases += 1
                        self.logger.log_debug(f"Found failed validation in group")
                else:
                    # If no validation items, don't count this case
                    total_cases -= 1
                    self.logger.log_debug("Skipped empty validation group")

            # Calculate statistics
            passed_cases = total_cases - failed_cases
            
            # Calculate pass percentage, handling division by zero
            pass_percentage = 0.0
            if total_cases > 0:
                pass_percentage = (passed_cases / total_cases) * 100

            # Create and return summary dictionary
            summary = {
                "totalCases": total_cases,
                "totalPassed": passed_cases,
                "failedCases": failed_cases,
                "passPercentage": pass_percentage,
            }
            
            self.logger.log_info(f"Validation summary: {summary}")
            return summary
            
        except Exception as e:
            self.logger.log_error(f"Error calculating validation summary: {str(e)}")
            # Return default values in case of error
            return ValidationConstants.DEFAULT_SUMMARY.copy()

    def validate_responses(self, response, api_name):
        """
        Validates API response against rules defined in CSV files.
        
        Loads validation rules from a CSV file, validates the response data,
        and updates both scenario-specific and overall test results.
        
        Args:
            response: The API response data to validate
            api_name (str): Name of the API being validated
            
        Returns:
            bool/list: Validation result list or True if no validation rules found
        """
        if not response:
            self.logger.log_error("No response data provided for validation")
            return False
            
        if not api_name:
            self.logger.log_error("No API name provided for validation")
            return False
            
        try:
            self.logger.log_info(f"Starting validation for API: {api_name}")
            
            # Construct path to validation rules file
            if self.local_store.get_value(LocalConfigKey.CUSTOM_INPUT_DATA.value):
                self.custom_input_validation:str = self.local_store.get_value(LocalConfigKey.CUSTOM_INPUT_DATA.value).get(api_name,{}).get(LocalConfigKey.CUSTOM_API_IDX.value,{}).get("validation_file",None)
            file_path = os.path.join(self.scenario_path, "validations", self.current_channel, self.custom_input_validation if self.custom_input_validation else self.api_name + ".csv")
            self.logger.log_debug(f"Looking for validation rules at: {file_path}")
            
            # If validation file doesn't exist, skip validation
            if not os.path.exists(file_path):
                self.logger.log_info(f"No validation file found for {api_name}, skipping validation")
                return True
                
            # Load validation rules from CSV
            validation_rules = self.load_csv_file(file_path)
            if not validation_rules:
                self.logger.log_error(f"No valid validation rules found for {api_name}, skipping validation")
                return True
                
            # Extract and validate field values using the validation object
            self.logger.log_debug(f"Extracting field values for validation")
            validated_results = self.validation_obj.getValidatedFieldValue(validation_rules, response, api_name)
            
            if not validated_results:
                self.logger.log_error("No validation results extracted")
                return False
                
            # Validate extracted values against expected values
            self.logger.log_debug(f"Validating extracted values")
            validated_list = self.validation_obj.validateValues(validated_results)
            
            # Create unique key for storing test results
            scenario_name:str = self.local_store.get_value("scenario_name")
            key = f"{scenario_name}_{self.local_store.get_value(ValidationConstants.Store.CURRENT_CHANNEL)}"
            self.logger.log_debug(f"Generated results key: {key}")

            # Calculate validation summary
            validation_summary = self.calculate_validation_summary(validated_results)
            
            # Update scenario-specific test results
            self.logger.log_debug("Updating scenario-specific test results")
            self._update_test_results(ValidationConstants.Store.SCENARIO_TEST_RESULTS, self.local_store, key, validation_summary)

            # Update overall test results
            self.logger.log_debug("Updating overall test results")
            self._update_test_results(ValidationConstants.Store.FINAL_TEST_RESULTS_KEY, self.global_store, key, validation_summary)

            self.logger.log_info(f"Validation completed for {api_name}")
            return validated_list
            
        except FileNotFoundError as e:
            self.logger.log_error(f"Validation file not found: {str(e)}")
            return False
        except Exception as e:
            self.logger.log_error(f"Error validating response: {str(e)}")
            return False
    
    def _update_test_results(self, store_key, store, result_key, validation_summary):
        """
        Helper method to update test results in the specified store.
        
        Args:
            store_key (str): The key to access the results in the store
            store: The store to update (local or global)
            result_key (str): The unique key for this test result
            validation_summary (dict): The validation summary to store
        """
        results = store.get_value(store_key) or {}
        if result_key in results:
            # Combine existing and current validation summaries
            previous_summary = results[result_key]
            validation_summary = self.combine_summaries(previous_summary, validation_summary)
        results[result_key] = validation_summary
        store.set_value(store_key, results)

    def combine_summaries(self, previous_summary: dict, current_summary: dict) -> dict:
        """
        Combines two validation summaries by adding their values.

        Args:
            previous_summary (dict): The previous validation summary.
            current_summary (dict): The current validation summary.

        Returns:
            dict: The combined validation summary.
        """
        try:
            combined_summary = {
                "totalCases": previous_summary.get("totalCases", 0) + current_summary.get("totalCases", 0),
                "totalPassed": previous_summary.get("totalPassed", 0) + current_summary.get("totalPassed", 0),
                "failedCases": previous_summary.get("failedCases", 0) + current_summary.get("failedCases", 0),
                "passPercentage": 0.0,  # Recalculate pass percentage below
            }
            
            # Recalculate pass percentage
            if combined_summary["totalCases"] > 0:
                combined_summary["passPercentage"] = (combined_summary["totalPassed"] / combined_summary["totalCases"]) * 100
                
            return combined_summary
        except Exception as e:
            self.logger.log_error(f"Error combining summaries: {str(e)}")
            return current_summary