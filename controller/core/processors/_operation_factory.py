from typing import Dict, Type

from constants.framework_constants.dependency_manager_enums import ConfigKey
from processors._base_action_handler import OperationHandler
from processors._replace_processor import ReplaceOperationHandler
from processors._sort_processor import SortOperationHandler
from processors._store_processor import StoreOperationHandler
from processors._store_processor_v2 import StoreOperationHandlerV2
from processors._replace_processor_v2 import ReplaceOperationHandlerV2

class OperationHandlerFactory:
    """
    Factory class for creating operation handlers.
    
    This class is responsible for creating and providing instances of 
    different operation handlers based on the operation type.
    """
    
    def __init__(self):
        """Initialize the factory with handler mappings."""
        # Mapping of operation names to handler classes
        self._handler_classes: Dict[str, Type[OperationHandler]] = {}
        self._handler_instances: Dict[str, OperationHandler] = {}
        
        # Register default handlers
        self.register_handler_class(ConfigKey.STORE.value, StoreOperationHandlerV2)
        self.register_handler_class(ConfigKey.STORE.value, StoreOperationHandler)
        # replace
        ##
        self.register_handler_class(ConfigKey.REPLACE.value, ReplaceOperationHandlerV2)
        self.register_handler_class(ConfigKey.REPLACE.value, ReplaceOperationHandler)
        self.register_handler_class(ConfigKey.SORT.value, SortOperationHandler)
        # Add more default handlers as needed
    
    def register_handler_class(self, operation_name: str, handler_class: Type[OperationHandler]) -> None:
        """
        Register a new operation handler class.
        
        Args:
            operation_name: Name of the operation this handler processes
            handler_class: Class of the handler that will process the operation
        """
        self._handler_classes[operation_name] = handler_class
    
    def get_handler(self, operation_name: str) -> OperationHandler:
        """
        Get a handler instance for the specified operation.
        
        This method uses lazy initialization to create handler instances
        only when they are requested for the first time.
        
        Args:
            operation_name: Name of the operation to get a handler for
            
        Returns:
            OperationHandler: An instance of the appropriate handler
            
        Raises:
            KeyError: If no handler is registered for the operation
        """
        # Check if we have an instance already
        if operation_name not in self._handler_instances:
            # Check if we have a class registered for this operation
            if operation_name not in self._handler_classes:
                raise KeyError(f"No handler registered for operation: {operation_name}")
            
            # Create a new instance and cache it
            handler_class = self._handler_classes[operation_name]
            self._handler_instances[operation_name] = handler_class()
        
        return self._handler_instances[operation_name]
    
    def create_handler(self, operation_name: str) -> OperationHandler:
        """
        Create a new handler instance for the specified operation.
        
        Unlike get_handler, this always returns a fresh instance
        without caching it.
        
        Args:
            operation_name: Name of the operation to create a handler for
            
        Returns:
            OperationHandler: A new instance of the appropriate handler
            
        Raises:
            KeyError: If no handler is registered for the operation
        """
        if operation_name not in self._handler_classes:
            raise KeyError(f"No handler registered for operation: {operation_name}")
        
        handler_class = self._handler_classes[operation_name]
        return handler_class()