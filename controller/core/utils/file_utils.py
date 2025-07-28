import json
import os
from pathlib import Path
from copy import deepcopy
import shutil
from typing import Any, Dict
import yaml

def cleanup_logs() -> None:
    """Delete the logs directory."""
    try:
        LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
        if os.path.exists(LOG_DIR) and os.path.isdir(LOG_DIR):
            shutil.rmtree(LOG_DIR)
        print(f"✅ Deleted previous logs!!!")
    except Exception as e:
        print(f"⚠️ Error during log cleanup: {e}")

def cleanup_merge_util_reports() ->None:
    """Delete the logs directory."""
    try:
        REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "reporting","util_reports")
        if os.path.exists(REPORT_DIR) and os.path.isdir(REPORT_DIR):
            shutil.rmtree(REPORT_DIR)
        print(f"✅ Deleted previous report dir!!!")
    except Exception as e:
        print(f"⚠️ Error during report dir cleanup: {e}")

def delete_file(file_path: str) -> bool:
    """
    Delete a file given its path.
    
    Args:
        file_path (str): The path to the file that needs to be deleted
        
    Returns:
        bool: True if the file was successfully deleted, False otherwise
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        else:
            print(f"The file {file_path} does not exist.")
            return False
    except Exception as e:
        print(f"⚠️ Error occurred while deleting the file: {e}")
        return False

def read_yaml_file(file_path: str) -> Dict:
    """
    Reads and returns the content of a YAML file.
    
    Args:
        file_path (str): Path to the YAML file.
    
    Returns:
        dict: Parsed YAML content or an empty dictionary on failure.
    """
    
    if not os.path.exists(file_path):
        print(f"⚠️ Warning: {file_path} not found.")
        return {}
    
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return yaml.safe_load(file) or {}
    except yaml.YAMLError as e:
        print(f"⚠️ Error reading {file_path}: {e}")
        return {}
    except Exception as e:
        print(f"⚠️ Unexpected error while reading {file_path}: {e}")
        return {}

def read_json_file(file_path: str) -> Dict:
    """
    Reads and returns the content of a JSON file.
    
    Args:
        file_path (str): Path to the JSON file.
    
    Returns:
        dict: Parsed JSON content or an empty dictionary on failure.
    """
    if not os.path.exists(file_path):
        print(f"⚠️ Warning: {file_path} not found.")
        return {}
    
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as e:
        print(f"⚠️ Error reading {file_path}: {e}")
        return {}
    except Exception as e:
        print(f"⚠️ Unexpected error while reading {file_path}: {e}")
        return {}


def read_file(file_path: str) -> str:
    """
    Reads and returns the content of a text or HTML file as a string.

    Args:
        file_path (str): Path to the file.

    Returns:
        str: File content as string or empty string on failure.
    """
    if not os.path.exists(file_path):
        print(f"⚠️ Warning: {file_path} not found.")
        return ""
    
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as e:
        print(f"⚠️ Unexpected error while reading {file_path}: {e}")
        return ""

def get_config_path() -> Path:
    """
    Dynamically finds the 'configs/config.json' path from any script location.
    
    Returns:
        Path: Path object pointing to the config.json file.
    
    Raises:
        FileNotFoundError: If the config.json file is not found.
    """
    try:
        current_path = Path(__file__).resolve()
        chainapi_root = current_path.parents[2]  # Go 2 levels up
        config_path = chainapi_root / "configs" / "config.json"

        if not config_path.exists():
            raise FileNotFoundError(f"⚠️ Config file not found: {config_path}")
        return config_path
    except Exception as e:
        raise RuntimeError(f"⚠️ Error locating config path: {e}")


def load_json(file_path: str) -> Dict:
    """
    Loads a JSON file.
    
    Args:
        file_path (str): Path to the JSON file.
    
    Returns:
        dict: Parsed JSON content or an empty dictionary on failure.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"⚠️ File not found: {file_path}")
        return {}
    except json.JSONDecodeError as e:
        print(f"⚠️ Invalid JSON in file {file_path}: {e}")
        return {}
    except Exception as e:
        print(f"⚠️ Unexpected error while loading JSON file {file_path}: {e}")
        return {}


def get_folder_root_path() -> str:
    """
    Returns the grandparent folder of the current file.
    
    Returns:
        str: Absolute path to the grandparent folder.
    """
    try:
        current_file_path = os.path.abspath(__file__)
        root_path = os.path.abspath(os.path.join(current_file_path, '..', '..', '..', '..'))
        return root_path
    except Exception as e:
        print(f"⚠️ Error determining folder root path: {e}")
        return ""


def write_file(file_path: str, content: Any) -> None:
    """
    Write content to a file in JSON format.
    
    Args:
        file_path (str): Path to the file.
        content (Any): Content to write to the file.
    """
    try:
        with open(file_path, 'w', encoding="utf-8") as f:
            json.dump(content, f, indent=4)
    except Exception as e:
        print(f"⚠️ Error writing to file {file_path}: {e}")

def write_html_file(file_path: str, content: Any) -> None:
    """
    Write content to a file in JSON format.
    
    Args:
        file_path (str): Path to the file.
        content (Any): Content to write to the file.
    """
    try:
        with open(file_path, 'w', encoding="utf-8") as f:
            f.write(content)
    except Exception as e:
        print(f"⚠️ Error writing to file {file_path}: {e}")


def get_file_root_path() -> str:
    """
    Returns the parent folder of the current file.
    
    Returns:
        str: Absolute path to the parent folder.
    """
    try:
        current_file_path = os.path.abspath(__file__)
        root_path = os.path.abspath(os.path.join(current_file_path, '..', '..'))
        return root_path
    except Exception as e:
        print(f"⚠️ Error determining file root path: {e}")
        return ""


def merge_configs(parent_config: Dict, child_config: Dict) -> Dict:
    """
    Merge two configuration dictionaries, with child values overriding parent values
    where keys overlap, and preserving unique keys from both configurations.
    
    Args:
        parent_config (dict): Parent configuration dictionary.
        child_config (dict): Child configuration dictionary.
    
    Returns:
        dict: Merged configuration dictionary.
    """
    try:
        merged_config = deepcopy(parent_config)
        for key, value in child_config.items():
            if key in merged_config and isinstance(merged_config[key], dict) and isinstance(value, dict):
                merged_config[key] = merge_configs(merged_config[key], value)
            else:
                merged_config[key] = deepcopy(value)
        return merged_config
    except Exception as e:
        print(f"⚠️ Error merging configurations: {e}")
        return {}


def cleanup_merged_config(file_path: str) -> None:
    """
    Helper function to clean up the merged config file.
    
    Args:
        file_path (str): Path to the merged config file.
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"⚠️ Warning: Failed to delete merged config file: {e}")


def create_and_merge_configs(parent_config: Dict, child_path: str, merge_file_path: str) -> None:
    """
    Create and merge configurations from a parent config and a child config file.
    
    Args:
        parent_config (dict): Parent configuration dictionary.
        child_path (str): Path to the child configuration file.
        merge_file_path (str): Path to save the merged configuration file.
    """
    try:
        child_config = load_json(child_path)
        merged_data = merge_configs(parent_config, child_config)
        write_file(merge_file_path, merged_data)
    except Exception as e:
        print(f"⚠️ Error creating and merging configurations: {e}")

