# custom_types/sort_key_registry.py
from enum import Enum

# for busScore and perz
class SortKeyRegistry(Enum):
    """
    Enum to hold the valid sort keys for various sorting mechanisms.
    """

    BUS_SCORE = "busScore"
    PERZ_SCORE = "perzScore"

    def value_of(self) -> str:
        """Returns the actual key to be used for sorting."""
        return self.value

# for perz behaviour sort
######################################################################################
class KafkaDataKeys(Enum):
    """Keys used in Kafka message data structures"""
    ROUTE_ID_LIST = "routeIdList"
    MODEL_OUTPUT = "modelOutput"
    ROUTE_ID = "routeId"
    SCORE = "score"
    
class ResponseKeys(Enum):
    """Keys used in API response structures"""
    INVENTORIES = "inventories"
    PARENT_SRC_CITY_ID = "parentSrcCityId"
    PARENT_DST_CITY_ID = "parentDstCityId"
    
class ExpectedValueKeys(Enum):
    """Keys used in expected values dictionary"""
    DOJ = "doj"
    SRC_ID = "srcId"
    DST_ID = "dstId"
    RB_USER_ID = "rbUserId"
    
class LogMessages(Enum):
    """Standard log messages"""
    KAFKA_CONSUMED = "Consumed {} messages from Kafka"
    KAFKA_MESSAGES = "Kafka messages: {}"
    SORTED_ROUTES = "Sorted route IDs: {}"
    PROCESSED_KAFKA = "Processed Kafka data: {}"
    NO_VALID_MESSAGES = "No valid Kafka messages were processed"
    MISSING_DATA = "Missing routeIdList or modelOutput in processed Kafka data"
    MISMATCHED_LENGTHS = "Mismatched lengths: routeIdList({}) != modelOutput({})"
    SORTED_SUCCESS = "Successfully sorted {} routeIds by score"
    SORT_ERROR = "Error sorting routeIds: {}"
    NO_SORTED_ROUTES = "No sorted route IDs available for testing"
    NO_INVENTORIES = "No inventories found in processed response"
    ROUTE_MISMATCH = "Route ID mismatch at index {}: expected {}, got {}"
    ROUTE_MATCHED = "Route ID matched at index {}: {}"
    ALL_ROUTES_MATCHED = "All route IDs matched successfully in order"
    SCHEMA_VALIDATION_SUCCESS = "Successfully processed response with schema validation"
    SORT_FAILURE = "Failed to get sorted route IDs"
    TOO_MANY_ROUTES = "Too many sorted route IDs: {} (max: 20)"
    PERZ_ERROR = "Error in perz_behaviour_sort: {}"
    INIT_ERROR = "Failed to initialize PerzBehaviourSortManager: {}"
    PROCESSED_INVENTORIES = "Processed inventories: {}"

#############################################################################################