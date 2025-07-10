import re
import json
import os
from urllib.parse import urlparse, parse_qs
from utils.file_utils import *
from typing import Optional,Union

class CURL:
    """
    A class for extracting and processing components from cURL commands.
    This class provides functionality to parse cURL commands, extract headers,
    URLs, payloads, and query parameters, and save them to appropriate files.
    """

    def extract_query_params(self, curl_command: str) -> dict:
        """
        Extract query parameters from a cURL command.

        Args:
            curl_command (str): The cURL command to parse.

        Returns:
            dict: A dictionary of query parameters.
        """
        try:
            url_match = re.search(r"curl --location '([^']+)'", curl_command)
            if url_match:
                url = url_match.group(1)
                parsed_url = urlparse(url)

                if not parsed_url.query:
                    return {}

                return {k: v[0] if len(v) == 1 else v for k, v in parse_qs(parsed_url.query).items()}
            return {}
        except Exception as e:
            print(f"⚠️ Error extracting query parameters: {e}")
            return {}

    def generateCurl(self, responseType: str, requestUrl: str, headers: dict, payload: dict, query_params: dict, max_tries: int = 3) -> str:
        """
        Generate a cURL command from the given components.

        Args:
            responseType (str): The HTTP method (e.g., "post", "put").
            requestUrl (str): The request URL.
            headers (dict): The request headers.
            payload (dict): The request payload.
            max_tries (int): Maximum number of retries (default: 3).

        Returns:
            str: The generated cURL command.
        """
        try:
            headers_str = ' '.join(['-H "{}: {}"'.format(k, v) for k, v in headers.items()])
            query_params_str = '&'.join(['{}={}'.format(k, v) for k, v in query_params.items()]) if len(query_params)>0 else None
            data_str = json.dumps(payload).replace('\\', '')

            if responseType in ("post", "put"):
                curl_command = f"curl --location '{requestUrl}?{query_params_str}' {headers_str} --data '{data_str}'" if query_params_str!=None else f"curl --location '{requestUrl}' {headers_str} --data '{data_str}'"
            else:
                curl_command = f"curl --location '{requestUrl}?{query_params_str}' {headers_str}"

            return curl_command
        except Exception as e:
            print(f"⚠️ Error generating cURL command: {e}")
            return ""

    def extract_headers(self, curl_command: str) -> dict:
        """
        Extract headers from a cURL command.

        Args:
            curl_command (str): The cURL command to parse.

        Returns:
            dict: A dictionary of header key-value pairs.
        """
        try:
            headers = {}
            curl_command = curl_command.replace("\\", "")
            header_matches = re.findall(r'-(?:H|header)\s+[\'"]?([^\'"]+)[\'"]?', curl_command)

            for header in header_matches:
                if ":" in header:
                    key, value = header.split(":", 1)
                    headers[key.strip()] = value.strip()
                else:
                    headers[header.strip()] = ""

            return headers
        except Exception as e:
            print(f"⚠️ Error extracting headers: {e}")
            return {}

    def extract_payload(self, curl_command: str) -> Optional[Union[dict, str]]:
        """
        Extracts the payload from a cURL command, handling both --data and --data-raw.

        Args:
            curl_command (str): The cURL command to parse.

        Returns:
            dict or str or None: Parsed JSON if valid, otherwise raw string, or None if not found.
        """
        try:
            match = re.search(r"--data(?:-raw)?\s+'([^']+)'|--data(?:-raw)?\s+\"([^\"]+)\"", curl_command)
            if match:
                payload_str = match.group(1) or match.group(2)
                payload_str = payload_str.strip("\"")

                try:
                    return json.loads(payload_str)
                except json.JSONDecodeError:
                    return payload_str
            return None
        except Exception as e:
            print(f"⚠️ Error extracting payload: {e}")
            return None

    def extract_url(self, curl_command: str) -> str:
        """
        Extract the base URL from a cURL command.

        Args:
            curl_command (str): The cURL command to parse.

        Returns:
            str: The base URL.
        """
        try:
            url_match = re.search(r"'(http[s]?://.*?)'", curl_command)
            url = url_match.group(1) if url_match else ''
            parsed_url = urlparse(url)
            base_url = parsed_url.scheme + "://" + parsed_url.netloc + parsed_url.path
            return base_url
        except Exception as e:
            print(f"⚠️ Error extracting URL: {e}")
            return ""

    def extract_curl_components(self, curl_command: str) -> tuple:
        """
        Extract all components from a cURL command.

        Args:
            curl_command (str): The cURL command to parse.

        Returns:
            tuple: (base_url, headers, payload, query_params)
        """
        try:
            base_url = self.extract_url(curl_command)
            headers = self.extract_headers(curl_command)
            payloads = self.extract_payload(curl_command)
            query_params = self.extract_query_params(curl_command)

            return base_url, headers, payloads, query_params
        except Exception as e:
            print(f"⚠️ Error extracting cURL components: {e}")
            return "", {}, None, {}

    def save_to_file(self, data: str, filename: str) -> None:
        """
        Save data to a file.

        Args:
            data (str): Data to save.
            filename (str): Path to the output file.
        """
        try:
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            write_file(filename, data)
        except Exception as e:
            print(f"⚠️ Error saving to file {filename}: {e}")

    def save_headers_to_json(self, headers: dict, folder_path: str, scenario_name: str) -> None:
        """
        Save headers to a JSON file.

        Args:
            headers (dict): Headers to save.
            folder_path (str): Path to the folder where headers.json will be saved.
            scenario_name (str): Scenario name for the file.
        """
        try:
            os.makedirs(folder_path, exist_ok=True)
            header_file = os.path.join(folder_path, f"headers_{scenario_name}.json")
            write_file(header_file, headers)
        except Exception as e:
            print(f"⚠️ Error saving headers to JSON: {e}")

    def save_payload_to_json(self, payload: dict, folder_path: str, scenario_name: str) -> None:
        """
        Save payload to a JSON file.

        Args:
            payload (dict): Payload data to save.
            folder_path (str): Path to the folder where payload.json will be saved.
            scenario_name (str): Scenario name for the file.
        """
        try:
            os.makedirs(folder_path, exist_ok=True)
            payload_file = os.path.join(folder_path, f"payload_{scenario_name}.json")
            write_file(payload_file, payload)
        except Exception as e:
            print(f"⚠️ Error saving payload to JSON: {e}")

    def save_query_to_json(self, query: dict, folder_path: str, scenario_name: str) -> None:
        """
        Save query parameters to a JSON file.

        Args:
            query (dict): Query parameters to save.
            folder_path (str): Path to the folder where query.json will be saved.
            scenario_name (str): Scenario name for the file.
        """
        try:
            os.makedirs(folder_path, exist_ok=True)
            query_file = os.path.join(folder_path, f"query_{scenario_name}.json")
            write_file(query_file, query)
        except Exception as e:
            print(f"⚠️ Error saving query parameters to JSON: {e}")

    def save_url_to_txt(self, url: str, folder_path: str, scenario_name: str) -> None:
        """
        Save URL to a text file.

        Args:
            url (str): URL to save.
            folder_path (str): Path to the folder where url.txt will be saved.
            scenario_name (str): Scenario name for the file.
        """
        try:
            os.makedirs(folder_path, exist_ok=True)
            url_file = os.path.join(folder_path, f"url_{scenario_name}.txt")
            write_file(url_file, url)
        except Exception as e:
            print(f"⚠️ Error saving URL to text file: {e}")

    def saveAllFiles(self, headers: dict, payload: dict, query_params: dict, url: str, scenario_name: str) -> None:
        """
        Save URL, headers, payload, and query parameters to specific folders.

        Args:
            headers (dict): Headers to save.
            payload (dict): Payload data to save.
            query_params (dict): Query parameters to save.
            url (str): URL to save.
            scenario_name (str): Scenario name for the files.
        """
        try:
            controller_path = get_file_root_path()
            self.save_headers_to_json(headers, os.path.join(controller_path, "tempStorage", "headers"), scenario_name)
            self.save_payload_to_json(payload, os.path.join(controller_path, "tempStorage", "payloads"), scenario_name)
            self.save_query_to_json(query_params, os.path.join(controller_path, "tempStorage", "query"), scenario_name)
            self.save_url_to_txt(url, os.path.join(controller_path, "tempStorage", "url"), scenario_name)
        except Exception as e:
            print(f"⚠️ Error saving all files: {e}")