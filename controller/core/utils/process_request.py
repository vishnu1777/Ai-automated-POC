import requests
from typing import Optional, Tuple, Dict, Any, Union
import time
from requests.exceptions import Timeout, ConnectionError, RequestException, HTTPError, TooManyRedirects
import json
def get_url_response(
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    query_params: Optional[Dict[str, Any]] = None,
    payload: Optional[Dict[str, Any]] = None,
    timeout_seconds: int = 30,
    verify_ssl: bool = True
) -> Dict[str, Any]:
    """
    Send HTTP requests dynamically based on the provided method and include complete response information.
    
    This function handles various HTTP methods and provides detailed response data including
    status codes, response times, headers, and parsed content. It also handles exceptions 
    gracefully with detailed error reporting.

    Args:
        method (str): HTTP method (e.g., "get", "post", "put", "delete", "patch").
        url (str): Target URL for the HTTP request.
        headers (Dict[str, str], optional): Request headers to be included in the request.
        query_params (Dict[str, Any], optional): URL query parameters.
        payload (Dict[str, Any], optional): Request body payload (for POST, PUT, PATCH).
        timeout_seconds (int, optional): Request timeout in seconds. Defaults to 30.
        verify_ssl (bool, optional): Whether to verify SSL certificates. Defaults to True.

    Returns:
        Dict[str, Any]: Enhanced response object containing:
            - status (str): "success" or "failed"
            - status_code (int): HTTP status code (e.g., 200, 404)
            - elapsed_time (float): Request duration in seconds
            - data (Union[Dict, str]): Parsed JSON response or raw text content
            - error (Optional[str]): Error message if request failed
            - headers (Dict): Response headers
    
    Raises:
        No exceptions are raised as they are caught and included in the response object.
    """
    response_result = {
        "status": "failed",  # Default status
        "status_code": None,
        "elapsed_time": None,
        "data": None,
        "error": None,
        "headers": None,
        "request_timestamp": time.time()
    }
    
    start_time = time.time()
    
    try:
        # Normalize method to lowercase for case-insensitive comparison
        http_method = method.lower().strip()
        http_response = None
        
        # Select the appropriate HTTP method
        if http_method == "post":
            http_response = requests.post(
                url, 
                headers=headers, 
                json=payload, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "get":
            http_response = requests.get(
                url, 
                headers=headers, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "delete":
            http_response = requests.delete(
                url, 
                headers=headers, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "patch":
            http_response = requests.patch(
                url, 
                headers=headers, 
                json=payload, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "put":
            http_response = requests.put(
                url, 
                headers=headers, 
                json=payload, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "head":
            http_response = requests.head(
                url, 
                headers=headers, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        elif http_method == "options":
            http_response = requests.options(
                url, 
                headers=headers, 
                params=query_params,
                timeout=timeout_seconds,
                verify=verify_ssl
            )
        else:
            response_result["error"] = f"Unsupported HTTP method: {method}"
            response_result["elapsed_time"] = time.time() - start_time
            return response_result

        # Record response metadata regardless of success/failure
        response_result["status_code"] = http_response.status_code
        response_result["elapsed_time"] = http_response.elapsed.total_seconds()
        response_result["headers"] = dict(http_response.headers)
        
        # Try to parse JSON response
        try:
            response_result["data"] = http_response.json()
        except ValueError:
            # If not JSON, store text content
            response_result["data"] = http_response.text
        
        # Determine if the request was successful based on status code
        if 200 <= http_response.status_code < 300:
            response_result["status"] = "success"
        else:
            http_response.raise_for_status()  # Raise HTTPError for bad status codes
            
    except Timeout as timeout_error:
        response_result["error"] = f"Request timeout: {str(timeout_error)}"
        response_result["elapsed_time"] = time.time() - start_time
        
    except ConnectionError as connection_error:
        response_result["error"] = f"Connection error: {str(connection_error)}"
        response_result["elapsed_time"] = time.time() - start_time
        
    except HTTPError as http_error:
        response_result["error"] = f"HTTP error: {str(http_error)}"
        # Note: status_code and headers are already set from the response
        
    except TooManyRedirects as redirect_error:
        response_result["error"] = f"Too many redirects: {str(redirect_error)}"
        response_result["elapsed_time"] = time.time() - start_time
        
    except RequestException as request_error:
        response_result["error"] = f"Request exception: {str(request_error)}"
        response_result["elapsed_time"] = time.time() - start_time
        
    except json.JSONDecodeError as json_error:
        response_result["error"] = f"JSON parsing error: {str(json_error)}"
        # Note: other response data is still available
        
    except Exception as unexpected_error:
        response_result["error"] = f"Unexpected error: {str(unexpected_error)}"
        response_result["elapsed_time"] = time.time() - start_time
        
    return response_result