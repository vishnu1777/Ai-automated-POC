from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Set, TypeVar, Generic

# Generic type for tracking context
T = TypeVar('T')

class ExtractionStrategy(ABC, Generic[T]):
    """
    Base class for extraction strategies that determine how values are extracted and tracked.
    
    This abstract class defines the interface for different extraction strategies,
    which control how values are filtered and tracked during extraction.
    """
    
    @abstractmethod
    def should_include_value(self, value: Any, tracking_context: Optional[T]) -> bool:
        """
        Determines if a value should be included in the extraction results.
        
        Args:
            value: The value to check for inclusion
            tracking_context: Optional tracking context for this strategy
            
        Returns:
            bool: True if the value should be included, False otherwise
        """
        pass
    
    @abstractmethod
    def update_tracking(self, value: Any, tracking_context: Optional[T]) -> None:
        """
        Updates tracking context if needed after including a value.
        
        Args:
            value: The value that was included
            tracking_context: Optional tracking context to update
        """
        pass
    
    @abstractmethod
    def create_tracking_context(self) -> Optional[T]:
        """
        Creates and returns a new tracking context appropriate for this strategy.
        
        Returns:
            Optional tracking context instance or None if not needed
        """
        pass
    
    @staticmethod
    def from_flags(**flags: Any) -> 'ExtractionStrategy':
        """
        Factory method to create appropriate strategy based on configuration flags.
        
        Args:
            **flags: Configuration flags that determine the strategy type
            
        Returns:
            ExtractionStrategy: An appropriate strategy instance based on flags
        """
        from processors.common._base_process_handler import EnumConstants
        
        if flags.get(EnumConstants.UNIQUE_MULTI_SELECT, False):
            return UniqueValuesStrategy()
        return DefaultStrategy()


class DefaultStrategy(ExtractionStrategy[None]):
    """
    Default extraction strategy that includes all values without filtering.
    
    This strategy doesn't filter or track any values, simply including everything.
    """
    
    def should_include_value(self, value: Any, tracking_context: Optional[None]) -> bool:
        """
        Always includes all values.
        
        Args:
            value: The value to check
            tracking_context: Unused in this strategy
            
        Returns:
            bool: Always True
        """
        return True
    
    def update_tracking(self, value: Any, tracking_context: Optional[None]) -> None:
        """
        No tracking is needed for the default strategy.
        
        Args:
            value: The value that was included
            tracking_context: Unused in this strategy
        """
        pass  # No tracking needed
        
    def create_tracking_context(self) -> None:
        """
        Default strategy doesn't need a tracking context.
        
        Returns:
            None: No tracking context is needed
        """
        return None


class UniqueValuesStrategy(ExtractionStrategy[Set[Any]]):
    """
    Strategy that ensures only unique values are included in extraction results.
    
    This strategy tracks previously seen values and filters out duplicates.
    """
    
    def should_include_value(self, value: Any, tracking_context: Optional[Set[Any]]) -> bool:
        """
        Checks if a value has already been seen and should be excluded.
        
        Args:
            value: The value to check
            tracking_context: Set of previously seen values
            
        Returns:
            bool: True if value is new, False if it's a duplicate
        """
        if tracking_context is not None and value in tracking_context:
            return False
        return True
    
    def update_tracking(self, value: Any, tracking_context: Optional[Set[Any]]) -> None:
        """
        Updates the tracking set with the newly included value.
        
        Args:
            value: The value that was included
            tracking_context: Set of previously seen values to update
        """
        if tracking_context is not None:
            tracking_context.add(value)
            
    def create_tracking_context(self) -> Set[Any]:
        """
        Creates a new set for tracking seen values.
        
        Returns:
            Set[Any]: Empty set for tracking values
        """
        return set()