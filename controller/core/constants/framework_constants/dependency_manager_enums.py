from enum import Enum
class ProcessingType(Enum):
    """
    Enum for different processing types used in DependencyManager.
    
    Attributes:
        QUERY_BASED: For paths containing query parameter extraction
        DIRECT_VALUES: For paths referencing top-level response properties
        OBJECT_LIST: For paths referencing nested objects in arrays
    """
    QUERY_BASED = "QUERY_BASED"
    DIRECT_VALUES = "DIRECT_VALUES"
    OBJECT_LIST = "OBJECT_LIST"

class StrategyType(Enum):
    """
    Enum for strategy types used in extraction processes.
    
    Attributes:
        DEFAULT: Basic strategy with no special handling
        UNIQUE_VALUES: Strategy that ensures only unique values are processed
    """
    DEFAULT = "DEFAULT"
    UNIQUE_VALUES = "UNIQUE_VALUES"

class DateFormat(Enum):
    """
    Enum for supported date formats with their regex patterns.
    
    Each enum value is a tuple of (format_string, regex_pattern)
    """
    LONG_DATE = ("%d %B %Y", r"\b\d{2} [A-Za-z]+ \d{4}\b")       # Example: "25 December 2023"
    DASH_DATE = ("%d-%m-%Y", r"\b\d{2}-\d{2}-\d{4}\b")           # Example: "25-12-2023"
    SLASH_DATE = ("%d/%m/%Y", r"\b\d{2}/\d{2}/\d{4}\b")          # Example: "25/12/2023"
    MONTH_FIRST = ("%B %d, %Y", r"\b[A-Za-z]+ \d{2}, \d{4}\b")   # Example: "December 25, 2023"
    SHORT_DATE = ("%d-%b-%Y", r"\b\d{2}-[A-Za-z]{3}-\d{4}\b")    # Example: "25-Dec-2023"
    ISO_DATE = ("%Y-%m-%d", r"\b\d{4}-\d{2}-\d{2}\b")            # Example: "2025-06-25"

class PathNotation(Enum):
    """
    Enum for common path notation patterns used in JSON path parsing.
    """
    JSON_PATH_PREFIX = "$."
    ARRAY_WILDCARD = "[*]"
    QUERY_PARAM = "[?query:"

class ConfigKey(Enum):
    """
    Enum for configuration keys used in dependency configurations.
    """
    STORE = "store"
    REPLACE = "replace"
    SORT = "sort"
    LOCATION = "location"
    JSON_PATHS = "json_paths"
    CONDITION = "condition"
    FLAG_PATH = "flag_path"
    EXPECTED_VALUES = "expected_values"
    UNIQUE_MULTI_SELECT = "unique_multi_select"

class LocationConfigKey(Enum):
    QUERY = "query_params"
    HEADER = "headers"
    PAYLOAD = "payload"
    LOCATION = "location"

class DBConfigKeys(Enum):
    FETCH_FIRST = "first"
    FETCH_ALL = "all"
    FETCH_RULE = "fetch"
    COLUMN_RULE = "column"