from enum import Enum

class LegacyValidatorConfig(Enum):
    CLASS_NAME = "LegacyAPIResponseValidator"
    METHOD_VALIDATE = "validate_responses"

class SchemaValidatorConfig(Enum):
    FILE_EXTENSION = ".py"
    CLASS_NAME = "SchemaValidator"
    METHOD_VALIDATE = "validate_schema"

class SortManagerConfig(Enum):
    PREFIX = "sort_"
    CLASS_NAME = "SortManager"
    METHOD_SORT = "sort"