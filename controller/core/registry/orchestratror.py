from typing import Any, Dict
from manager.logger_manager import LoggerManager

class Orchestrator:
    """
    Singleton Orchestrator to dynamically call methods across registered classes.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Orchestrator, cls).__new__(cls)
            cls._instance.class_registry = {}
            cls._instance.logger = LoggerManager(cls.__name__)
        return cls._instance

    def register_class(self, class_instance: Any) -> None:
        """
        Registers a class instance to the orchestrator.

        Args:
            class_instance (Any): Instance of a class.
        """
        try:
            class_name = class_instance.__class__.__name__
            self.class_registry[class_name] = class_instance
            self.logger.log_info(f"✅ Registered class: {class_name}")
        except Exception as e:
            self.logger.log_error(f"❌ Error registering class: {e}")

    def execute_method(self, class_name: str, method_name: str, *args: Any, **kwargs: Any) -> Any:
        """
        Executes a method on a registered class instance.

        Args:
            class_name (str): Name of the registered class.
            method_name (str): Name of the method to execute.

        Returns:
            Any: Result of the method execution.
        """
        try:
            instance = self.class_registry.get(class_name)
            if not instance:
                raise ValueError(f"Class '{class_name}' is not registered.")

            method = getattr(instance, method_name, None)
            if not method:
                raise ValueError(f"Method '{method_name}' not found in '{class_name}'.")

            return method(*args, **kwargs)
        except Exception as e:
            self.logger.log_error(f"❌ Error executing method '{method_name}' on class '{class_name}': {e}")
            raise
