# validators/sort_manager.py
from typing import Any, Dict, List
from manager.logger_manager import LoggerManager
from custom_types.perz_kafka_types import perzKafkaSchema, perzRoutesSchema
from constants.db_config_constants._db_config import DBHost,instantiate_config
from utils.response_filter import ResponseFilter
from utils.global_store import LocalStore
from constants.framework_constants.all_configs import LocalConfigKey
from constants.sort_feature_constants.sort_keys import KafkaDataKeys, ResponseKeys, ExpectedValueKeys, LogMessages
from db._db_factory import DBConnectionFactory 
from constants.db_config_constants._db_config import DBProviders
class PerzBehaviourSortManager:
    """
    Manages the sorting operation for personalization behavior.
    
    This class handles:
    1) Retrieving model output data from Kafka lmb_ltr_logs
    2) Sorting responses based on the logs data
    3) Validating if sorted results match expected output
    """
    
    def __init__(self) -> None:
        """
        Initializes the PerzBehaviourSortManager with Kafka connection and consumes messages.
        
        Sets up Kafka connector, establishes connection, consumes messages, and processes
        the retrieved data.
        """
        self.logger = LoggerManager(self.__class__.__name__)
        
        try:
            self.local_store = LocalStore()
            # Initialize Kafka connection and consume messages
            self.DBConnectionFactory = DBConnectionFactory()
            self.kafka_config_class = DBHost["KAFKA"].value
            self.KAFKACONFIG = instantiate_config(self.kafka_config_class)
            self.kafka_connector = self.DBConnectionFactory.create_connector(DBProviders.KAFKA.value,self.KAFKACONFIG.LMB_LTR_LOGS_DEV)
            self.kafka_connector.connect()
            self.kafka_message = self.kafka_connector.consume_messages()
            self.logger.log_info(LogMessages.KAFKA_CONSUMED.value.format(len(self.kafka_message)))
            self.logger.log_info(LogMessages.KAFKA_MESSAGES.value.format(self.kafka_message))
            self.response_filter_obj = ResponseFilter()
            # Process consumed messages
            self.processed_kafka_data = self.response_filter_obj.process_kafka_message(
                kafka_messages=self.kafka_message, schema_cls=perzKafkaSchema)
            self.logger.log_info(LogMessages.PROCESSED_KAFKA.value.format(self.processed_kafka_data))
            self.kafka_connector.close()
            if not self.processed_kafka_data:
                self.logger.log_error(LogMessages.NO_VALID_MESSAGES.value)
        except Exception as e:
            self.logger.log_error(LogMessages.INIT_ERROR.value.format(e))
            raise
    
    def get_sorted_routeIds(self) -> List[Dict[str, Any]]:
        """
        Sorts route IDs based on model scores from processed Kafka data.
        
        Returns:
            List[Dict[str, Any]]: List of dictionaries containing routeId and score,
                                  sorted by score in descending order
        """
        routeIdList = self.processed_kafka_data.get(KafkaDataKeys.ROUTE_ID_LIST.value, [])
        modelOutput = self.processed_kafka_data.get(KafkaDataKeys.MODEL_OUTPUT.value, [])
        
        if not routeIdList or not modelOutput:
            self.logger.log_error(LogMessages.MISSING_DATA.value)
            return []
            
        if len(routeIdList) != len(modelOutput):
            self.logger.log_error(LogMessages.MISMATCHED_LENGTHS.value.format(
                len(routeIdList), len(modelOutput)))
            return []
        
        try:
            # Sort routes by model output scores in descending order
            sorted_routes = sorted(zip(routeIdList, modelOutput), key=lambda x: x[1], reverse=True)
            sorted_with_scores = [{
                KafkaDataKeys.ROUTE_ID.value: r, 
                KafkaDataKeys.SCORE.value: s
            } for r, s in sorted_routes]
            
            self.logger.log_info(LogMessages.SORTED_SUCCESS.value.format(len(sorted_with_scores)))
            self.logger.log_info(LogMessages.SORTED_ROUTES.value.format(sorted_with_scores))
            return sorted_with_scores
        except Exception as e:
            self.logger.log_error(LogMessages.SORT_ERROR.value.format(e))
            return []
        
    def _test_sort(self, processed_response: perzRoutesSchema, 
               sorted_routeIds_with_scores: List[Dict[str, Any]]) -> bool:
        """
        Validates that sorted route IDs match with inventory data in the same order.

        Args:
            processed_response (perzRoutesSchema): Processed response data containing inventories
            sorted_routeIds_with_scores (List[Dict[str, Any]]): Sorted route IDs with scores

        Returns:
            bool: True if all route IDs match with inventory data at the same index, False otherwise
        """

        inventories = processed_response.get(ResponseKeys.INVENTORIES.value, [])
        self.logger.log_info(LogMessages.PROCESSED_INVENTORIES.value.format(inventories))
        if not sorted_routeIds_with_scores:
            self.logger.log_error(LogMessages.NO_SORTED_ROUTES.value)
            return False

        if not inventories:
            self.logger.log_error(LogMessages.NO_INVENTORIES.value)
            return False

        for idx, route_item in enumerate(sorted_routeIds_with_scores):
            actual_route_id = inventories[idx].get(KafkaDataKeys.ROUTE_ID.value)
            expected_route_id = route_item.get(KafkaDataKeys.ROUTE_ID.value)

            if expected_route_id != actual_route_id:
                self.logger.log_error(LogMessages.ROUTE_MISMATCH.value.format(
                    idx, expected_route_id, actual_route_id))
                return False

            self.logger.log_info(LogMessages.ROUTE_MATCHED.value.format(idx, actual_route_id))

        self.logger.log_info(LogMessages.ALL_ROUTES_MATCHED.value)
        return True

    def perz_behaviour_sort(self, data: Dict) -> bool:
        """
        Main method to perform personalization behavior sorting and validation.
        
        Args:
            data (Dict): Input data containing response information
            
        Returns:
            bool: Result of validation, True if successful, False otherwise
        """
        try:
            processed_response = self.response_filter_obj.filter_by_schema(data, perzRoutesSchema)

            # do some modular approach for this
            expected_values = {
                ExpectedValueKeys.DOJ.value: self.local_store.get_value(LocalConfigKey.DOJ.value),
                ExpectedValueKeys.SRC_ID.value: processed_response[ResponseKeys.PARENT_SRC_CITY_ID.value],
                ExpectedValueKeys.DST_ID.value: processed_response[ResponseKeys.PARENT_DST_CITY_ID.value],
                # ExpectedValueKeys.RB_USER_ID.value: "11893225"  # Consider moving this to a constant too
            }

            ####
            self.processed_kafka_data = self.response_filter_obj.filter_by_expected_values(
                self.processed_kafka_data, expected_values)
            self.logger.log_info(LogMessages.SCHEMA_VALIDATION_SUCCESS.value)
            # Get sorted route IDs
            sorted_routeIds = self.get_sorted_routeIds()
            
            if not sorted_routeIds:
                self.logger.log_error(LogMessages.SORT_FAILURE.value)
                return False
                
            # Check if number of routes exceeds limit
            MAX_ROUTES = 20  # Define as constant at class or module level
            if len(sorted_routeIds) > MAX_ROUTES:
                self.logger.log_error(LogMessages.TOO_MANY_ROUTES.value.format(len(sorted_routeIds)))
            
            # Validate sorting against processed response
            return self._test_sort(processed_response, sorted_routeIds)
        except Exception as e:
            self.logger.log_error(LogMessages.PERZ_ERROR.value.format(e))
            return False