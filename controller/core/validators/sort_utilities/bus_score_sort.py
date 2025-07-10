# validators/sort_manager.py

from typing import Any, Dict, List
from manager.logger_manager import LoggerManager
from utils.response_filter import ResponseFilter
from utils.global_store import LocalStore
from validators.sort_utilities.generic_sorter import GenericSorter
from custom_types.bus_score_schema_type import BusScoreRoutesSchema
from constants.sort_feature_constants.sort_keys import SortKeyRegistry


class BusScoreSort:
    """
    Handles sorting operations for bus scoring behavior.

    Responsibilities:
        1. Filter incoming response to match expected schema.
        2. Sort data based on 'busScore' in descending order.
        3. Log errors and provide traceability for failures.
    """

    def __init__(self) -> None:
        self.logger = LoggerManager(self.__class__.__name__)
        self.sorter = GenericSorter()

        try:
            self.local_store = LocalStore()
            self.response_filter = ResponseFilter()
        except Exception as init_error:
            self.logger.log_error(
                f"Failed to initialize {self.__class__.__name__}: {init_error}"
            )
            raise RuntimeError(f"{self.__class__.__name__} initialization failed") from init_error

    def bus_score_sort(self, raw_data: List[Dict[str, Any]]) -> bool:
        """
        Sorts bus inventory data based on the 'busScore' field.

        Args:
            raw_data (List[Dict[str, Any]]): Raw inventory data to be processed.

        Returns:
            bool: True if sorting succeeds, False otherwise.
        """
        try:
            self.logger.log_info("Starting bus score sorting process...")

            filtered_response: BusScoreRoutesSchema = self.response_filter.filter_by_schema(
                raw_data, BusScoreRoutesSchema
            )

            if "inventories" not in filtered_response:
                self.logger.log_error("Missing 'inventories' key in filtered response.")
                return False

            sorted_inventories = self.sorter.sort(
                data=filtered_response["inventories"],
                sort_key=SortKeyRegistry.BUS_SCORE.value_of(),
                sort_order=False  # Descending by default
            )

            self.logger.log_info("Bus score sorting completed successfully.")
            self.logger.log_debug(f"Sorted inventories: {sorted_inventories}")

            return True

        except KeyError as key_error:
            self.logger.log_error(f"Key error during sorting: {key_error}")
        except TypeError as type_error:
            self.logger.log_error(f"Type error during sorting: {type_error}")
        except Exception as generic_error:
            self.logger.log_error(f"Unexpected error in bus_score_sort: {generic_error}")

        return False
