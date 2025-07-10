import os
from typing import List, Dict, Any, Tuple, Optional, Callable
from handlers.curl_handler import CurlHandler
from manager.logger_manager import LoggerManager
from utils.global_store import GlobalStore, LocalStore
from utils.file_utils import read_json_file
from constants.framework_constants.all_configs import LocalConfigKey, PathEnum, FileExtension
from db._db_factory import DBConnectionFactory
from constants.db_config_constants._db_config import DBHost, instantiate_config
from manager.dependency_manager import DependencyManager

class EnumConstants:
    """
    Constants used throughout the execution manager.
    
    This class centralizes configuration keys, path enumerations, and status codes
    to provide a single source of truth for constants used in the execution process.
    
    Attributes:
        SCENARIO_PATH (str): Key for retrieving scenario path from local configuration.
        EXECUTION_SEQUENCE (str): Path to execution sequence definition.
        REQUESTS (str): Path to request definitions.
        STATUS_FAILED (str): Status code indicating a failed operation.
        STATUS_ERROR (str): Status code indicating an error during operation.
        STATUS_SUCCESS (str): Status code indicating a successful operation.
    """
    # Local Config Keys
    SCENARIO_PATH = LocalConfigKey.SCENARIO_PATH.value

    # Path Enum
    EXECUTION_SEQUENCE = PathEnum.EXECUTION_SEQUENCE.value
    REQUESTS = PathEnum.REQUESTS.value
    
    # Response status
    STATUS_FAILED = "failed"
    STATUS_ERROR = "error"
    STATUS_SUCCESS = "success"


class ExecutionError(Exception):
    """
    Custom exception for ExecutionManager errors.
    
    Base exception class for errors that occur during the execution process.
    Provides specific error messaging and categorization of execution-related failures.
    
    Args:
        message (str): Detailed error description.
        code (Optional[int]): Error code for programmatic handling.
    
    Attributes:
        message (str): The error message.
        code (Optional[int]): The error code if provided.
    """
    def __init__(self, message: str, code: Optional[int] = None):
        self.message = message
        self.code = code
        super().__init__(self.message)


class FileNotFoundError(ExecutionError):
    """
    Exception raised when a required file cannot be found.
    
    Specifically used when execution sequence files or request files are missing.
    
    Args:
        message (str): Description of which file was not found.
        file_path (Optional[str]): Path to the file that was not found.
    
    Attributes:
        file_path (Optional[str]): The path to the file that was not found.
    """
    def __init__(self, message: str, file_path: Optional[str] = None):
        self.file_path = file_path
        super().__init__(message)


class UnsupportedExtensionError(ExecutionError):
    """
    Exception raised when attempting to process a file with an unsupported extension.
    
    Used when the system encounters a file type it cannot process according to registered handlers.
    
    Args:
        message (str): Description of the unsupported extension.
        extension (Optional[str]): The unsupported file extension.
    
    Attributes:
        extension (Optional[str]): The unsupported file extension.
    """
    def __init__(self, message: str, extension: Optional[str] = None):
        self.extension = extension
        super().__init__(message)


class DatabaseOperationError(ExecutionError):
    """
    Exception raised when a database operation fails.
    
    Used for errors specific to database connections, queries, or result processing.
    
    Args:
        message (str): Description of the database error.
        operation (Optional[str]): The database operation that failed.
    
    Attributes:
        operation (Optional[str]): The database operation that failed.
    """
    def __init__(self, message: str, operation: Optional[str] = None):
        self.operation = operation
        super().__init__(message)


