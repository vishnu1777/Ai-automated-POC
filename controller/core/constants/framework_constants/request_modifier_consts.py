from enum import Enum
class RegexPatterns(Enum):
    DATE_PATTERN = r"\d{4}-\d{2}-\d{2}"
    BASE_URL_PATTERN = r"^https?:[\\/]+[^\\/]+"

class LogMessages(Enum):
    EMPTY_URL = "Empty URL provided to replace_base_url"
    NO_VALID_BASE_URL = "No valid base URL found, returning original"
    DATE_REPLACED = "Date in URL replaced: {original} -> {modified}"
    NO_DATE_PATTERN = "No date pattern found in URL: {url}"
    ERROR_REPLACING_DATE = "Error replacing date in URL: {error}"
    BASE_URL_REPLACED = "Replaced base URL: {original} -> {modified}"
    ERROR_REPLACING_BASE_URL = "Error replacing base URL: {error}"
