import os
from utils.file_utils import read_json_file
from utils.global_store import GlobalStore
from constants.framework_constants.all_configs import GlobalConfigKey, PathEnum, EnvironmentKeys, ConditionalEnvSwitchKeys


# Centralized constants for better readability and maintenance
class EnvConstants:
    """Constants used by environment management functionality."""
    
    # File and path constants
    class Path:
        CONFIG = PathEnum.CONFIG.value
        ENV_FILE_NAME = PathEnum.ENV_FILE_NAME.value
        CODEBASE_MAP_FILE = PathEnum.CODEBASE_MAP_FILE.value
    
    # Configuration keys
    class Config:
        SELECTED_ENV = GlobalConfigKey.SELECTED_ENV.value
        OVERRIDE_ENDPOINT = GlobalConfigKey.OVERRIDE_ENDPOINT.value
    
    # Environment structure keys
    class Structure:
        ENVIRONMENTS = EnvironmentKeys.KEY.value
        CONDITIONAL_ENV_SWITCH = EnvironmentKeys.CONDITIONAL_ENV_SWITCH.value
    
    # Conditional environment keys
    class Conditional:
        BASE_URL = ConditionalEnvSwitchKeys.BASE_URL.value
        CODE_BASE = ConditionalEnvSwitchKeys.CODE_BASE.value
        CODEBASE_MAP_KEY = ConditionalEnvSwitchKeys.CODEBASE_MAP_KEY.value
    
    # User interaction constants
    class UserPrompts:
        YES = "y"
        INVALID_ENV_MSG = "❌ Invalid environment. Please try again."
        INVALID_NUMBER_MSG = "❌ Invalid number. Try again."
        ENTER_VALID_NUMBER_MSG = "❌ Please enter a valid number."
        SCENARIO_OVERRIDE_QUESTION = "\nDo you want to enable scenario-specific environment overrides? (y/n): "
        SKIP_OVERRIDE_MSG = "Skipping scenario-specific overrides."
        SELECT_BASE_ENV_PROMPT = "Select base environment: "
        SELECT_SCENARIO_PROMPT = "Select a scenario by number: "
        NO_BASE_URL_MSG = "⚠️ Selected scenario does not have a base_url."
        SCENARIO_OVERRIDE_SET_MSG = "✅ Scenario override set: {scenario} → {url}"
    
    # Override configuration structure
    class OverrideConfig:
        SANITY_NAME = "sanity_name"
        OVERRIDE_BASE_URL = "override_base_url"
        CODEBASE_NAME = "codebase_name"
        ASSOCIATED_APIS = "associated_apis"
        
        @staticmethod
        def create(scenario_name, base_url, codebase_name, apis):
            """
            Creates a standardized override configuration dictionary.
            
            Args:
                scenario_name (str): Name of the selected scenario
                base_url (str): Override base URL for the scenario
                codebase_name (str): Name of the associated codebase
                apis (list): List of associated APIs
                
            Returns:
                dict: Structured override configuration
            """
            return {
                EnvConstants.OverrideConfig.SANITY_NAME: scenario_name,
                EnvConstants.OverrideConfig.OVERRIDE_BASE_URL: base_url,
                EnvConstants.OverrideConfig.CODEBASE_NAME: codebase_name,
                EnvConstants.OverrideConfig.ASSOCIATED_APIS: apis
            }


