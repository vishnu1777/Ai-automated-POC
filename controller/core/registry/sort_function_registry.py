# custom_types/sort_function_registry.py
from enum import Enum

class SortFunctionRegistry(Enum):
    """
    Registry of all supported sort functions used for validating sorted API responses.

    Each entry consists of:
        - Absolute module path
        - Class name containing the sort function
        - Function name responsible for sorting

    This registry is used dynamically to import and invoke the appropriate sort logic during test execution.
    """

    PERZ_BEHAVIOUR_SORT = (
        "validators.sort_utilities.perz_behaviour_sort", 
        "PerzBehaviourSortManager", 
        "perz_behaviour_sort"
    )
    BUS_SCORE_SORT = (
        "validators.sort_utilities.bus_score_sort", 
        "BusScoreSort", 
        "bus_score_sort"
    )
    PERZ_AFFINITY_SORT = (
        "validators.sort_utilities.perz_affinity_sort", 
        "PerzAffinitySort", 
        "_perz_affinity_sort"
    )

    def module_path(self) -> str:
        """
        Returns the full module path where the sort class is defined.
        
        Returns:
            str: Python module path as string.
        """
        return self.value[0]

    def class_name(self) -> str:
        """
        Returns the name of the class that contains the sort function.

        Returns:
            str: Name of the sort class.
        """
        return self.value[1]

    def function_name(self) -> str:
        """
        Returns the name of the function to be executed for sorting.

        Returns:
            str: Function name used to perform the sorting logic.
        """
        return self.value[2]
