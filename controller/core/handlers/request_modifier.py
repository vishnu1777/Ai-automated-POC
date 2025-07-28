import json
import re
import random
from datetime import datetime, timedelta
import threading
from typing import Dict, Optional, Tuple
from utils.global_store import GlobalStore, LocalStore
from manager.dependency_manager import DependencyManager
from utils.file_utils import *
from manager.logger_manager import LoggerManager
from constants.framework_constants.all_configs import (
    LocalConfigKey,
    GlobalConfigKey,
    RescheduleDateKeys,
    DateConfigKeys,
    FeatureConfigKeys
    )
from constants.framework_constants.request_modifier_consts import (
    RegexPatterns,
    LogMessages
)
import constants.framework_constants.dependency_manager_enums as DEPENDENCY_MANAGER_ENUMS

# Grouped enum constants for better readability
class EnumConstants:
    # Regex Patterns
    DATE_PATTERN = RegexPatterns.DATE_PATTERN.value
    BASE_URL_PATTERN = RegexPatterns.BASE_URL_PATTERN.value
    
    # Log Messages
    DATE_REPLACED = LogMessages.DATE_REPLACED.value
    NO_DATE_PATTERN = LogMessages.NO_DATE_PATTERN.value
    ERROR_REPLACING_DATE = LogMessages.ERROR_REPLACING_DATE.value
    EMPTY_URL = LogMessages.EMPTY_URL.value
    NO_VALID_BASE_URL = LogMessages.NO_VALID_BASE_URL.value
    BASE_URL_REPLACED = LogMessages.BASE_URL_REPLACED.value
    ERROR_REPLACING_BASE_URL = LogMessages.ERROR_REPLACING_BASE_URL.value
    
    # Config Keys
    LOCAL_CONFIG_SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value
    LOCAL_CONFIG_DOJ = LocalConfigKey.DOJ.value
    LOCAL_CONFIG_IS_RESCHEDULED = LocalConfigKey.IS_RESCHEDULED.value
    LOCAL_CONFIG_RESCHEDULED_DOJ = LocalConfigKey.RESCHEDULED_DOJ.value
    LOCAL_CONFIG_CURRENT_CHANNEL = LocalConfigKey.CURRENT_CHANNEL.value
    LOCAL_CONFIG_MERGED_CONFIG_PATH = LocalConfigKey.MERGED_CONFIG_PATH.value
    CUSTOM_INPUT_DATA = LocalConfigKey.CUSTOM_INPUT_DATA.value
    CUSTOM_DATA_CURR_IDX = LocalConfigKey.CUSTOM_API_IDX.value
    
    GLOBAL_CONFIG_BASE_URL = GlobalConfigKey.BASE_URL.value
    GLOBAL_CONFIG_PATH_CONFIG = GlobalConfigKey.PATH_CONFIG.value
    GLOBAL_CONFIG_OVERRIDE_ENDPOINT = GlobalConfigKey.OVERRIDE_ENDPOINT.value
    GLOBAL_CONFIG_ENV_DATA = GlobalConfigKey.ENV_DATA.value
    GLOBAL_CONFIG_USE_RANDOM_OFFSET = GlobalConfigKey.USE_RANDOM_OFFSET.value
    GLOBAL_CONFIG_HEADER_MAP = GlobalConfigKey.HEADER_MAP.value
    
    # Date Config Keys
    DATE_KEY = DateConfigKeys.KEY.value
    DATE_FORMAT = DateConfigKeys.FORMAT.value
    DATE_CUSTOM = DateConfigKeys.CUSTOM.value
    DATE_DEFAULT = DateConfigKeys.DEFAULT.value
    
    # Reschedule Date Keys
    RESCHEDULE_KEY = RescheduleDateKeys.KEY.value
    RESCHEDULE_CUSTOM = RescheduleDateKeys.CUSTOM.value
    RESCHEDULE_DEFAULT = RescheduleDateKeys.DEFAULT.value
    
    # Feature Config Keys
    ACTIVE_LANGUAGE = FeatureConfigKeys.ACTIVE_LANGUAGE.value
    APIS_TRIGGERING_RESCHEDULE = FeatureConfigKeys.APIS_TRIGGERING_RESCHEDULE.value
    
    # Dependency Manager Enums
    REPLACE = DEPENDENCY_MANAGER_ENUMS.ConfigKey.REPLACE.value
    STORE = DEPENDENCY_MANAGER_ENUMS.ConfigKey.STORE.value
    LOCATION = DEPENDENCY_MANAGER_ENUMS.ConfigKey.LOCATION.value
    QUERY_LOCATION = DEPENDENCY_MANAGER_ENUMS.LocationConfigKey.QUERY.value
    HEADER_LOCATION = DEPENDENCY_MANAGER_ENUMS.LocationConfigKey.HEADER.value
    PAYLOAD_LOCATION = DEPENDENCY_MANAGER_ENUMS.LocationConfigKey.PAYLOAD.value


