# validators/sort_manager.py
from manager.logger_manager import LoggerManager
import importlib
from registry.sort_function_registry import SortFunctionRegistry

class SortManager:
    """
    Manages all sorting operations through registered sort functions.
    """
    
    def __init__(self) -> None:
        """
        Initializes the sort manager with logger.
        """
        self.logger = LoggerManager(self.__class__.__name__)
        self.logger.log_info("SortManager initialized")
    
    def execute_sort_function(self, registry_enum: SortFunctionRegistry, *args, **kwargs):
        """
        Dynamically imports and executes a sort function based on registry enum.
        
        Args:
            registry_enum: Enum containing module path and function information
            *args: Positional arguments to pass to the sort function
            **kwargs: Keyword arguments to pass to the sort function
            
        Returns:
            Result from the executed sort function
            
        Raises:
            ImportError: If the module or function cannot be loaded
        """
        try:
            module_path = registry_enum.module_path()
            class_name = registry_enum.class_name()
            function_name = registry_enum.function_name()

            self.logger.log_info(f"Importing module: {module_path}")
            module = importlib.import_module(module_path)

            self.logger.log_info(f"Accessing class: {class_name}")
            klass = getattr(module, class_name)
            instance = klass()  # Avoid params in constructors, if something failed then probably your class have params in constructor

            self.logger.log_info(f"Calling method: {function_name}")
            method = getattr(instance, function_name)

            result = method(*args, **kwargs)
            self.logger.log_info(f"Method {function_name} executed successfully")

            return result

        except ImportError as e:
            msg = f"Failed to import module {registry_enum.module_path()}: {str(e)}"
            self.logger.log_error(msg)
            raise ImportError(msg)

        except AttributeError as e:
            msg = f"Could not access class or method: {str(e)}"
            self.logger.log_error(msg)
            raise AttributeError(msg)

        except Exception as e:
            msg = f"Unexpected error executing sort function {registry_enum.name}: {str(e)}"
            self.logger.log_error(msg)
            raise Exception(msg)
    
    def sort(self, response: dict, api_name: str, sort_function_name: str) -> None:
        """
        Executes the specified sort function on the provided response data.
        
        Args:
            response: The API response data to be sorted.
            api_name: The name of the API for which sorting is being performed.
            sort_function_name: The name of the sort function to be executed.
            
        Raises:
            KeyError: If the specified sort function name is not found in registry
            ImportError: If there's an issue loading the sort function
            Exception: For any other errors during sorting execution
        """
        try:
            self.logger.log_info(f"Sorting requested for API '{api_name}' using function '{sort_function_name}'")
            
            # Retrieve the sort function from the registry
            try:
                registry_enum = SortFunctionRegistry[sort_function_name.upper()]
                self.logger.log_info(f"Found registry entry: {registry_enum.name}")
            except KeyError as key_error:
                error_msg = f"Sort function '{sort_function_name}' not found in registry"
                self.logger.log_error(error_msg)
                raise KeyError(error_msg)
            
            # Execute the sort function
            self.logger.log_info(f"Executing sort function for '{api_name}'")
            result = self.execute_sort_function(registry_enum, response)
            
            self.logger.log_info(f"Sorting completed successfully for API '{api_name}'")
            return result
            
        except KeyError as key_error:
            self.logger.log_error(f"Sort function lookup error: {str(key_error)}")
            raise
            
        except Exception as e:
            self.logger.log_error(f"Error during sorting operation: {str(e)}")
            raise