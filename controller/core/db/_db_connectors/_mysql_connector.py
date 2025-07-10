from abc import ABC, abstractmethod
import mysql.connector
from typing import Optional, Dict, Any, List, Tuple, Union
from db._db_connectors.base_db_connector import BaseDBConnector
from constants.db_config_constants._db_config import MySqlDBConfig
from utils.global_store import LocalStore
import re


class MySQLConnector(BaseDBConnector):
    """
    MySQL database connector that implements the BaseDBConnector interface.
    
    This connector provides a standardized way to interact with MySQL databases
    through configuration-based connections and query execution methods.
    It supports formatted query building with placeholder substitution.
    
    Attributes:
        config (MySqlDBConfig): Configuration parameters for database connection
        connection: MySQL connection object
        cursor: MySQL cursor object for executing queries
        local_store (LocalStore): Store for managing local variables and placeholders
    """
    
    def __init__(self, config: MySqlDBConfig):
        """
        Initialize the MySQL connector with the provided configuration.
        
        Args:
            config (MySqlDBConfig): Object containing connection parameters including
                                  host, port, username, password, and database name
        
        Raises:
            TypeError: If config is not an instance of MySqlDBConfig
        """
        if not isinstance(config, MySqlDBConfig):
            raise TypeError("Config must be an instance of MySqlDBConfig")
            
        self.config: MySqlDBConfig = config
        self.connection = None
        self.cursor = None
        self.local_store: LocalStore = LocalStore()

    @staticmethod
    def build_query_from_clause(clause: Dict[str, Any]) -> str:
        """
        Build a SQL query from a structured clause dictionary.
        
        This method constructs a complete SQL query string from components provided
        in the clause dictionary. It supports placeholder substitution using values
        from the LocalStore.
        
        Args:
            clause (Dict[str, Any]): Dictionary with SQL clause components
                Example:
                {
                    "SELECT": "*",
                    "FROM": "table_name",
                    "WHERE": "field1=value1 AND field2=value2",
                    "ORDER BY": "id DESC",
                    "LIMIT": "0, 1000"
                }
        
        Returns:
            str: The constructed SQL query string
            
        Raises:
            ValueError: If required clauses (SELECT, FROM) are missing
            KeyError: If a placeholder cannot be found in LocalStore
        """
        query_parts = []
        local_store: LocalStore = LocalStore()
        
        
        # Utility to replace placeholders in any clause
        def format_clause_part(part: str) -> str:
            """
            Format a clause part by replacing placeholders with values from LocalStore.
            
            Args:
                part (str): The clause part containing potential placeholders
                
            Returns:
                str: Formatted clause with placeholders replaced by values
                
            Raises:
                KeyError: If a placeholder key is not found in LocalStore
            """
            try:
                return re.sub(r"\{(.*?)\}", lambda m: f'"{local_store.get_value(m.group(1))}"', part)
            except KeyError as e:
                raise KeyError(f"Placeholder {e} not found in LocalStore") from e

        # Essential clauses
        if "SELECT" in clause:
            query_parts.append(f"SELECT {clause['SELECT']}")
        else:
            raise ValueError("SELECT clause is required")

        if "FROM" in clause:
            query_parts.append(f"FROM {clause['FROM']}")
        else:
            raise ValueError("FROM clause is required")

        # Optional clauses with formatting
        for key in ["WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT"]:
            if key in clause and clause[key]:
                formatted_part = format_clause_part(clause[key])
                query_parts.append(f'{key} {formatted_part}')

        return " ".join(query_parts)
    
    def connect(self) -> bool:
        """
        Establish a connection to the MySQL database using configuration parameters.
        
        This method attempts to connect to the MySQL database using the connection
        parameters specified in the config object. It creates both a connection
        and cursor object for future query execution.
        
        Returns:
            bool: True if connection successful, False otherwise
            
        Raises:
            mysql.connector.Error: If connection fails due to invalid credentials, 
                                  network issues, or other MySQL-related errors
        """
        try:
            self.connection = mysql.connector.connect(
                host=self.config.host,
                user=self.config.username,
                password=self.config.password,
                port=self.config.port,
                database=self.config.database
            )
            
            self.cursor = self.connection.cursor(dictionary=True)
            return True
        except mysql.connector.Error as err:
            print(f"Error connecting to MySQL: {err}")
            raise
        except Exception as e:
            print(f"Unexpected error during database connection: {e}")
            return False
    
    def close(self) -> bool:
        """
        Close the database connection and cursor.
        
        This method safely closes both the cursor and connection objects
        if they exist. It should be called when finished with database operations
        to free up resources and prevent connection leaks.
        
        Returns:
            bool: True if successfully closed, False otherwise
            
        Raises:
            mysql.connector.Error: If an error occurs while closing the connection
        """
        try:
            if self.cursor:
                self.cursor.close()
            
            if self.connection:
                self.connection.close()
                
            self.cursor = None
            self.connection = None
            return True
        except mysql.connector.Error as err:
            print(f"Error closing MySQL connection: {err}")
            raise
        except Exception as e:
            print(f"Unexpected error during connection closure: {e}")
            return False
        
    def reconnect(self):
        pass

    def is_connected(self):
        pass
    def _execute_query(self, clause: dict, params: tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        Execute a SQL query built from the provided clause dictionary.
        
        This method builds a SQL query using the build_query_from_clause method
        and executes it with the provided parameters. It handles both queries
        that return results (SELECT, SHOW, DESC) and those that modify data
        (INSERT, UPDATE, DELETE).
        
        Args:
            clause (dict): Dictionary containing SQL clause components
            params (tuple, optional): Parameters for the query for parameterized queries
            
        Returns:
            Optional[List[Dict[str, Any]]]: List of dictionaries containing query results
                                          for SELECT queries, None for modification queries
            
        Raises:
            ValueError: If not connected to the database or if clause structure is invalid
            mysql.connector.Error: If query execution fails
        """
        try:
            if not self.connection or not self.cursor:
                raise ValueError("Not connected to database. Call connect() before executing queries.")
                
            query = self.build_query_from_clause(clause=clause)
            
            self.cursor.execute(query, params or ())
            
            # For queries that return data
            if query.strip().upper().startswith(("SELECT", "SHOW", "DESC")):
                return self.cursor.fetchall()
            # For queries that modify data
            else:
                self.connection.commit()
                return None
                
        except mysql.connector.Error as err:
            print(f"Query execution error: {err}")
            # Rollback any changes if an error occurred during a modification query
            if self.connection and not query.strip().upper().startswith(("SELECT", "SHOW", "DESC")):
                self.connection.rollback()
            raise
        except Exception as e:
            print(f"Unexpected error during query execution: {e}")
            if self.connection:
                self.connection.rollback()
            return None