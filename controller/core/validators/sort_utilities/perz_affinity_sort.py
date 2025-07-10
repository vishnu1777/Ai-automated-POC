# validators/sort_manager.py

from typing import Any, Dict, List
from manager.logger_manager import LoggerManager
from utils.response_filter import ResponseFilter
from utils.global_store import LocalStore
from validators.sort_utilities.generic_sorter import GenericSorter
from custom_types.perz_affinity_schema_type import PerzAffinitySchemaType
from constants.sort_feature_constants.sort_keys import SortKeyRegistry

class PerzAffinitySort:
    """
    Handles sorting and validation of personalization behavior.

    Responsibilities:
        1. Filter response data based on expected schema.
        2. Sort results by perzScore in specified order.
        3. Log and handle errors gracefully.
    """

    def __init__(self) -> None:
        self.logger = LoggerManager(self.__class__.__name__)
        self.sorter = GenericSorter()

        try:
            self.local_store = LocalStore()
            self.response_filter = ResponseFilter()
        except Exception as init_error:
            self.logger.log_error(
                f"Initialization failed in {self.__class__.__name__}: {init_error}"
            )
            raise RuntimeError("PerzAffinitySort failed to initialize") from init_error

    def _perz_affinity_sort(self, raw_response_data: List[Dict[str, Any]]) -> bool:
        """
        Filters and sorts the personalization data by 'perzScore' in descending order.

        Args:
            raw_response_data (List[Dict[str, Any]]): The unprocessed response from Kafka or API.

        Returns:
            bool: True if sorting is successful, False if any error occurs.
        """
        try:
            self.logger.log_info("Starting perz affinity sorting process...")

            filtered_response: PerzAffinitySchemaType = self.response_filter.filter_by_schema(
                raw_response_data, PerzAffinitySchemaType
            )

            if "inventories" not in filtered_response:
                self.logger.log_error("Key 'inventories' not found in filtered response.")
                return False

            sorted_inventories = self.sorter.sort(
                data=filtered_response["inventories"],
                sort_key=SortKeyRegistry.PERZ_SCORE.value_of(),
                sort_order=False  # Default is descending
            )

            self.logger.log_info("Sorting completed successfully.")
            self.logger.log_debug(f"Sorted inventories by perzScore: {sorted_inventories}")

            return True

        except KeyError as key_error:
            self.logger.log_error(f"Missing key during sorting: {key_error}")
        except TypeError as type_error:
            self.logger.log_error(f"Type mismatch encountered: {type_error}")
        except Exception as generic_error:
            self.logger.log_error(f"Unexpected error during perz affinity sort: {generic_error}")

        return False
