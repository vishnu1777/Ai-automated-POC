from typing import TypeVar, Type, cast, List, Dict, Any

T = TypeVar("T", bound=List[Dict[str, Any]])

class GenericSorter:
    def sort(self, data: Type[T], sort_key: str, sort_order: bool = False) -> T:
        """
        Sorts the data by the specified key in ascending or descending order.

        Args:
            data (List[Dict[str, Any]]): List of dictionaries to sort.
            sort_key (str): The dictionary key to sort by.
            sort_order (bool): Sort order. False = Descending (default), True = Ascending.

        Returns:
            List[Dict[str, Any]]: Sorted list of dictionaries.
        """
        return cast(T, sorted(
            data,
            key=lambda x: x.get(sort_key, float('-inf') if not sort_order else float('inf')),
            reverse=not sort_order
        ))
