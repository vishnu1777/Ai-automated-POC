import logging
import os
from utils.global_store import LocalStore

class LoggerManager:
    """
    A comprehensive logging manager that handles different log levels and writes to configurable log files.
    
    This class provides a unified interface for application logging with support for:
    - Multiple log levels (DEBUG, INFO, WARNING, ERROR)
    - Configurable log file paths via global store
    - Safe file handling with permission checks
    - Dynamic logging method selection
    
    Attributes:
        logger (logging.Logger): The underlying Python logger instance
        LOG_DIR (str): Directory where log files are stored
        LOG_FILE_PATH (str): Full path to the current log file
        local_store (LocalStore): Instance of the global store for configuration access
    
    Example:
        ```
        logger = LoggerManager("MyClass")
        logger.log_info("Application started")
        logger.log_error("Failed to connect", connection_error)
        ```
    """
    
    def __init__(self, class_name):
        """
        Initialize the LoggerManager with a class-specific logger.
        
        Args:
            class_name (str): Name of the class using this logger instance.
                              Used to create a unique logger name.
        
        Raises:
            PermissionError: If the log file cannot be accessed due to permissions
            OSError: If other file system errors occur during setup
        """
        try:
            self.local_store = LocalStore()
            self.LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
            self.LOG_FILE_PATH = os.path.join(self.LOG_DIR, self.local_store.get_value("log_path"))
            # print(f"🧪 Logger being created with log path: {self.LOG_FILE_PATH}")
            
            os.makedirs(self.LOG_DIR, exist_ok=True)
            
            # Handle existing file/directory safely
            if os.path.isdir(self.LOG_FILE_PATH):
                os.rmdir(self.LOG_FILE_PATH)
            elif os.path.exists(self.LOG_FILE_PATH):
                os.chmod(self.LOG_FILE_PATH, 0o666)
            
            # ✅ Use unique logger name
            unique_logger_name = f"{class_name}_{self.local_store.get_value('log_path')}"
            self.logger = logging.getLogger(unique_logger_name)
            self.logger.setLevel(logging.DEBUG)
            
            if self.logger.hasHandlers():
                self.logger.handlers.clear()
            self.logger.propagate = False
            
            try:
                file_handler = logging.FileHandler(self.LOG_FILE_PATH, mode="a", encoding="utf-8")
                file_handler.setLevel(logging.DEBUG)
                formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
                file_handler.setFormatter(formatter)
                
                self.logger.addHandler(file_handler)
            except PermissionError:
                print(f"⚠️ PermissionError: Cannot write to {self.LOG_FILE_PATH}. Run script as Administrator.")
                # Re-raise to inform caller about the issue
                raise
            except OSError as e:
                print(f"⚠️ Error setting up log file: {str(e)}")
                raise
        except Exception as e:
            print(f"⚠️ Failed to initialize logger: {str(e)}")
            raise
    
    def log_info(self, *messages):
        """
        Log messages at INFO level.
        
        Args:
            *messages: Variable number of objects to be logged.
                      All objects will be converted to strings and joined.
        """
        try:
            self.logger.info(" ".join(map(str, messages)))
        except Exception as e:
            print(f"⚠️ Failed to log INFO message: {str(e)}")
    
    def log_debug(self, *messages):
        """
        Log messages at DEBUG level.
        
        Args:
            *messages: Variable number of objects to be logged.
                      All objects will be converted to strings and joined.
        """
        try:
            self.logger.debug(" ".join(map(str, messages)))
        except Exception as e:
            print(f"⚠️ Failed to log DEBUG message: {str(e)}")
    
    def log_error(self, *messages):
        """
        Log messages at ERROR level.
        
        Args:
            *messages: Variable number of objects to be logged.
                      All objects will be converted to strings and joined.
        """
        try:
            self.logger.error(" ".join(map(str, messages)))
        except Exception as e:
            print(f"⚠️ Failed to log ERROR message: {str(e)}")
    
    def log_warning(self, *messages):
        """
        Log messages at WARNING level.
        
        Args:
            *messages: Variable number of objects to be logged.
                      All objects will be converted to strings and joined.
        """
        try:
            self.logger.warning(" ".join(map(str, messages)))
        except Exception as e:
            print(f"⚠️ Failed to log WARNING message: {str(e)}")
    
    def log(self, log_type, *messages):
        """
        Logs dynamically based on log_type.
        
        This method allows dynamic selection of the logging level based on
        the provided log_type string.
        
        Args:
            log_type (str): The type of log entry. 
                           Must be one of: "info", "debug", "error", "warning".
            *messages: Variable number of objects to be logged.
                      All objects will be converted to strings and joined.
        """
        try:
            log_methods = {
                "info": self.log_info,
                "debug": self.log_debug,
                "error": self.log_error,
                "warning": self.log_warning
            }
            log_method = log_methods.get(log_type.lower())
            if log_method:
                log_method(*messages)
            else:
                self.logger.warning(f"⚠️ Invalid log type '{log_type}'. Messages: {' '.join(map(str, messages))}")
        except Exception as e:
            print(f"⚠️ Failed to process log request: {str(e)}")