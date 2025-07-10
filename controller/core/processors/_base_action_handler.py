from abc import ABC, abstractmethod
from typing import Dict, Any

class OperationHandler(ABC):
    """Base abstract class for operation handlers."""
    
    @abstractmethod
    def process(self, response: Dict[str, Any], 
               extraction_map: Dict[str, Any], request_name: str) -> None:
        """
        Process the extraction map according to the handler's strategy.
        
        Args:
            response: API response to process
            extraction_map: Map of keys to extraction configurations
            request_name: Name of the request being processed
        """
        pass