class ExecutionManager:
    """
    Manages the execution sequence of API requests in a scenario.
    
    This class is responsible for:
    1. Loading execution sequences from configuration files
    2. Resolving file paths and extensions for request files
    3. Executing API requests in the specified order
    4. Processing responses and handling errors
    5. Delegating to appropriate handlers based on file type
    
    The manager supports various request types including:
    - CURL requests via curl_handler
    - Database operations via configured connectors
    
    Execution follows a defined sequence that can contain multiple steps with
    different types of operations, allowing for complex workflows.
    """

    def __init__(self) -> None:
        """
        Initializes the ExecutionManager with the scenario path and required components.
        
        Sets up:
        - Local storage for configuration values
        - File paths for execution sequences
        - Request handlers for different file types
        - Database connection factory
        - Global store for shared data
        - Logging components
        
        Raises:
            ExecutionError: If required configuration values cannot be retrieved or components cannot be initialized.
        """
        try:
            # Initialize core components
            self.local_store: LocalStore = LocalStore()
            self.scenario_path: str = self.local_store.get_value(EnumConstants.SCENARIO_PATH)
            
            if not self.scenario_path:
                raise ExecutionError("Scenario path not found in local store", code=1001)
                
            # Initialize handlers and utilities
            self.curl_handler: CurlHandler = CurlHandler()
            self._db_connection: DBConnectionFactory = DBConnectionFactory()
            self.global_store: GlobalStore = GlobalStore()
            
            # Set up logging
            self.logger: LoggerManager = LoggerManager(self.__class__.__name__)
            
            # Derive file paths
            self.execution_sequence_file: str = os.path.join(self.scenario_path, EnumConstants.EXECUTION_SEQUENCE)
            
            self.logger.log_debug(f"ExecutionManager initialized with scenario path: {self.scenario_path}")
        except Exception as e:
            # Create a formatted error message
            error_context = f"Failed to initialize ExecutionManager: {str(e)}"
            
            # Log the error before raising
            if hasattr(self, 'logger'):
                self.logger.log_error(error_context)
            
            # Raise a specific error with details
            raise ExecutionError(f"Initialization failed: {str(e)}", code=1000)

    def load_execution_sequence(self) -> List[Dict[str, Any]]:
        """
        Loads the execution sequence from a JSON file.
        
        The execution sequence defines the order and parameters for API requests to be executed.
        Each entry in the sequence typically contains:
        - Request file name
        - HTTP method
        - Additional parameters specific to the request type
        
        Returns:
            List[Dict[str, Any]]: The execution sequence as a list of request specifications.
            
        Raises:
            FileNotFoundError: If the execution sequence file doesn't exist.
            ExecutionError: If there's an error parsing the JSON file or the file is malformed.
        """
        try:
            # Verify file existence
            if not os.path.exists(self.execution_sequence_file):
                error_msg = f"Execution sequence file not found: {self.execution_sequence_file}"
                self.logger.log_error(error_msg)
                raise FileNotFoundError(error_msg, file_path=self.execution_sequence_file)
            
            # Load and return the sequence
            sequence = read_json_file(self.execution_sequence_file)
            self.logger.log_debug(f"Successfully loaded execution sequence with {len(sequence)} steps")
            return sequence
            
        except FileNotFoundError as e:
            # Re-raise the specific error with contextual information
            self.logger.log_error(str(e))
            raise
        except Exception as e:
            # Handle other errors (like JSON parsing)
            error_msg = f"Failed to load execution sequence: {str(e)}"
            self.logger.log_error(error_msg)
            raise ExecutionError(error_msg, code=2000)
    
    def _generate_file_variants(self, request_file: str) -> Tuple[str, List[Tuple[str, str]]]:
        """
        Generate all possible file variants based on the request file name.
        
        For a given request name, this method:
        1. Determines the base name (without extension)
        2. Checks for existence of files with each supported extension
        3. Returns a list of valid file paths with their corresponding extensions
        
        This allows the system to find the correct file regardless of which extension
        is used, enabling flexible request definitions.
        
        Args:
            request_file (str): The name of the request file (with or without extension).
            
        Returns:
            Tuple[str, List[Tuple[str, str]]]: 
                - Base name of the request file
                - List of tuples containing (file_path, extension) for existing files
            
        Raises:
            ExecutionError: If there's an error generating file variants.
        """
        try:
            # Extract base name (without extension)
            base_name = request_file
            
            # Check each supported extension for file existence
            file_variants = [
                (path, ext.value)
                for ext in FileExtension
                if os.path.exists(path := os.path.join(self.scenario_path, EnumConstants.REQUESTS, f"{base_name}.{ext.value}"))
            ]
            
            self.logger.log_debug(f"Generated {len(file_variants)} file variants for '{request_file}'")
            return base_name, file_variants
            
        except Exception as e:
            error_msg = f"Failed to generate file variants for '{request_file}': {str(e)}"
            self.logger.log_error(error_msg)
            raise ExecutionError(error_msg, code=3000)

    def _process_request_file(self, file_path: str, extension: str, method: str, base_name: str) -> Dict[str, Any]:
        """
        Process the request file based on its extension.
        
        This method:
        1. Determines the appropriate handler for the file extension
        2. Executes the request using the correct handler
        3. Returns the response from the handler
        
        The system supports different file types (e.g., curl, db_json) and routes
        each request to its specialized handler.
        
        Args:
            file_path (str): Absolute path to the request file.
            extension (str): File extension determining the handler to use.
            method (str): HTTP method for the request (if applicable).
            base_name (str): Base name of the file (without extension).
            
        Returns:
            Dict[str, Any]: Response from the executed request containing at minimum:
                - status: String indicating success, failure, or error
                - Additional data specific to the handler's response
            
        Raises:
            UnsupportedExtensionError: If the file extension has no registered handler.
            ExecutionError: If there's an error during request execution.
        """
        try:
            # Define handlers for each supported extension
            handlers: Dict[str, Callable[[], Dict[str, Any]]] = {
                FileExtension.CURL.value: lambda: self.curl_handler.execute_curl(file_path, method, base_name),
                FileExtension.DB_JSON.value: lambda: self._execute_db_json(file_path=file_path, base_name=base_name)
            }
            
            # Get the appropriate handler
            handler = handlers.get(extension)
            
            # Execute the handler if it exists
            if handler:
                self.logger.log_debug(f"Processing file '{file_path}' with extension '{extension}'")
                return handler()
            
            # Handle unsupported extension
            error_msg = f"Unsupported file extension: {extension}"
            self.logger.log_debug(error_msg)
            raise UnsupportedExtensionError(error_msg, extension=extension)
            
        except UnsupportedExtensionError as e:
            # Return a standardized error response for unsupported extensions
            self.logger.log_warning(f"Unsupported extension: {extension} for file {file_path}")
            return {"status": EnumConstants.STATUS_FAILED, "error": f"Unsupported extension: {extension}"}
            
        except Exception as e:
            # Handle general execution errors
            error_msg = f"Error processing request file '{file_path}': {str(e)}"
            self.logger.log_error(error_msg)
            return {"status": EnumConstants.STATUS_ERROR, "error": error_msg}
    
    def execute_request(self, request_file: str, method: str) -> Dict[str, Any]:
        """
        Executes a single request from the execution sequence.
        
        This method:
        1. Finds the appropriate request file based on name and supported extensions
        2. Delegates to the correct handler based on file type
        3. Returns a standardized response from the execution
        
        This is the main entry point for executing individual requests in the sequence.
        
        Args:
            request_file (str): The name of the request file (with or without extension).
            method (str): The HTTP method (e.g., GET, POST) for API requests.

        Returns:
            Dict[str, Any]: Standardized response containing:
                - status: "success", "failed", or "error"
                - error: Description of the error (if status is not "success")
                - Additional data specific to the request type
            
        Note:
            - If the file is not found, returns a status of 'failed'
            - If an exception occurs during execution, returns a status of 'error' with details
        """
        try:
            # Generate all possible file variants
            base_name, file_variants = self._generate_file_variants(request_file)
            
            # Check if any file variant exists
            if not file_variants:
                self.logger.log_warning(f"Request file not found: {request_file}")
                return {"status": EnumConstants.STATUS_FAILED, "error": f"Request file not found: {request_file}"}
            
            # Process the first matching file
            candidate_path, extension = file_variants[0]
            self.logger.log_debug(f"Found request file: {candidate_path}")
            return self._process_request_file(candidate_path, extension, method, base_name)
            
        except Exception as e:
            # Handle any unexpected exceptions during execution
            error_msg = f"Failed to execute request '{request_file}': {str(e)}"
            self.logger.log_error(error_msg)
            return {"status": EnumConstants.STATUS_ERROR, "error": error_msg}
            
    def _execute_db_json(self, file_path: str, base_name: str) -> Dict[str, Any]:
        """
        Executes a database operation as defined in a structured JSON file.

        This method:
        1. Reads a JSON file containing DB configuration and query clauses
        2. Instantiates the appropriate database configuration and connector
        3. Connects to the database and executes the query
        4. Returns the result in a standardized format
        
        The method supports various database providers and query types through
        a flexible configuration mechanism.

        Args:
            file_path (str): Absolute path to the JSON file containing the DB configuration and query.
            base_name (str): Logical name of the file (used for logging and reference).

        Returns:
            Dict[str, Any]: Dictionary containing:
                - status: "success" or "error"
                - message: Description of the operation
                - data: Query results (if successful)
                - error: Error details (if unsuccessful)

        Raises:
            DatabaseOperationError: When an error occurs during database operations.
            ExecutionError: For other errors during processing.

        Example JSON Structure (DB_CONFIG expected):
        {
            "DB_CONFIG": {
                "use_host": "PERZ_AUTH",  // Host configuration key
                "db": "your_database",    // Target database name
                "provider": "mysql",      // Database provider
                "clause": {               // SQL clause components
                    "SELECT": "*",
                    "FROM": "your_table",
                    "WHERE": "column={value}"
                }
            }
        }
        """
        try:
            # Load and parse the JSON configuration
            self.logger.log_debug(f"Loading DB JSON configuration from: {file_path}")
            config_data = read_json_file(file_path=file_path)
            
            # Extract DB configuration section
            db_config_section = config_data.get("DB_CONFIG")
            if not db_config_section:
                raise DatabaseOperationError("Missing DB_CONFIG section in JSON file", operation="config_parsing")

            # Extract required configuration parameters
            host_key = db_config_section.get("use_host")
            target_database = db_config_section.get("db")
            db_provider = db_config_section.get("provider")
            db_query_clause = db_config_section.get("clause")
            store_config = db_config_section.get("store")
            # Validate required parameters
            if not all([host_key, target_database, db_provider, db_query_clause]):
                missing_params = [param for param, value in {
                    "use_host": host_key,
                    "db": target_database,
                    "provider": db_provider,
                    "clause": db_query_clause
                }.items() if not value]
                
                raise DatabaseOperationError(
                    f"Missing required DB configuration parameters: {', '.join(missing_params)}",
                    operation="config_validation"
                )

            # Map the host key to the corresponding config class and instantiate with the DB name
            try:
                db_config_class = DBHost[host_key.upper()].value
            except KeyError:
                raise DatabaseOperationError(
                    f"Invalid host key: {host_key}. Check DBHost enum for valid values.",
                    operation="host_resolution"
                )
                
            # Create database configuration instance
            db_instance_config = instantiate_config(db_config_class, database=target_database)

            # Create database connector
            self.logger.log_debug(f"Creating {db_provider} connector for {target_database}")
            db_connector = self._db_connection.create_connector(db_provider, db_instance_config)
            
            # Execute database operations within a proper connection lifecycle
            try:
                db_connector.connect()
                db_result = db_connector._execute_query(db_query_clause)
                print(db_result)
                _extracted_res = DependencyManager.extract_and_store_from_db_result(store_config=store_config,db_result=db_result)
                self.logger.log_info(f"extracted db results : {_extracted_res}")
            finally:
                # Ensure connection is closed even if query execution fails
                db_connector.close()

            # Log success and return standardized response
            self.logger.log_debug(f"Successfully executed DB JSON request: {base_name}")
            return {
                "status": EnumConstants.STATUS_SUCCESS, 
                "message": "DB operation executed successfully", 
                "data": db_result
            }

        except DatabaseOperationError as e:
            # Handle database-specific errors
            error_msg = f"Database operation failed for '{base_name}': {str(e)}"
            self.logger.log_error(error_msg)
            return {"status": EnumConstants.STATUS_ERROR, "error": error_msg}
            
        except Exception as e:
            # Handle unexpected errors
            error_msg = f"Failed to execute DB JSON request '{file_path}': {str(e)}"
            self.logger.log_error(error_msg)
            raise ExecutionError(error_msg, code=5000)