class RequestModifier:
    """
    Handles modification of API requests including URL paths, dates, headers, and payloads.
    
    This class is responsible for dynamically updating request components based on
    configuration and dependencies.
    """
    
    def __init__(self, scenario_path: str) -> None:
        """
        Initialize the RequestModifier with scenario configuration.
        
        Args:
            scenario_path (str): Path to the scenario configuration
        """
        self.scenario_path: str = scenario_path
        self.global_store: GlobalStore = GlobalStore()
        self.local_store: LocalStore = LocalStore()
        self.dependency_manager: Optional[DependencyManager] = None
        self.logger: Optional[LoggerManager] = None
        self.base_url: Optional[str] = None
        self.path_config: Optional[Dict[str, str]] = None
        self.override_endpoint_config: Optional[Dict[str, str]] = None
        self.override_base_url: Optional[str] = None
        self.apis_to_override: Optional[list] = None

        try:
            self.scenario_path = self.local_store.get_value(EnumConstants.LOCAL_CONFIG_SCENARIO_PATH)
            self.dependency_manager = DependencyManager()
            self.logger = LoggerManager(self.__class__.__name__)
            self.logger.log_info(f"Initializing RequestModifier with scenario: {self.scenario_path}")
            self.base_url = self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_BASE_URL)
            self.path_config = self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_PATH_CONFIG)
            self.override_endpoint_config = self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_OVERRIDE_ENDPOINT)
            #here 
            self.override_base_url = self.override_endpoint_config.get("override_base_url") if self.override_endpoint_config else None
            self.apis_to_override = self.override_endpoint_config.get("associated_apis") if self.override_endpoint_config else None
            self.custom_input_data = None
            if not self.base_url:
                self.logger.log_debug("Base URL not found in global store")
            if not self.path_config:
                self.logger.log_debug("Path configuration not found in global store")
                
        except Exception as e:
            print(f"Error initializing RequestModifier: {e}")
            if self.logger:
                self.logger.log_error(f"Initialization failed: {str(e)}")
            self.base_url, self.path_config = None, {}

    # -------------------- URL Modification Methods --------------------

    def replace_doj_in_url(self, url: str, api_name:str) -> str:
        """ 
        Replace date of journey (DOJ) in URL with a dynamically calculated date. 
    
        Args: 
            url (str): The URL that may contain a date to replace 
    
        Returns: 
            str: URL with date replaced (if a date was found) 
        """ 
        if not url: 
            if self.logger:
                self.logger.log_debug("Empty URL provided to replace_doj_in_url") 
            return url 
            
        try:
        
            env_data: Optional[Dict] = self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_ENV_DATA) 
            
            if not env_data: 
                if self.logger:
                    self.logger.log_info("No environment data found, skipping DOJ replacement") 
                return url 
    
            date_config: Optional[Dict] = env_data.get(EnumConstants.DATE_KEY, {}) 
            if not date_config: 
                if self.logger:
                    self.logger.log_info("No date configuration found, skipping DOJ replacement") 
                return url 
            
            # use the custom input data if available and index is set
            self.custom_input_data = self.local_store.get_value(EnumConstants.CUSTOM_INPUT_DATA)
            self.custom_curr_idx = self.local_store.get_value(EnumConstants.CUSTOM_DATA_CURR_IDX)    
            custom_date: Optional[str] = None
            if self.custom_input_data:
                custom_date: Optional[str] = self.custom_input_data.get(api_name,{}).get(self.custom_curr_idx,{}).get("path_params",{}).get("doj",None)
            journey_date: str = self.calculate_standard_date(custom_date,"%Y-%m-%d") if custom_date  else self._get_journey_date(date_config, env_data, api_name)
            modified_url: str = self.replace_date_in_url(url, journey_date) 
            
            if modified_url != url and self.logger: 
                self.logger.log_debug(f"URL date replaced: {url} -> {modified_url}") 
            
            return modified_url 
        except Exception as e: 
            if self.logger:
                self.logger.log_error(f"Error replacing DOJ in URL: {str(e)}") 
            return url

    def replace_date_in_url(self, url: str, new_date: str) -> str:
        """
        Replace date pattern in URL with new date if pattern exists.
        
        Args:
            url (str): The URL that may contain a date
            new_date (str): The new date to insert
            
        Returns:
            str: URL with date replaced or original if no date found
        """
        try:
            date_pattern = re.compile(EnumConstants.DATE_PATTERN)
            
            if date_pattern.search(url):
                modified_url = date_pattern.sub(new_date, url)
                if self.logger:
                    self.logger.log_debug(EnumConstants.DATE_REPLACED.format(original=url, modified=modified_url))
                return modified_url
                
            if self.logger:
                self.logger.log_debug(EnumConstants.NO_DATE_PATTERN.format(url=url))
            return url
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(EnumConstants.ERROR_REPLACING_DATE.format(error=str(e)))
            return url

    def replace_base_url(self, url: str, api_name: str) -> str:
        """
        Dynamically replaces the base URL in a given URL string depending on the API name.

        Args:
            url (str): The original URL.
            api_name (str): The name of the API.

        Returns:
            str: URL with the base replaced.
        """
        if not url:
            if self.logger:
                self.logger.log_debug(EnumConstants.EMPTY_URL)
            return url

        try:
            original_url = url
            if self.apis_to_override and api_name in self.apis_to_override and self.override_base_url:
                selected_base = self.override_base_url
            elif self.base_url:
                selected_base = self.base_url
            else:
                if self.logger:
                    self.logger.log_debug(EnumConstants.NO_VALID_BASE_URL)
                return url

            modified_url = re.sub(EnumConstants.BASE_URL_PATTERN, selected_base, url)

            if original_url != modified_url and self.logger:
                self.logger.log_debug(EnumConstants.BASE_URL_REPLACED.format(original=original_url, modified=modified_url))

            return modified_url

        except Exception as e:
            if self.logger:
                self.logger.log_error(EnumConstants.ERROR_REPLACING_BASE_URL.format(error=str(e)))
            return url

    # -------------------- Date Calculation Methods --------------------

    def _get_journey_date(self, date_config: Dict, env_data: Dict,api_name:str) -> str:
        """
        Process and return the appropriate date of journey based on configuration and state.
        
        Args:
            date_config (dict): Date configuration dictionary
            env_data (dict): Environment data dictionary
            api_name (str): name of the api
        
        Returns:
            str: Formatted journey date
        """
        is_rescheduled: bool = bool(api_name in EnumConstants.APIS_TRIGGERING_RESCHEDULE) # if api in list reschedule date and set is rescheduled
        date_format: str = date_config.get(EnumConstants.DATE_FORMAT, "%Y-%m-%d") 
        base_offset: int = date_config.get(EnumConstants.DATE_CUSTOM, date_config.get(EnumConstants.DATE_DEFAULT)) 
        
        if self.logger:
            self.logger.log_debug(f"DOJ replacement - Is rescheduled: {is_rescheduled}, "
                                  f"Format: {date_format}, Base offset: {base_offset}") 

        journey_date: Optional[str] = self.local_store.get_value(EnumConstants.LOCAL_CONFIG_DOJ) 
        was_rescheduled: Optional[bool] = self.local_store.get_value(EnumConstants.LOCAL_CONFIG_IS_RESCHEDULED) 
        random_offset: int = 0 

        if not journey_date: 
            random_offset = random.randint(1, 20) if self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_USE_RANDOM_OFFSET) else 0
            if self.logger:
                self.logger.log_info(f"Applied random date offset of +{random_offset} days") 
            
            total_offset: int = base_offset + random_offset 
            if self.logger:
                self.logger.log_debug(f"Calculating standard date with total offset {total_offset}") 
            
            journey_date = self.calculate_standard_date(total_offset, date_format) 
            self.local_store.set_value(EnumConstants.LOCAL_CONFIG_DOJ, journey_date) 
            if self.logger:
                self.logger.log_info(f"Stored new DOJ: {journey_date}") 
            
        elif is_rescheduled and not was_rescheduled: 
            journey_date = self._reschedule_journey(journey_date, date_format, env_data)
        
        if self.logger:
            self.logger.log_info(f"Using DOJ: {journey_date} with random offset of +{random_offset} days") 
        
        return journey_date

    """
    **************************************************************************************************************************************
     Not handled custom input reschedule date will take onward + randomOffset as of now Please refer below function if needed to implement
    **************************************************************************************************************************************
    """

    def _reschedule_journey(self, current_date: str, date_format: str, env_data: Dict) -> str:
        """
        Apply rescheduling offset to an existing journey date.
        
        Args:
            current_date (str): Current journey date string
            date_format (str): Date format string
            env_data (dict): Environment data containing reschedule configuration
        
        Returns:
            str: Rescheduled journey date string
        """
        reschedule_config: Optional[Dict] = env_data.get(EnumConstants.RESCHEDULE_KEY, {}) 
        reschedule_offset: int = reschedule_config.get(EnumConstants.RESCHEDULE_CUSTOM, reschedule_config.get(EnumConstants.RESCHEDULE_DEFAULT)) 
        
        if self.logger:
            self.logger.log_debug(f"Modifying existing DOJ {current_date} with reschedule offset {reschedule_offset}") 

        journey_datetime: datetime = datetime.strptime(current_date, date_format) + timedelta(days=reschedule_offset) 
        rescheduled_date: str =  journey_datetime.strftime(date_format) 
        
        self.local_store.set_value(EnumConstants.LOCAL_CONFIG_DOJ, rescheduled_date) 
        self.local_store.set_value(EnumConstants.LOCAL_CONFIG_IS_RESCHEDULED, True) 
        self.local_store.set_value(EnumConstants.LOCAL_CONFIG_RESCHEDULED_DOJ, rescheduled_date)
        
        if self.logger:
            self.logger.log_info("DOJ updated for rescheduled journey") 
            self.logger.log_info(f"Rescheduled DOJ: {rescheduled_date}") 
        
        return rescheduled_date

    def calculate_standard_date(self, days_offset: int, date_format: str) -> str:
        """
        Calculate standard date using the configured offset.
        
        Args:
            days_offset (int): Number of days to add to today's date
            date_format (str): Format string for the date
            
        Returns:
            str: Formatted date string
        """
        try:
            calculated_date: str = (datetime.today() + timedelta(days=days_offset)).strftime(date_format)
            if self.logger:
                self.logger.log_debug(f"Calculated standard date with offset {days_offset}: {calculated_date}")
            return calculated_date
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error calculating standard date: {str(e)}")
            return datetime.today().strftime(date_format)

    def calculate_rescheduled_date(self, days_offset: int, reschedule_offset: int, date_format: str) -> str:
        """
        Calculate rescheduled date using both the standard and reschedule offsets.
        
        Args:
            days_offset (int): Base number of days to add to today's date
            reschedule_offset (int): Additional days to add for rescheduling
            date_format (str): Format string for the date
            
        Returns:
            str: Formatted date string
        """
        try:
            onward_date = datetime.today() + timedelta(days=days_offset)
            final_date = (onward_date + timedelta(days=reschedule_offset)).strftime(date_format)
            if self.logger:
                self.logger.log_debug(f"Calculated rescheduled date: base offset {days_offset}, reschedule offset {reschedule_offset}, result: {final_date}")
            return final_date
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error calculating rescheduled date: {str(e)}")
            return datetime.today().strftime(date_format)

    # -------------------- Header Modification Methods --------------------

    def replace_headers_based_on_selection(self) -> Dict[str, str]:
        """
        Get headers for the currently selected channel.
        
        Returns:
            dict: Headers for the current channel
        """
        try:
            current_channel_name: Optional[str] = self.local_store.get_value(EnumConstants.LOCAL_CONFIG_CURRENT_CHANNEL)
            
            if not current_channel_name:
                if self.logger:
                    self.logger.log_debug("No current channel found in local store")
                return {}
                
            if self.logger:
                self.logger.log_info(f"Getting headers for channel: {current_channel_name}")
            
            all_headers: Optional[Dict[str, Dict[str, str]]] = self.global_store.get_value(EnumConstants.GLOBAL_CONFIG_HEADER_MAP)
            if not all_headers:
                if self.logger:
                    self.logger.log_debug("No headers configuration found in global store")
                return {}
                
            new_headers: Optional[Dict[str, str]] = all_headers.get(current_channel_name)
            if not new_headers:
                error_msg = f"Headers not found for channel: {current_channel_name}"
                if self.logger:
                    self.logger.log_error(error_msg)
                raise FileNotFoundError(f"Ooops looks like the channel header is missing!! {current_channel_name}")
            
            active_language: Optional[str] = self.global_store.get_value(EnumConstants.ACTIVE_LANGUAGE)
            if active_language and "Language" in new_headers:
                if self.logger:
                    self.logger.log_info(f"Setting active language in headers: {active_language}")
                new_headers["Language"] = active_language
                
            if self.logger:
                self.logger.log_debug(f"Using headers for channel {current_channel_name}: {new_headers}")
            return new_headers
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error getting headers for channel: {str(e)}")
            print("Ooops looks like the channel file is missing!! ")
            return {}
            
    # -------------------- Request Component Update Methods --------------------

    def update_request_components(self, request_name: str, url: str, headers: Dict[str, str], payload: Dict, query_params: Dict) -> Tuple[str, Dict[str, str], Dict, Dict]:
        """
        Replace placeholders in extracted request components with stored values.
        
        Args:
            request_name (str): Name of the request to process
            url (str): Original URL
            headers (dict): Original headers
            payload (dict): Original payload
            query_params (dict): Original query parameters
            
        Returns:
            tuple: (modified_url, modified_headers, modified_payload, modified_query_params)
        """
        if not request_name:
            if self.logger:
                self.logger.log_debug("No request name provided for updating components")
            return url, headers, payload, query_params
            
        if self.logger:
            self.logger.log_info(f"Updating request components for: {request_name}")
        
        try:
            dependencies: Dict = self.load_dependencies()
            
            # Apply basic URL transformations
            if(self.global_store.get_value("env_data").get("modify_request")):
                url = self.replace_doj_in_url(url, request_name)
                headers = self.replace_headers_based_on_selection()
            else:
                if not self.local_store.get_value(EnumConstants.LOCAL_CONFIG_DOJ):
                    date_match = re.search(r'\d{4}-\d{2}-\d{2}', url)
                    if date_match:
                        date = date_match.group()
                        self.local_store.set_value(EnumConstants.LOCAL_CONFIG_DOJ, date)

            url = self.replace_base_url(url, request_name)

            if request_name not in dependencies:
                if self.logger:
                    self.logger.log_info(f"No dependencies found for request: {request_name}")
                return url, headers, payload, query_params

            dependency: Dict = dependencies[request_name]
            if self.logger:
                self.logger.log_debug(f"Found dependency configuration for {request_name}")
            
            ## take the input and index 
            self.custom_input_data = self.local_store.get_value(EnumConstants.CUSTOM_INPUT_DATA)
            self.custom_curr_idx = self.local_store.get_value(EnumConstants.CUSTOM_DATA_CURR_IDX)
            # Handle path parameters if specified in input
            custom_path_input = None
            if self.custom_input_data:
                custom_path_input: Optional[Dict] = self.custom_input_data.get(request_name,{}).get(self.custom_curr_idx,{}).get("path_params",None)
            # Handle path parameters if specified
            if dependency.get("replace_path_params"):
                if self.logger:
                    self.logger.log_info(f"Replacing path parameters for {request_name}")
                url = self.process_path_params(request_name)
            elif custom_path_input:
                if self.logger:
                    self.logger.log_info(f"Using custom path parameters for {request_name}")
                url = self.process_custom_path_params(custom_path_input,url=url,request_name=request_name)

            # Apply additional URL transformations
            if(self.global_store.get_value("env_data").get("modify_request")):  
                url = self.replace_doj_in_url(url, request_name)
            url = self.replace_base_url(url, request_name)

            # Process operations based on dependency configuration
            if EnumConstants.REPLACE in dependency:
                self._process_locations(dependency, request_name, EnumConstants.REPLACE, 
                                    query_params, headers, payload)
            elif EnumConstants.STORE in dependency:
                self._process_locations(dependency, request_name, EnumConstants.STORE, 
                                    query_params, headers, payload)

            if self.logger:
                self.logger.log_info(f"Completed updating request components for: {request_name}")
            return url, headers, payload, query_params
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error updating request components for {request_name}: {str(e)}")
            return url, headers, payload, query_params

    def _process_locations(self, dependency: Dict, request_name: str, operation_type: str,
                        query_params: Dict, headers: Dict[str, str], payload: Dict) -> Tuple[Dict, Dict[str, str], Dict]:
        """
        Process different locations (query, header, payload) based on the operation type.
        
        Args:
            dependency (Dict): The dependency configuration
            request_name (str): Name of the request
            operation_type (str): Type of operation (REPLACE or STORE)
            query_params (Dict): Query parameters
            headers (Dict[str, str]): Headers
            payload (Dict): Payload
            
        Returns:
            Tuple[Dict, Dict[str, str], Dict]: Updated query_params, headers, and payload
        """
        locations: list = dependency[operation_type].get(EnumConstants.LOCATION, [])
        if self.logger:
            self.logger.log_debug(f"{operation_type.capitalize()} values in locations: {locations}")
        
        # Create a mapping of location types to their data and processing logic
        location_handlers = {
            EnumConstants.QUERY_LOCATION: (query_params, "query_params"),
            EnumConstants.HEADER_LOCATION: (headers, "headers"),
            EnumConstants.PAYLOAD_LOCATION: (payload, "payload")
        }
        
        # Process each location if it's in the specified locations
        for location_type, (data, description) in location_handlers.items():
            if location_type in locations and data:
                if self.logger:
                    self.logger.log_info(f"{operation_type.capitalize()} values in {description}")
                
                if operation_type == EnumConstants.REPLACE:
                    # For replace operation, update the data if new values are returned
                    new_data = self.dependency_manager.extract_values(data, request_name, operation_type)
                    if new_data:
                        if location_type == EnumConstants.QUERY_LOCATION:
                            query_params = new_data
                        elif location_type == EnumConstants.HEADER_LOCATION:
                            headers = new_data
                        elif location_type == EnumConstants.PAYLOAD_LOCATION:
                            payload = new_data
                else:  # STORE operation
                    # For store operation, just extract and store values
                    self.dependency_manager.extract_values(data, request_name, operation_type)
        
        return query_params, headers, payload
    

    def process_custom_path_params(self,path_input:Optional[Dict],url:str, request_name: str) -> str:
        """
        Replace path parameters dynamically using values from custom Input.
        
        Args:
            path_input (Optional[Dict]): Custom input data for path parameters
            url (str) : url of the request
            request_name (str): Name of the request to process
            
        Returns:
            str: URL with path parameters replaced
        """
        if not request_name:
            if self.logger:
                self.logger.log_debug("No request name provided for path parameter processing")
            return f"{self.base_url}/unknown"
            
            
        try:
            api_path: str = url
            if self.logger:
                self.logger.log_debug(f"Processing path parameters for {request_name}, template: {api_path}")


            for param in api_path.split("/{")[1:]:
                param_name: str = param.split("}")[0]
                value = path_input.get(param_name,None)
                
                if value is not None:
                    if self.logger:
                        self.logger.log_debug(f"Replacing path parameter {param_name} with value {value}")
                    api_path = api_path.replace(f"{{{param_name}}}", str(value))
                else:
                    if self.logger:
                        self.logger.log_debug(f"Value for path parameter {param_name} not found in local store")

            
            if self.logger:
                self.logger.log_info(f"Generated URL with path parameters: {api_path}")
            return api_path
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error processing path parameters for {request_name}: {str(e)}")
            return f"{self.base_url}/{request_name}"
        


    def process_path_params(self, request_name: str) -> str:
        """
        Replace path parameters dynamically using values from LocalStore.
        
        Args:
            request_name (str): Name of the request to process
            
        Returns:
            str: URL with path parameters replaced
        """
        if not request_name:
            if self.logger:
                self.logger.log_debug("No request name provided for path parameter processing")
            return f"{self.base_url}/unknown"
            
        if not self.path_config:
            if self.logger:
                self.logger.log_debug("No path configuration available")
            return f"{self.base_url}/{request_name}"
            
        try:
            if request_name not in self.path_config:
                error_msg = f"API '{request_name}' not found in path_config.json"
                if self.logger:
                    self.logger.log_error(error_msg)
                raise ValueError(error_msg)

            api_path: str = self.path_config[request_name]
            if self.logger:
                self.logger.log_debug(f"Processing path parameters for {request_name}, template: {api_path}")

            for param in api_path.split("/{")[1:]:
                param_name: str = param.split("}")[0]
                value: Optional[str] = self.local_store.get_value(param_name)
                
                if value is not None:
                    if self.logger:
                        self.logger.log_debug(f"Replacing path parameter {param_name} with value {value}")
                    api_path = api_path.replace(f"{{{param_name}}}", str(value))
                else:
                    if self.logger:
                        self.logger.log_debug(f"Value for path parameter {param_name} not found in local store")

            full_url: str = f"{self.base_url}{api_path}"
            if self.logger:
                self.logger.log_info(f"Generated URL with path parameters: {full_url}")
            return full_url
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error processing path parameters for {request_name}: {str(e)}")
            return f"{self.base_url}/{request_name}"
    # -------------------- Dependency Management Methods --------------------

    def load_dependencies(self) -> Dict:
        """
        Load dependencies configuration from JSON file.
        
        Returns:
            dict: Dependencies configuration or empty dict on failure
        """
        try:
            dependencies_file: Optional[str] = self.local_store.get_value(EnumConstants.LOCAL_CONFIG_MERGED_CONFIG_PATH)
            
            if not dependencies_file:
                if self.logger:
                    self.logger.log_debug("No merged config path found in local store")
                return {}
                
            if self.logger:
                self.logger.log_info(f"Loading dependencies from: {dependencies_file}")
            dependencies : Dict = read_json_file(dependencies_file)
            if self.logger:
                self.logger.log_debug(f"Loaded {len(dependencies)} dependencies")
            return dependencies
                
        except FileNotFoundError:
            if self.logger:
                self.logger.log_error(f"Dependencies file not found")
            print("Dependencies file not found.")
            return {}
            
        except json.JSONDecodeError as e:
            if self.logger:
                self.logger.log_error(f"Invalid JSON in dependencies file: {str(e)}")
            return {}
            
        except Exception as e:
            if self.logger:
                self.logger.log_error(f"Error loading dependencies: {str(e)}")
            print(f"Error loading dependencies: {e}")
            return {}