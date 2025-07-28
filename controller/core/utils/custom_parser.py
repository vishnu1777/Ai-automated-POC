import yaml
from collections import defaultdict
from typing import Dict, List, Tuple, Any, Optional, Union
from utils.file_utils import read_yaml_file
from manager.logger_manager import LoggerManager

class CustomYamlParser:
    """
    A dynamic YAML parser for API test configuration files.
    
    This class parses YAML files containing test configurations for multiple APIs
    and restructures the data into an indexed format for easy access and processing.
    
    Features:
    - Dynamic API discovery (adapts to any API names)
    - Indexed data structure for efficient access
    - Data normalization and typo correction
    - Comprehensive error handling and logging
    
    Example:
        parser = CustomYamlParser('config.yaml')
        structured_data, api_names = parser.parse()
        routes_config = parser.get_api_config('routes', 0)
    """
    
    def __init__(self, yaml_file_path: str, enable_logging: bool = True):
        """
        Initialize the CustomYamlParser.
        
        Args:
            yaml_file_path (str): Path to the YAML configuration file
            enable_logging (bool): Enable logging for debugging purposes
            
        Raises:
            FileNotFoundError: If the YAML file doesn't exist
            ValueError: If the file path is empty or None
        """
        if not yaml_file_path:
            raise ValueError("YAML file path cannot be empty or None")
            
        self.yaml_file_path = yaml_file_path
        self.enable_logging = enable_logging
        self.logger:LoggerManager = LoggerManager(self.__class__.__name__)
        self._structured_data: Dict[str, Dict[int, Dict[str, Any]]] = {}
        self._discovered_api_names: List[str] = []
        self.max_test_cases: int = 0  # Track maximum test cases across all APIs
        
        
    def parse(self) -> Tuple[Dict[str, Dict[int, Dict[str, Any]]], List[str]]:
        """
        Parse YAML file and create dynamic indexed dictionary structure.
        
        The method adapts to any API keys found in the YAML structure and creates
        an indexed mapping where each API has numbered test configurations.
        
        Returns:
            Tuple containing:
                - Dict: Structured data with API names as keys and indexed configs as values
                - List: Names of discovered APIs
                
        Raises:
            FileNotFoundError: If the YAML file doesn't exist
            yaml.YAMLError: If the YAML file is malformed
            KeyError: If required 'custom_inputs' key is missing
            Exception: For any other unexpected errors during parsing
        """
        try:
            self.logger.log_info(f"Starting to parse YAML file: {self.yaml_file_path}")
            
            # Load YAML data
            raw_yaml_data = read_yaml_file(self.yaml_file_path)
            
            # Validate required structure
            self._validate_yaml_structure(raw_yaml_data)
            
            # Initialize result containers
            parsed_api_configs = defaultdict(dict)
            
            # Discover all unique API keys
            discovered_apis = self._discover_api_keys(raw_yaml_data['custom_inputs'])
            self.logger.log_info(f"🔍 Detected API keys: {discovered_apis}")
            
            # Process each test case configuration
            for test_index, test_configuration in enumerate(raw_yaml_data['custom_inputs']):
                test_case_name = test_configuration.get('name', f'test_{test_index}')
                
                # Process each API within the test case
                for api_name in test_configuration.keys():
                    if api_name != 'name':  # Skip metadata fields
                        try:
                            api_raw_config = test_configuration[api_name]
                            normalized_config = self._normalize_api_configuration(api_raw_config)
                            self.max_test_cases = max(self.max_test_cases, test_index + 1)
                            parsed_api_configs[api_name][test_index] = {
                                'test_name': test_case_name,
                                'test_index': test_index,
                                **normalized_config
                            }
                            
                        except Exception as e:
                            self.logger.log_error(
                                f"Error processing {api_name} config at index {test_index}: {str(e)}"
                            )
                            raise
            
            # Store results
            self._structured_data = dict(parsed_api_configs)
            self._discovered_api_names = discovered_apis
            
            self.logger.log_info(f"✅ Successfully parsed {len(discovered_apis)} APIs with "
                           f"{len(raw_yaml_data['custom_inputs'])} test configurations each")
            
            return self._structured_data, self._discovered_api_names
            
        except FileNotFoundError:
            error_msg = f"YAML file not found: {self.yaml_file_path}"
            self.logger.log_error(error_msg)
            raise FileNotFoundError(error_msg)
            
        except yaml.YAMLError as e:
            error_msg = f"Invalid YAML format in file {self.yaml_file_path}: {str(e)}"
            self.logger.log_error(error_msg)
            raise yaml.YAMLError(error_msg)
            
        except KeyError as e:
            error_msg = f"Missing required key in YAML structure: {str(e)}"
            self.logger.log_error(error_msg)
            raise KeyError(error_msg)
            
        except Exception as e:
            error_msg = f"Unexpected error during YAML parsing: {str(e)}"
            self.logger.log_error(error_msg)
            raise Exception(error_msg)

    def _validate_yaml_structure(self, yaml_data: Dict[str, Any]) -> None:
        """
        Validate that the YAML data has the required structure.
        
        Args:
            yaml_data (Dict): The loaded YAML data
            
        Raises:
            KeyError: If required 'custom_inputs' key is missing
            ValueError: If custom_inputs is not a list or is empty
        """
        if 'custom_inputs' not in yaml_data:
            raise KeyError("Required 'custom_inputs' key not found in YAML file")
            
        if not isinstance(yaml_data['custom_inputs'], list):
            raise ValueError("'custom_inputs' must be a list")
            
        if not yaml_data['custom_inputs']:
            raise ValueError("'custom_inputs' list cannot be empty")
    
    def _discover_api_keys(self, test_configurations: List[Dict[str, Any]]) -> List[str]:
        """
        Discover all unique API keys from test configurations.
        
        Args:
            test_configurations (List[Dict]): List of test case configurations
            
        Returns:
            List[str]: Sorted list of unique API names
        """
        discovered_apis = set()
        
        for test_config in test_configurations:
            for key in test_config.keys():
                if key != 'name':  # Exclude metadata fields
                    discovered_apis.add(key)
        
        return sorted(list(discovered_apis))
    
    def _normalize_api_configuration(self, api_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize API configuration by fixing common typos and standardizing keys.
        
        Args:
            api_config (Dict): Raw API configuration from YAML
            
        Returns:
            Dict: Normalized API configuration
        """
        normalized_config = {}
        
        # Common typo corrections mapping
        typo_corrections = {
            'path_paramsv': 'path_params',  # Fix typo in YAML
            'query_paramss': 'query_params',  # Another common typo
            'headerss': 'headers',  # Header typo
        }
        
        for config_key, config_value in api_config.items():
            # Apply typo corrections if needed
            corrected_key = typo_corrections.get(config_key, config_key)
            
            if corrected_key != config_key:
                self.logger.log_warning(f"Corrected typo: '{config_key}' -> '{corrected_key}'")
            
            normalized_config[corrected_key] = config_value
        
        return normalized_config

    def get_api_config(self, api_name: str, test_index: int) -> Optional[Dict[str, Any]]:
        """
        Get specific API configuration by name and test index.
        
        Args:
            api_name (str): Name of the API (e.g., 'routes', 'seatlayout')
            test_index (int): Index of the test case
            
        Returns:
            Optional[Dict]: API configuration if found, None otherwise
        """
        try:
            return self._structured_data.get(api_name, {}).get(test_index, None)
        except Exception as e:
            self.logger.log_error(f"Error retrieving API config for {api_name}[{test_index}]: {str(e)}")
            return None
    
    def get_all_configs_for_test(self, test_index: int) -> Dict[str, Dict[str, Any]]:
        """
        Get all API configurations for a specific test index.
        
        Args:
            test_index (int): Index of the test case
            
        Returns:
            Dict: Dictionary with API names as keys and their configurations as values
        """
        test_configs = {}
        
        try:
            for api_name, indexed_configs in self._structured_data.items():
                if test_index in indexed_configs:
                    test_configs[api_name] = indexed_configs[test_index]
                    
            return test_configs
        except Exception as e:
            self.logger.log_error(f"Error retrieving configs for test index {test_index}: {str(e)}")
            return {}
    
    def get_available_test_indices(self) -> List[int]:
        """
        Get all available test indices across all APIs.
        
        Returns:
            List[int]: Sorted list of available test indices
        """
        try:
            all_indices = set()
            for api_configs in self._structured_data.values():
                all_indices.update(api_configs.keys())
            return sorted(list(all_indices))
        except Exception as e:
            self.logger.log_error(f"Error retrieving available test indices: {str(e)}")
            return []
    
    def get_discovered_api_names(self) -> List[str]:
        """
        Get the list of discovered API names.
        
        Returns:
            List[str]: List of discovered API names
        """
        return self._discovered_api_names.copy()
    
    def get_structured_data(self) -> Dict[str, Dict[int, Dict[str, Any]]]:
        """
        Get the complete structured data.
        
        Returns:
            Dict: Complete structured data with all APIs and configurations
        """
        return self._structured_data.copy()
    
    def print_structured_data(self) -> None:
        """Print the dynamically structured data in a readable format."""
        if not self._structured_data:
            self.logger.log_warning("No data to display. Please run parse() first.")
            return
            
        print("\n=== DYNAMIC PARSED YAML STRUCTURE ===\n")
        
        for api_name in self._discovered_api_names:
            if api_name in self._structured_data:
                print(f"📍 {api_name.upper()} API:")
                print("-" * 60)
                
                indexed_configs = self._structured_data[api_name]
                for test_index in sorted(indexed_configs.keys()):
                    config = indexed_configs[test_index]
                    print(f"  Index [{test_index}] - Test: {config['test_name']}")
                    
                    # Print all fields except test metadata
                    for field_name, field_value in config.items():
                        if field_name not in ['test_name', 'test_index']:
                            print(f"    {field_name}: {field_value}")
                    print()
                print()
    
    def iterate_all_configurations(self) -> None:
        """
        Generic iterator that prints all APIs and their test configurations.
        Useful for debugging and data exploration.
        """
        if not self._structured_data:
            self.logger.log_warning("No data to iterate. Please run parse() first.")
            return
            
        print("\n=== ITERATING ALL APIS AND TESTS ===")
        
        for api_name, indexed_configs in self._structured_data.items():
            print(f"\n🔄 Processing {api_name} API:")
            
            for test_index, config in indexed_configs.items():
                print(f"  Processing test [{test_index}]: {config['test_name']}")
                
                # Print all configuration fields
                for field_name, field_value in config.items():
                    if field_name not in ['test_name', 'test_index']:
                        print(f"    - {field_name}: {field_value}")


# Legacy function wrappers for backward compatibility
def parse_yaml_to_dynamic_indexed_dict(yaml_file_path: str) -> Tuple[Dict, List[str]]:
    """
    Legacy wrapper function for backward compatibility.
    
    Args:
        yaml_file_path (str): Path to YAML file
        
    Returns:
        Tuple: (structured_data, api_names)
    """
    parser = CustomYamlParser(yaml_file_path)
    return parser.parse()


def get_dynamic_api_data(data: Dict, api_name: str, index: int) -> Optional[Dict]:
    """Legacy wrapper function for backward compatibility."""
    return data.get(api_name, {}).get(index, None)


def get_all_apis_for_index(data: Dict, index: int) -> Dict:
    """Legacy wrapper function for backward compatibility."""
    result = {}
    for api_name, indexed_data in data.items():
        if index in indexed_data:
            result[api_name] = indexed_data[index]
    return result


def get_available_indices(data: Dict) -> List[int]:
    """Legacy wrapper function for backward compatibility."""
    indices = set()
    for api_data in data.values():
        indices.update(api_data.keys())
    return sorted(list(indices))

def main():
    """
    Example usage and testing function.
    Demonstrates how to use the CustomYamlParser class.
    """
    # File path
    yaml_file = r"c:\Users\vishnu.m\Desktop\ChainApi\rb-capi-automation\India\ConfirmBookingFlowTest\singlepax-funnel\singlepax\custom\input.yaml"
    
    try:
        # Create parser instance
        parser = CustomYamlParser(yaml_file)
        
        # Parse the YAML file
        structured_data, discovered_apis = parser.parse()
        
        # Print the structured data
        parser.print_structured_data()
        
        # Show available indices and APIs
        available_indices = parser.get_available_test_indices()
        print(f"📊 Available test indices: {available_indices}")
        print(f"📊 Discovered APIs: {discovered_apis}")
        
        # Example usage - dynamic access
        print("\n=== DYNAMIC USAGE EXAMPLES ===")
        
        # Access any API data by name and index
        for api_name in discovered_apis:
            for index in available_indices:
                api_config = parser.get_api_config(api_name, index)
                if api_config:
                    print(f"✅ Found {api_name} data at index {index}: {api_config['test_name']}")
        
        print(f"\n🔍 Getting all API configs for test index 0:")
        all_configs_index_0 = parser.get_all_configs_for_test(0)
        for api_name, config in all_configs_index_0.items():
            print(f"  {api_name}: {config['test_name']}")
        
        # Return the parser instance for further use
        return parser
        
    except Exception as e:
        print(f"❌ Error in main execution: {str(e)}")
        return None


if __name__ == "__main__":
    parser_instance = main()
    
    if parser_instance:
        print("\n=== DYNAMIC ACCESS EXAMPLES ===")
        
        # Get discovered APIs
        discovered_apis = parser_instance.get_discovered_api_names()
        
        # Generic access pattern
        for api_name in discovered_apis:
            print(f"\n{api_name} configurations:")
            structured_data = parser_instance.get_structured_data()
            api_configs = structured_data.get(api_name, {})
            for index, config in api_configs.items():
                print(f"  [{index}] {config['test_name']}")
        
        # Demonstrate iteration
        parser_instance.iterate_all_configurations()