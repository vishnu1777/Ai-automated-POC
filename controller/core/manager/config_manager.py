import json
from utils.file_utils import *  
from constants.framework_constants.all_configs import (GlobalConfigKey, ChannelKeys, PathEnum)

class EnumConstants:
    # Global Config Keys
    EXCLUDE_KEYS = GlobalConfigKey.EXCLUDE_KEYS.value
    GLOBAL_CONFIG = GlobalConfigKey.GLOBAL_CONFIG.value
    REGION_CONFIG_PATH = GlobalConfigKey.REGION_CONFIG_PATH.value
    HEADER_MAP = GlobalConfigKey.HEADER_MAP.value
    REGIONS = GlobalConfigKey.REGIONS.value
    SELECTED_REGION = GlobalConfigKey.SELECTED_REGION.value
    ENV_DATA = GlobalConfigKey.ENV_DATA.value
    SELECTED_SCENARIOS = GlobalConfigKey.SELECTED_SCENARIOS.value
    EXEC_TEST_MODE = GlobalConfigKey.EXEC_TEST_MODE.value
    # Channel Keys
    CHANNEL_KEY = ChannelKeys.KEY.value

    # Path Enum
    CHANNEL_HEADERS_DIR = PathEnum.CHANNEL_HEADERS_DIR.value
    SCENARIOS = PathEnum.SCENARIOS.value

