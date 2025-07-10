from processors._base_action_handler import OperationHandler
from typing import Dict,Any
from utils.global_store import LocalStore

class SortOperationHandler(OperationHandler):
    """Handler for 'sort' operations."""
    
    def __init__(self):
        self.local_store:LocalStore = LocalStore()

    def process(self, response: Dict[str, Any], 
               extraction_map: Dict[str, Any], request_name: str) -> None:
        """Process sort operations - sort values in the response."""
        # Implementation for sorting logic would go here
        self.local_store.set_value(f"sort_{request_name}", extraction_map)