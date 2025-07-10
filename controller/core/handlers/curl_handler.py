import os
import re
from typing import Optional, Tuple, Dict, Any
from manager.logger_manager import LoggerManager
from handlers.curl import CURL
from utils.global_store import GlobalStore, LocalStore
from utils.process_request import get_url_response
from handlers.request_modifier import RequestModifier
from utils.file_utils import read_file
from registry.orchestratror import Orchestrator
from manager.dependency_manager import DependencyManager
from utils import error_handling
from validators.test_manager import TestAPIValidation
from constants.framework_constants.all_configs import LocalConfigKey,GlobalConfigKey,PathEnum
from processors._online_booking_handler import PIOnlineBookingHandler
from processors.ai.services.validation_generator import ValidationGenerator
class EnumConstants:
    # Global Config Keys
    BASE_URL = GlobalConfigKey.BASE_URL.value
    REGION_PATH = GlobalConfigKey.REGION_PATH.value

    # Local Config Keys
    SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value

    # Path Enum
    SCHEMA = PathEnum.SCHEMA.value

    # Request process Enum
    EXTRACTION_KEYS = ["data","headers"]

class CurlHandler:
    """Handles execution of curl requests with environment URL updates."""

    def __init__(self) -> None:
        self.global_store: GlobalStore = GlobalStore()
        self.local_store: LocalStore = LocalStore()
        self.orchestrator: Orchestrator = Orchestrator()
        self.base_url: str = self.global_store.get_value(EnumConstants.BASE_URL)  # Base URL for requests
        self.logger: LoggerManager = LoggerManager(self.__class__.__name__)
        self.schema_path: str = os.path.join(self.global_store.get_value(EnumConstants.REGION_PATH), EnumConstants.SCHEMA)
        self.test_obj: TestAPIValidation = TestAPIValidation(self.orchestrator, self.schema_path)
        self.scenario_path: str = self.local_store.get_value(EnumConstants.SCENARIO_PATH)
        self.request_modifier: RequestModifier = RequestModifier(self.scenario_path)
        self.curlObj: CURL = CURL()
        self.dependency_manager: DependencyManager = DependencyManager()
        self.is_pi_online_booking_enabled: bool = self.global_store.get_value("env_data").get("online_payment", {}).get("enabled", False)
        self.PI_TO_USE =  self.global_store.get_value("env_data").get("online_payment").get("use", "CC") if self.is_pi_online_booking_enabled else None
        self.pi_online_booking_handler: PIOnlineBookingHandler = PIOnlineBookingHandler(self.PI_TO_USE,self.global_store.get_value("selected_region"))

    def clean_curl_command(self, curl_command: str) -> str:
        """
        Cleans up a cURL command by removing backslashes and extra spaces.

        Args:
            curl_command (str): The raw cURL command.

        Returns:
            str: The cleaned cURL command.
        """
        curl_command = curl_command.replace("\\\\", "").replace("\\", "")
        curl_command = re.sub(r'\s+', ' ', curl_command).strip()  # Replace multiple spaces/newlines
        return curl_command
    

    def extract_all_dependencies(self, response: Dict[str, Any], request_name: str):
        """
        Extracts dependency values from specified sections of an API response.

        This method iterates through predefined keys (e.g., "data", "headers") listed in 
        `EnumConstants.EXTRACTION_KEYS` and extracts dependency values from each corresponding
        section in the response, if present.

        Args:
            response (Dict[str, Any]): The full API response containing various sections such as "data", "headers", etc.
            request_name (str): The identifier for the request, used for organizing extracted values.

        Example:
            If `EnumConstants.EXTRACTION_KEYS = ["data", "headers"]` and the response is:
            {
                "data": {"token": "abc123"},
                "headers": {"Set-Cookie": "sessionId=xyz"}
            }
            This method will extract values from both "data" and "headers" sections.

        Returns:
            None
        """
        for key in EnumConstants.EXTRACTION_KEYS:
            if key in response:
                self.dependency_manager.extract_values(response[key], request_name,"store")


    def get_curl_command(self, curl_path: str) -> Optional[str]:
        """
        Reads a .curl file and returns the cleaned cURL command.

        Args:
            curl_path (str): Path to the .curl file.

        Returns:
            Optional[str]: The cleaned cURL command, or None if the file is not found.
        """
        try:
            curl_command = read_file(curl_path)
            return self.clean_curl_command(curl_command).replace("\\", "")
        except FileNotFoundError:
            self.logger.log_error(f"File {curl_path} not found.")
            return None

    def execute_curl(self, curl_path: str, method: str, request_name: str) -> Optional[Dict[str, Any]]:
        """
        Reads, modifies, and executes a .curl request.

        Args:
            curl_path (str): Path to the .curl file.
            method (str): HTTP method (e.g., GET, POST).
            request_name (str): Name of the request.

        Returns:
            Optional[Dict[str, Any]]: The response from the executed request, or None if an error occurs.
        """
        response: Optional[Dict[str, Any]] = None  # Initialize response to avoid UnboundLocalError
        try:
            curl_command = self.get_curl_command(curl_path)
            if not curl_command:
                return None

            # Extract components from the cURL command
            url, headers, payload, query_params = self.curlObj.extract_curl_components(curl_command)
            new_headers = {key.rstrip(';'): value for key, value in headers.items()}

            # Update request components
            url, new_headers, payload, query_params = self.request_modifier.update_request_components(
                    request_name, url, new_headers, payload, query_params
                )

            # Log the modified cURL command
            self.logger.log_info(f"curl for {request_name} -> {self.curlObj.generateCurl(method, url, new_headers, payload, query_params)}")

            # Execute the request and get the response
            response = get_url_response(method, url, new_headers, query_params, payload)
            # Extract dependency values from the response
            # For PI booking
            if(self.is_pi_online_booking_enabled and "payment" in request_name.lower()):
                self.pi_online_booking_handler.process_online_booking_request(res=response,payload=payload)
            else:# For other requests                
                self.extract_all_dependencies(response=response,request_name=request_name)
            print("store->",self.local_store.get_all_values())
            self.logger.log_info(f"response for {request_name} -> {response}")
            
            # Validate the response 1. genereate validation for first pass if enabled else validate tests
            if self.global_store.get_value("env_data").get("enable_ai_test_generation"):
                gen_validation:ValidationGenerator = ValidationGenerator()
                print(gen_validation.create_validation_template(response["data"],request_name=request_name))
            else:
                self.test_obj.test(response["data"], request_name)

            return response
        except Exception as e:
            if response is not None:
                error_handling.set_status_failed(response)
            self.logger.log_error(f"Unexpected error while executing in execute_curl method -> {curl_path}: {str(e)}")
            return None