class EnvManager:
    """Manages environment loading and selection."""

    def __init__(self, root_path):
        """
        Initialize the Environment Manager with the necessary file paths.
        
        Args:
            root_path (str): The root path of the project
        """
        self.env_file = os.path.join(root_path, EnvConstants.Path.CONFIG, EnvConstants.Path.ENV_FILE_NAME)
        self.codebase_map_file = os.path.join(root_path, EnvConstants.Path.CONFIG, EnvConstants.Path.CODEBASE_MAP_FILE)
        self.global_store = GlobalStore()
        self.codebase_api_map = self.load_codebase_file()

    def load_env(self):
        """
        Loads the environment configuration from the JSON file.
        
        Returns:
            dict: The environment configuration or empty dict if not found
        """
        return read_json_file(self.env_file) or {}
    
    def load_codebase_file(self):
        """
        Loads the codebase configuration from the JSON file.
        
        Returns:
            dict: The codebase configuration or empty dict if not found
        """
        return read_json_file(self.codebase_map_file) or {}
    
    def prompt_env(self):
        """
        Prompts the user to select a base environment and optionally choose 
        a scenario-specific override environment. Stores both in global store.
        
        The function performs two main steps:
        1. Prompt user to select a base environment
        2. Optionally prompt for scenario-specific environment overrides
        
        Returns:
            str: Selected base environment name or None if an error occurred
            
        Exceptions are caught and displayed with appropriate error messages.
        """
        try:
            # Load and validate environment data
            env_data = self._load_and_validate_env_data()
            
            # Step 1: Select base environment
            base_env = self._prompt_for_base_environment(env_data)
            self.global_store.set_value(EnvConstants.Config.SELECTED_ENV, base_env)
            print(f"Selected base environment: {base_env}")
            
            # Step 2: Handle optional scenario-based environment override
            self._handle_scenario_overrides(env_data)
            
            return base_env
                
        except ValueError as ve:
            print(f"[ValueError] {ve}")
        except KeyError as ke:
            print(f"[KeyError] {ke}")
        except Exception as e:
            print(f"[Error] Unexpected error: {str(e)}")
        
        return None

    def _load_and_validate_env_data(self):
        """
        Loads environment data and validates its structure.
        
        Returns:
            dict: The validated environment data
            
        Raises:
            ValueError: If environment data is empty or invalid
            KeyError: If required keys are missing
        """
        env_data = self.load_env()
        
        if not env_data:
            raise ValueError("Environment data is empty or not loaded properly.")
        
        environments = env_data.get(EnvConstants.Structure.ENVIRONMENTS, {})
        if not environments:
            raise KeyError("'environments' key not found in environment data.")
            
        return env_data

    def _prompt_for_base_environment(self, env_data):
        """
        Prompts user to select a base environment from available options.
        
        Args:
            env_data (dict): The environment data
            
        Returns:
            str: Selected base environment name
            
        Raises:
            ValueError: If no base environments are available
        """
        environments = env_data.get(EnvConstants.Structure.ENVIRONMENTS, {})
        
        # Filter out conditional overrides
        base_envs = [env for env in environments if env != EnvConstants.Structure.CONDITIONAL_ENV_SWITCH]
        if not base_envs:
            raise ValueError("No base environments found to select from.")
        
        print(f"\nAvailable Environments: {', '.join(base_envs)}")
        
        # Get valid user input
        while True:
            env = input(EnvConstants.UserPrompts.SELECT_BASE_ENV_PROMPT).strip().lower()
            if env in base_envs:
                return env
            print(EnvConstants.UserPrompts.INVALID_ENV_MSG)

    def _handle_scenario_overrides(self, env_data):
        """
        Handles the optional scenario-specific environment overrides.
        If enabled by user, prompts for scenario selection and sets override.
        
        Args:
            env_data (dict): The environment data
        """
        # Extract required data
        environments = env_data.get(EnvConstants.Structure.ENVIRONMENTS, {})
        conditional_envs = environments.get(EnvConstants.Structure.CONDITIONAL_ENV_SWITCH, {})
        
        # Skip if no conditional environments are available
        if not conditional_envs:
            return
            
        # Ask if user wants to enable overrides
        user_choice = input(EnvConstants.UserPrompts.SCENARIO_OVERRIDE_QUESTION).strip().lower()
        
        if user_choice != EnvConstants.UserPrompts.YES:
            print(EnvConstants.UserPrompts.SKIP_OVERRIDE_MSG)
            return
            
        # Present scenario options
        scenario_names = list(conditional_envs.keys())
        self._display_scenario_options(scenario_names)
        
        # Get valid scenario selection from user
        selected_scenario = self._get_scenario_selection(scenario_names)
        
        # Set override if base_url exists
        self._set_scenario_override(selected_scenario, conditional_envs)

    def _set_scenario_override(self, selected_scenario, conditional_envs):
        """
        Sets the scenario override in the global store if it has a valid base_url.
        
        Args:
            selected_scenario (str): The selected scenario name
            conditional_envs (dict): The conditional environments data
        """
        scenario_config = conditional_envs[selected_scenario]
        override_base_url = scenario_config.get(EnvConstants.Conditional.BASE_URL)
        associated_codebase = scenario_config.get(EnvConstants.Conditional.CODE_BASE)
        
        # Skip if no base URL is provided
        if not override_base_url:
            print(EnvConstants.UserPrompts.NO_BASE_URL_MSG)
            return
            
        # Get associated APIs from codebase map
        associated_apis = self._get_associated_apis(associated_codebase)
        
        # Create and store override configuration
        override_config = EnvConstants.OverrideConfig.create(
            scenario_name=selected_scenario,
            base_url=override_base_url,
            codebase_name=associated_codebase,
            apis=associated_apis
        )
        
        self.global_store.set_value(EnvConstants.Config.OVERRIDE_ENDPOINT, override_config)
        print(EnvConstants.UserPrompts.SCENARIO_OVERRIDE_SET_MSG.format(
            scenario=selected_scenario, 
            url=override_base_url
        ))

    def _get_associated_apis(self, codebase_name):
        """
        Gets the list of APIs associated with a particular codebase.
        
        Args:
            codebase_name (str): Name of the codebase
            
        Returns:
            list: List of associated APIs or empty list if none found
        """
        codebase_map = self.codebase_api_map.get(EnvConstants.Conditional.CODEBASE_MAP_KEY, {})
        return codebase_map.get(codebase_name, [])

    def _display_scenario_options(self, scenario_names):
        """
        Displays the available scenario options to the user.
        
        Args:
            scenario_names (list): List of scenario names
        """
        print("\nAvailable Scenario Overrides:")
        for idx, scenario in enumerate(scenario_names, 1):
            print(f"{idx}. {scenario}")

    def _get_scenario_selection(self, scenario_names):
        """
        Gets a valid scenario selection from the user.
        
        Args:
            scenario_names (list): List of scenario names
            
        Returns:
            str: Selected scenario name
        """
        while True:
            try:
                choice = int(input(EnvConstants.UserPrompts.SELECT_SCENARIO_PROMPT).strip())
                if 1 <= choice <= len(scenario_names):
                    return scenario_names[choice - 1]
                else:
                    print(EnvConstants.UserPrompts.INVALID_NUMBER_MSG)
            except ValueError:
                print(EnvConstants.UserPrompts.ENTER_VALID_NUMBER_MSG)