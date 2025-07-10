from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List, Tuple, Union

class BaseDBConnector(ABC):
    """
    Abstract base class that defines the interface for all database connectors.
    
    This class establishes a contract that all concrete database connector implementations
    must fulfill. It defines the essential methods required for database interactions
    such as connecting, closing connections, and executing queries.
    
    All database-specific connectors should inherit from this class and implement
    its abstract methods according to the specific database technology requirements.
    This allows for a unified interface across different database technologies.
    """
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Establish a connection to the database.
        
        This method should handle all the necessary steps to establish a connection
        to the specific database, including authentication, connection pooling if applicable,
        and initialization of any required resources.
        
        Returns:
            bool: True if connection successful, False otherwise
            
        Raises:
            ConnectionError: If unable to establish connection due to network issues
            AuthenticationError: If authentication fails
            Exception: For any other connection-related issues
        """
        pass

    @abstractmethod
    def close(self) -> bool:
        """
        Close the database connection.
        
        This method should properly close all open connections and release
        any acquired resources. It should be called when the connector is no longer
        needed to prevent resource leaks.
        
        Returns:
            bool: True if successfully closed, False otherwise
            
        Raises:
            ConnectionError: If an error occurs while closing the connection
            Exception: For any other closure-related issues
        """
        pass
    
    @abstractmethod
    def _execute_query(self, clause: Dict[str, Any] = None, params: Tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        Execute a query on the database.
        
        This method should build and execute a database query using the provided
        clause dictionary and parameters. It should handle both queries that return
        data (e.g., SELECT) and those that modify data (e.g., INSERT, UPDATE, DELETE).
        
        Args:
            clause (Dict[str, Any], optional): Dictionary containing query components
                                             such as SELECT, FROM, WHERE clauses
            params (Tuple, optional): Parameters for parameterized queries to
                                    prevent SQL injection
            
        Returns:
            Optional[List[Dict[str, Any]]]: Results of the query as a list of dictionaries
                                         for SELECT queries, or None for modification queries
            
        Raises:
            ValueError: If not connected to the database or if clause structure is invalid
            QueryError: If the query execution fails
            Exception: For any other query-related issues
        """
        pass
    
    @abstractmethod
    def is_connected(self) -> bool:
        """
        Check if the connector is currently connected to the database.
        
        This method should verify that the connection to the database is active
        and operational, potentially performing a simple test query if necessary.
        
        Returns:
            bool: True if connected and operational, False otherwise
        """
        pass
    
    @abstractmethod
    def reconnect(self) -> bool:
        """
        Attempt to reconnect to the database if the connection was lost.
        
        This method should handle reconnection logic, including proper cleanup
        of any existing connection resources before establishing a new connection.
        
        Returns:
            bool: True if reconnection successful, False otherwise
            
        Raises:
            ConnectionError: If unable to reconnect
            Exception: For any other reconnection-related issues
        """
        pass