class ConfigLoader:
    """Handles loading configuration, prompting user inputs, and managing global configuration."""

    _instance = None  # Singleton instance

    def __new__(cls, global_store):
        """
        Ensures a single instance of ConfigLoader is created (Singleton pattern).
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_config()
            cls._instance._post_init(global_store, exclude_keys=EnumConstants.EXCLUDE_KEYS)
        return cls._instance

    def _post_init(self, global_store, exclude_keys=EnumConstants.EXCLUDE_KEYS):
        """
        Stores configuration in the global store, excluding specified keys.

        Args:
            global_store (GlobalStore): The global store to update.
            exclude_keys (list): Keys to exclude from storing in the global store.
        """
        for key, value in self.config_data.items():
            if key not in exclude_keys:
                global_store.set_value(key, value)
        print("✅ Configuration stored in global_store (excluding unwanted keys).")

    def _load_config(self):
        """
        Loads configuration from `config.json` using the `get_config_path` utility.
        """
        config_path = get_config_path()  # Using your existing function
        
        try:
            self.config_data = read_json_file(config_path)
        except FileNotFoundError:
            raise FileNotFoundError(f"⚠️ Config file not found: {config_path}")
        except json.JSONDecodeError:
            raise ValueError(f"⚠️ Invalid JSON format in: {config_path}")

    def load_global_config(self, global_config_path, global_store):
        """
        Loads the global configuration file and updates the global store.

        Args:
            global_config_path (str): Path to the global configuration file.
            global_store (GlobalStore): The global store to update.
        """
        try:
            global_config_data = read_json_file(global_config_path)
            global_store.set_value(EnumConstants.GLOBAL_CONFIG, global_config_data)
        except Exception as e:
            print(f"⚠️ Global config file not found: {global_config_path}")

    def load_headers(self, global_store):
        """
        Loads channel-specific headers from JSON files and updates the global store.

        Args:
            global_store (GlobalStore): The global store to update.
        """
        headers_dir_path = os.path.join(global_store.get_value(EnumConstants.REGION_CONFIG_PATH), EnumConstants.CHANNEL_HEADERS_DIR)
        headers_map = {}

        for file_name in os.listdir(headers_dir_path):
            if file_name.endswith(".json"):
                channel_name = file_name.replace(".json", "")
                file_path = os.path.join(headers_dir_path, file_name)
                headers_data = read_json_file(file_path)
                headers_map[channel_name] = headers_data

        global_store.set_value(EnumConstants.HEADER_MAP, headers_map)

    def prompt_region(self, global_store):
        """
        Prompts the user to select a region and updates the global store.

        Args:
            global_store (GlobalStore): The global store to update.

        Returns:
            str: The selected region.
        """
        available_regions = self.config_data.get(EnumConstants.REGIONS, [])
        if not available_regions:
            raise ValueError("⚠️ No regions found in the config file!")

        print("\nAvailable Regions:")
        for idx, region in enumerate(available_regions, 1):
            print(f"{idx}. {region}")

        while True:
            try:
                user_choice = int(input("\nSelect a region by number: "))
                if 1 <= user_choice <= len(available_regions):
                    selected_region = available_regions[user_choice - 1]
                    global_store.set_value(EnumConstants.SELECTED_REGION, selected_region)
                    print(f"\n✅ Selected Region: {selected_region}")
                    return selected_region
                else:
                    print("⚠️ Invalid selection. Please choose a valid number.")
            except ValueError:
                print("⚠️ Please enter a valid number.")

    def select_channels(self, global_store):
        """
        Allows the user to select one, multiple, or all channels, ensuring Android is true by default.

        Args:
            global_store (GlobalStore): The global store to update.
        """
        env_data = global_store.get_value(EnumConstants.ENV_DATA)
        available_channels = list(env_data[EnumConstants.CHANNEL_KEY].keys())  # ['mweb', 'web', 'android', 'ios']
        default_channel = "android"

        print("\nAvailable Channels:")
        for idx, channel in enumerate(available_channels, 1):
            print(f" {idx}. {channel.capitalize()}")

        while True:
            user_input = input("\nSelect channel(s) (Comma-separated numbers or 'all', default is Android): ").strip().lower()

            if not user_input:  # Default to Android if no input
                selected_channels = {channel: (channel == default_channel) for channel in available_channels}
                print(f"✅ No selection made, using default: Android")
            elif user_input == "all":
                selected_channels = {channel: True for channel in available_channels}  # Select all channels
            else:
                try:
                    selected_indexes = [int(idx.strip()) for idx in user_input.split(",") if idx.strip().isdigit()]
                    
                    # Validate indexes
                    if not selected_indexes or any(idx < 1 or idx > len(available_channels) for idx in selected_indexes):
                        raise ValueError("Invalid selection")

                    selected_keys = [available_channels[idx - 1] for idx in selected_indexes]
                    selected_channels = {channel: (channel in selected_keys) for channel in available_channels}

                    # Ensure Android is set to False if not selected
                    if default_channel not in selected_keys:
                        selected_channels[default_channel] = False
                except ValueError:
                    print("❌ Invalid selection. Please enter valid numbers from the list.")
                    continue

            # Update the environment data with the selected channels
            env_data[EnumConstants.CHANNEL_KEY] = selected_channels
            print(f"✅ Selected Channels: {', '.join([channel for channel, is_selected in selected_channels.items() if is_selected])}\n")
            return
        
        
    def _prompt_user_for_cases(self, available_cases: list, scenario_name: str) -> list:
        """
        Prompts the user to select specific test cases to execute from a list.
        
        Args:
            available_cases: List of directories containing test cases
            scenario_name: Name of the current test scenario
            
        Returns:
            List of selected case directories to execute
            
        The function displays numbered options for each case and an "all" option.
        User selects cases by entering comma-separated numbers or "all".
        """
        # Display scenario name and available cases
        print(f"\n📂 Scenario: {scenario_name}",flush=True)
        
        # Print each case with a number
        for index, case_path in enumerate(available_cases, 1):
            case_name = Path(case_path).name
            print(f"{index}. {case_name}",flush=True)
        
        # Add "Select All" option
        select_all_option = len(available_cases) + 1
        print(f"{select_all_option}. Select All",flush=True)

        # Keep prompting until valid selection is made
        while True:
            user_input = input("\nSelect case(s) (Comma-separated numbers or 'all'): ").strip().lower()
            
            # Handle "all" selection
            if user_input == "all" or user_input == str(select_all_option):
                return available_cases
            
            # Handle specific selections
            try:
                # Parse comma-separated numbers
                selected_indices = [
                    int(index.strip()) 
                    for index in user_input.split(",") 
                    if index.strip().isdigit()
                ]
                
                # Validate selection is within range
                if not selected_indices:
                    raise ValueError("No valid indices provided")
                    
                # Check if any index is out of range
                invalid_indices = [idx for idx in selected_indices if idx < 1 or idx > len(available_cases)]
                if invalid_indices:
                    raise ValueError(f"Indices out of range: {invalid_indices}")

                # Return the selected cases
                selected_cases = [available_cases[idx - 1] for idx in selected_indices]
                return selected_cases

            except ValueError as error:
                print(f"❌ Invalid input: {error}. Please enter valid numbers from the list.",flush=True)



    def prompt_scenarios(self, global_store, root_path):
        """
        Displays available scenarios and their cases in a grouped format and handles user selection.
        
        This function:
        1. Finds all scenario directories in the selected region
        2. Groups scenarios with their associated cases for display
        3. Presents a numbered list of options to the user
        4. Processes user input to select one or more scenarios
        5. Updates the global store with the selected scenarios
        
        Args:
            global_store (GlobalStore): Storage for application state and user selections
            root_path (str): Root directory path containing all simulation data
            
        Raises:
            FileNotFoundError: If the scenarios directory doesn't exist
            ValueError: If no scenarios are found or if user input is invalid
        """
        try:
            # Get the selected region from global store
            selected_region = global_store.get_value(EnumConstants.SELECTED_REGION)
            exec_test = global_store.get_value(EnumConstants.EXEC_TEST_MODE)
            scenario_directory = os.path.join(root_path, selected_region, EnumConstants.SCENARIOS.format(TEST_DIR=exec_test))

            # Validate the scenarios directory exists
            if not os.path.exists(scenario_directory):
                raise FileNotFoundError(f"Scenarios folder not found in {scenario_directory}")

            # Get all scenario directories
            scenario_entries = [
                directory for directory in os.listdir(scenario_directory)
                if os.path.isdir(os.path.join(scenario_directory, directory))
            ]

            # Ensure scenarios were found
            if not scenario_entries:
                raise ValueError("⚠️ No scenarios found.")

            # Group scenarios with their cases
            scenario_case_mapping = {}
            for scenario_name in scenario_entries:
                scenario_path = os.path.join(scenario_directory, scenario_name)
                case_directories = [
                    case for case in os.listdir(scenario_path)
                    if os.path.isdir(os.path.join(scenario_path, case))
                ]
                scenario_case_mapping[scenario_name] = case_directories

            # Get list of available scenarios for selection
            available_scenarios = list(scenario_case_mapping.keys())

            # Display available scenarios and their cases
            print("\n📂 Available Scenarios:")
            for index, scenario_name in enumerate(available_scenarios, 1):
                print(f"{index}. {scenario_name}/")
                # for case_name in scenario_case_mapping[scenario_name]:
                #     print(f"    └── {case_name}/")
            print(f"{len(available_scenarios) + 1}. Select All")

            # Handle user selection
            while True:
                try:
                    user_selection = input("\nSelect scenario(s) (Comma-separated numbers or 'all'): ").strip().lower()

                    # Process "Select All" option
                    if user_selection == "all" or user_selection == str(len(available_scenarios) + 1):
                        selected_scenarios = available_scenarios
                    else:
                        # Process comma-separated selection
                        try:
                            # Parse and validate user input
                            selected_indices = [
                                int(index.strip()) for index in user_selection.split(",") 
                                if index.strip().isdigit()
                            ]
                            
                            # Validate selection is within range
                            if not selected_indices or any(
                                index < 1 or index > len(available_scenarios) for index in selected_indices
                            ):
                                raise ValueError("Invalid selection range")

                            # Convert indices to scenario names
                            selected_scenarios = [available_scenarios[index - 1] for index in selected_indices]
                        except ValueError:
                            print("❌ Invalid selection. Please enter valid numbers from the list.")
                            continue

                    # Store selection and provide confirmation
                    global_store.set_value(EnumConstants.SELECTED_SCENARIOS, selected_scenarios)
                    print(f"✅ Selected Scenarios: {', '.join(selected_scenarios)}\n")
                    return
                    
                except Exception as error:
                    print(f"❌ Error processing selection: {error}")
                    print("Please enter numbers separated by commas or 'all'.")
        
        except FileNotFoundError as fnf_error:
            print(f"❌ Directory error: {fnf_error}")
            raise
        except ValueError as val_error:
            print(f"❌ {val_error}")
            raise
        except Exception as general_error:
            print(f"❌ Unexpected error: {general_error}")
            raise


    def get_config(self):
        """
        Returns the loaded configuration data.

        Returns:
            dict: The loaded configuration data.
        """
        return self.config_data
