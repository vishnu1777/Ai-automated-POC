from db._db_connectors.base_db_connector import BaseDBConnector
from db._db_connectors.kafka_connector import KafkaConnector
from constants.db_config_constants._db_config import DBProviders
from typing import TypeVar, Any, Type, Dict, Optional
from db._db_connectors._mysql_connector import MySQLConnector

T = TypeVar('T')

class DBConnectionFactory:
    """
    Factory class for creating database connections.
    
    This class centralizes the creation of database connectors and can be extended
    to support multiple database types and connection pooling. It implements the
    Factory design pattern to abstract connector creation logic from client code.
    
    The factory supports different database providers through a unified interface,
    allowing applications to switch between database technologies with minimal
    code changes.
    
    Supported providers:
        - MySQL: For MySQL database connections
        - Kafka: For Apache Kafka connections
    """
    
    @staticmethod
    def create_connector(provider: str, config: T) -> BaseDBConnector:
        """
        Create a database connector based on provider type and configuration.
        
        This method instantiates the appropriate connector based on the requested
        provider type and initializes it with the supplied configuration.
        The returned connector adheres to the BaseDBConnector interface.
        
        Args:
            provider (str): Type of database connector to create. 
                          Should match values defined in DBProviders enum.
            config (T): Connection configuration parameters specific 
                      to the requested provider type.
            
        Returns:
            BaseDBConnector: Concrete database connector instance 
                          initialized with the provided configuration.
            
        Raises:
            ValueError: If the provider is not supported or doesn't match DBProviders values.
            TypeError: If the configuration is not compatible with the requested provider.
            Exception: If there's an error initializing the connector.
        """
        try:
            # Validate provider parameter
            if not provider or not isinstance(provider, str):
                raise ValueError("Provider must be a non-empty string")
                
            # MySQL connector creation
            if provider.lower() == DBProviders.MYSQL.value:
                try:
                    return MySQLConnector(config)
                except TypeError as e:
                    raise TypeError(f"Invalid MySQL configuration: {e}") from e
                except Exception as e:
                    raise Exception(f"Error creating MySQL connector: {e}") from e
                    
            # Kafka connector creation
            elif provider.lower() == DBProviders.KAFKA.value:
                try:
                    return KafkaConnector(config)
                except TypeError as e:
                    raise TypeError(f"Invalid Kafka configuration: {e}") from e
                except Exception as e:
                    raise Exception(f"Error creating Kafka connector: {e}") from e
                    
            # Unsupported provider
            else:
                supported_providers = DBConnectionFactory.get_supported_providers()
                raise ValueError(
                    f"Unsupported provider type: '{provider}'. "
                    f"Supported types are: {', '.join(supported_providers)}"
                )
                
        except Exception as e:
            # Catch-all for unexpected errors
            if not isinstance(e, (ValueError, TypeError)):
                raise Exception(f"Unexpected error creating database connector: {e}") from e
            raise
    
    @classmethod
    def get_supported_providers(cls) -> list:
        """
        Get a list of all supported database providers.
        
        Returns:
            list: List of provider names (strings) supported by the factory
        """
        return [provider.value for provider in DBProviders]
        
    @classmethod
    def create_and_connect(cls, provider: str, config: T) -> Optional[BaseDBConnector]:
        """
        Create a connector and establish the connection in one step.
        
        This is a convenience method that creates the appropriate connector
        and immediately attempts to establish a connection to the target database.
        
        Args:
            provider (str): Type of database connector to create
            config (T): Connection configuration parameters
            
        Returns:
            Optional[BaseDBConnector]: Connected database connector or None if connection failed
            
        Raises:
            ValueError: If provider is not supported
            TypeError: If configuration is incompatible
            Exception: If connector creation or connection fails
        """
        try:
            connector = cls.create_connector(provider, config)
            if connector.connect():
                return connector
            else:
                return None
        except Exception as e:
            raise Exception(f"Failed to create and connect using provider '{provider}': {e}") from e