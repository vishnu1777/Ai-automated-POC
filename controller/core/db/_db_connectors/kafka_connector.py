# db/kafka_connector.py

import json
from typing import List, Dict, Any, Optional, Union, TypeVar
from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError, KafkaTimeoutError, NoBrokersAvailable

from db._db_connectors.base_db_connector import BaseDBConnector
from manager.logger_manager import LoggerManager

T = TypeVar('T')

class KafkaConnector(BaseDBConnector):
    """
    KafkaConnector handles connection to Kafka for both producing and consuming messages.
    
    This connector provides methods to connect to Kafka brokers, produce messages
    to topics, and consume messages from subscribed topics. It inherits from 
    BaseDBConnector to maintain a unified database interface across the application.
    
    The connector supports both synchronous and asynchronous message production,
    as well as batch message consumption with configurable timeouts.
    
    Attributes:
        bootstrap_servers (str): Comma-separated list of Kafka broker addresses
        group_id (str): Consumer group identifier for this consumer
        auto_offset_reset (str): Policy for offset reset ('earliest', 'latest', 'none')
        TEST_TOPIC (str): Default topic name for testing connectivity
        consumer (KafkaConsumer): Kafka consumer instance
        producer (KafkaProducer): Kafka producer instance
        logger (LoggerManager): Logger instance for this connector
    """

    def __init__(self, kafka_config: T):
        """
        Initialize a Kafka connector with the specified configuration.
        
        Args:
            kafka_config (T): Configuration dictionary containing Kafka connection settings
                              including bootstrap_servers, group_id, auto_offset_reset,
                              and test_topic.
                              
        Raises:
            KeyError: If required configuration parameters are missing
            ValueError: If configuration parameters have invalid values
        """
        try:
            self.bootstrap_servers = kafka_config["bootstrap_servers"]
            self.group_id = kafka_config["group_id"]
            self.auto_offset_reset = kafka_config["auto_offset_reset"]
            self.TEST_TOPIC = kafka_config["test_topic"]
            
            # Validate configuration
            if not self.bootstrap_servers:
                raise ValueError("Bootstrap servers cannot be empty")
            if not self.group_id:
                raise ValueError("Consumer group ID cannot be empty")
            if self.auto_offset_reset not in ["earliest", "latest", "none"]:
                raise ValueError("Auto offset reset must be one of: earliest, latest, none")
                
            self.consumer = None
            self.producer = None
            self.logger = LoggerManager(self.__class__.__name__)
            
        except KeyError as ke:
            error_msg = f"Missing required Kafka configuration parameter: {ke}"
            print(f"❌ {error_msg}")
            raise KeyError(error_msg) from ke
        except Exception as e:
            error_msg = f"Error initializing Kafka connector: {e}"
            print(f"❌ {error_msg}")
            raise ValueError(error_msg) from e

    def _execute_query(self, clause: Dict[str, Any] = None, params: tuple = None) -> Optional[List[Dict[str, Any]]]:
        """
        Execute a query-like operation on Kafka.
        
        This method is implemented to satisfy the BaseDBConnector interface.
        For Kafka connectors, querying is not a native operation, so this method
        can be used for specialized operations like consuming messages with filters.
        
        Args:
            clause (Dict[str, Any], optional): Dictionary containing operation parameters
                                             such as topic, filters, or transformations
            params (tuple, optional): Additional parameters for the operation
            
        Returns:
            Optional[List[Dict[str, Any]]]: Results of the operation, if applicable
            
        Raises:
            NotImplementedError: By default, as specific implementations should override this
        """
        raise NotImplementedError("Direct query execution not supported for Kafka connector")

    def is_connected(self) -> bool:
        """
        Check if the Kafka consumer and producer are connected to the broker.
        
        This method verifies that both consumer and producer can communicate
        with at least one Kafka broker in the cluster.
        
        Returns:
            bool: True if connected to at least one broker, False otherwise
        """
        connected = False
        try:
            # Check consumer connection
            if self.consumer:
                # Get topics to verify connection works
                self.consumer.topics()
                connected = True
                
            # Check producer connection if needed
            if not connected and self.producer:
                # Try to get metrics to verify connection
                metrics = self.producer.metrics()
                if metrics:
                    connected = True
                    
            return connected
        except KafkaError:
            return False
        except Exception as e:
            self.logger.log_error(f"❌ Error checking Kafka connection: {e}")
            print(f"❌ Error checking Kafka connection: {e}")
            return False
    
    def reconnect(self) -> bool:
        """
        Attempt to reconnect to Kafka brokers if the connection was lost.
        
        This method closes any existing connections and establishes new ones
        to ensure fresh connections to the Kafka cluster.
        
        Returns:
            bool: True if reconnection successful, False otherwise
            
        Raises:
            ConnectionError: If reconnection fails
        """
        try:
            # Close existing connections
            self.close()
            
            # Reconnect consumer
            self.connect()
            
            # Reconnect producer if it was previously initialized
            if hasattr(self, '_producer_was_initialized') and self._producer_was_initialized:
                self.producer = KafkaProducer(
                    bootstrap_servers=self.bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    key_serializer=lambda k: k.encode('utf-8') if k else None
                )
                
            self.logger.log_info("✅ Successfully reconnected to Kafka")
            print("✅ Successfully reconnected to Kafka")
            return True
            
        except KafkaError as ke:
            self.logger.log_error(f"❌ Failed to reconnect to Kafka: {ke}")
            print(f"❌ Failed to reconnect to Kafka: {ke}")
            raise ConnectionError(f"Failed to reconnect to Kafka: {str(ke)}") from ke
        except Exception as e:
            self.logger.log_error(f"❌ Unexpected error during Kafka reconnection: {e}")
            print(f"❌ Unexpected error during Kafka reconnection: {e}")
            return False

    def connect(self) -> bool:
        """
        Initialize and connect the Kafka consumer with the configured settings.
        
        This method establishes a connection to the Kafka broker cluster and
        creates a consumer instance for later message consumption.
        
        Returns:
            bool: True if connection successful, False otherwise
        
        Raises:
            KafkaError: If connection to Kafka brokers fails
            ValueError: If configuration parameters are invalid
            ConnectionError: For general connection issues
        """
        try:
            self.consumer = KafkaConsumer(
                group_id=self.group_id,
                bootstrap_servers=self.bootstrap_servers,
                auto_offset_reset=self.auto_offset_reset,
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                # Add reasonable timeouts to detect connection issues faster
                session_timeout_ms=10000,
                request_timeout_ms=15000
            )
            self.logger.log_info("✅ Kafka consumer connected.")
            print("✅ Kafka consumer connected.")
            return True
            
        except NoBrokersAvailable as nbe:
            self.logger.log_error(f"❌ No Kafka brokers available: {nbe}")
            print(f"❌ No Kafka brokers available: {nbe}")
            raise ConnectionError(f"No Kafka brokers available at {self.bootstrap_servers}") from nbe
            
        except KafkaTimeoutError as kte:
            self.logger.log_error(f"❌ Kafka connection timeout: {kte}")
            print(f"❌ Kafka connection timeout: {kte}")
            raise ConnectionError(f"Timed out connecting to Kafka brokers at {self.bootstrap_servers}") from kte
            
        except KafkaError as ke:
            self.logger.log_error(f"❌ Kafka connection error: {ke}")
            print(f"❌ Kafka connection error: {ke}")
            raise
            
        except ValueError as ve:
            self.logger.log_error(f"❌ Invalid configuration: {ve}")
            print(f"❌ Invalid configuration: {ve}")
            raise
            
        except Exception as e:
            self.logger.log_error(f"❌ Failed to connect Kafka consumer: {e}")
            print(f"❌ Failed to connect Kafka consumer: {e}")
            raise ConnectionError(f"Failed to establish Kafka connection: {str(e)}") from e

    def close(self) -> bool:
        """
        Close the Kafka consumer and producer connections gracefully.
        
        This method ensures resources are properly released when the connector
        is no longer needed, preventing resource leaks and connection issues.
        
        Returns:
            bool: True if successfully closed, False otherwise
        """
        success = True
        
        # Close consumer
        if self.consumer:
            try:
                self.consumer.close(autocommit=True)
                self.consumer = None
                self.logger.log_info("🔌 Kafka consumer closed.")
                print("🔌 Kafka consumer closed.")
            except Exception as e:
                self.logger.log_error(f"❌ Error closing Kafka consumer: {e}")
                print(f"❌ Error closing Kafka consumer: {e}")
                success = False
        
        # Close producer
        if self.producer:
            try:
                self.producer.flush()  # Ensure all messages are sent
                self.producer.close()
                self.producer = None
                self.logger.log_info("🔌 Kafka producer closed.")
                print("🔌 Kafka producer closed.")
            except Exception as e:
                self.logger.log_error(f"❌ Error closing Kafka producer: {e}")
                print(f"❌ Error closing Kafka producer: {e}")
                success = False
                
        return success

    def produce_message(self, topic: str, value: dict, key: str = None) -> bool:
        """
        Produce a message to the specified Kafka topic.
        
        This method initializes a producer if needed and sends a message to
        the specified Kafka topic with the provided value and optional key.
        
        Args:
            topic (str): Kafka topic name to publish the message to
            value (dict): Message payload as a dictionary
            key (str, optional): Message key for partitioning, defaults to None
            
        Returns:
            bool: True if message was successfully sent, False otherwise
            
        Raises:
            KafkaError: If message production fails
            ConnectionError: If producer cannot be initialized
            ValueError: If topic is empty or value is not a dictionary
        """
        # Validate inputs
        if not topic:
            raise ValueError("Topic name cannot be empty")
        if not isinstance(value, dict):
            raise ValueError("Message value must be a dictionary")
            
        # Initialize producer if needed
        if not self.producer:
            try:
                self.producer = KafkaProducer(
                    bootstrap_servers=self.bootstrap_servers,
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    key_serializer=lambda k: k.encode('utf-8') if k else None,
                    # Add retry and timeout configuration
                    retries=3,
                    request_timeout_ms=10000
                )
                self._producer_was_initialized = True
                self.logger.log_info("✅ Kafka producer initialized.")
                print("✅ Kafka producer initialized.")
            except NoBrokersAvailable as nbe:
                self.logger.log_error(f"❌ No Kafka brokers available: {nbe}")
                print(f"❌ No Kafka brokers available: {nbe}")
                raise ConnectionError(f"No Kafka brokers available at {self.bootstrap_servers}") from nbe
            except KafkaError as ke:
                self.logger.log_error(f"❌ Failed to initialize Kafka producer: {ke}")
                print(f"❌ Failed to initialize Kafka producer: {ke}")
                raise ConnectionError(f"Cannot initialize Kafka producer: {str(ke)}") from ke
            except Exception as e:
                self.logger.log_error(f"❌ Failed to initialize Kafka producer: {e}")
                print(f"❌ Failed to initialize Kafka producer: {e}")
                raise ConnectionError(f"Failed to initialize Kafka producer: {str(e)}") from e

        # Send message
        try:
            future = self.producer.send(topic, key=key, value=value)
            # Wait for send to complete to catch errors
            record_metadata = future.get(timeout=10)
            self.producer.flush()
            
            self.logger.log_info(f"✅ Message sent to topic '{topic}', partition {record_metadata.partition}, offset {record_metadata.offset}")
            print(f"✅ Message sent to topic '{topic}', partition {record_metadata.partition}, offset {record_metadata.offset}")
            return True
            
        except KafkaTimeoutError as kte:
            self.logger.log_error(f"❌ Timeout sending message to topic '{topic}': {kte}")
            print(f"❌ Timeout sending message to topic '{topic}': {kte}")
            raise KafkaError(f"Timeout sending message to topic '{topic}': {str(kte)}") from kte
            
        except KafkaError as ke:
            self.logger.log_error(f"❌ Failed to produce message: {ke}")
            print(f"❌ Failed to produce message: {ke}")
            raise
            
        except Exception as e:
            self.logger.log_error(f"❌ Failed to produce message: {e}")
            print(f"❌ Failed to produce message: {e}")
            raise ValueError(f"Failed to produce message: {str(e)}") from e

    def consume_messages(self, max_messages: int = 100, timeout_ms: int = 5000) -> List[dict]:
        """
        Consume messages from the configured test topic.
        
        This method subscribes to the test topic and polls for messages,
        returning the consumed messages as a list of dictionaries.
        
        Args:
            max_messages (int, optional): Maximum number of messages to consume in one poll,
                                        defaults to 100
            timeout_ms (int, optional): Time in milliseconds to wait for messages,
                                      defaults to 5000
            
        Returns:
            List[dict]: List of consumed message values
            
        Raises:
            KafkaError: If message consumption fails
            ConnectionError: If consumer is not properly initialized
            ValueError: If parameters are invalid
        """
        # Validate parameters
        if max_messages <= 0:
            raise ValueError("Maximum messages must be greater than zero")
        if timeout_ms <= 0:
            raise ValueError("Timeout must be greater than zero milliseconds")
            
        # Check consumer initialization
        if not self.consumer:
            raise ConnectionError("Consumer not initialized. Call connect() first.")
            
        messages = []

        try:
            # Subscribe to topic
            self.consumer.subscribe([self.TEST_TOPIC])
            self.logger.log_info(f"🔍 Subscribed to topic: {self.TEST_TOPIC}")
            print(f"🔍 Subscribed to topic: {self.TEST_TOPIC}")

            # Poll for messages with timeout
            raw_msgs = self.consumer.poll(timeout_ms=timeout_ms, max_records=max_messages)
            
            # Process received messages
            for _, msgs in raw_msgs.items():
                for msg in msgs:
                    # Include metadata with message if it might be useful
                    message_data = {
                        "value": msg.value,
                        "metadata": {
                            "topic": msg.topic,
                            "partition": msg.partition,
                            "offset": msg.offset,
                            "timestamp": msg.timestamp
                        }
                    }
                    messages.append(msg.value)  # Keep original behavior

            self.logger.log_info(f"📦 Consumed {len(messages)} message(s) from topic '{self.TEST_TOPIC}'")
            print(f"📦 Consumed {len(messages)} message(s) from topic '{self.TEST_TOPIC}'")
            
        except KafkaTimeoutError:
            # Timeout is not necessarily an error - might just mean no messages available
            self.logger.log_info(f"⏱️ No messages available within timeout period from topic '{self.TEST_TOPIC}'")
            print(f"⏱️ No messages available within timeout period from topic '{self.TEST_TOPIC}'")
            
        except KafkaError as ke:
            self.logger.log_error(f"⚠️ Kafka error while consuming messages: {ke}")
            print(f"⚠️ Kafka error while consuming messages: {ke}")
            raise
            
        except Exception as e:
            self.logger.log_error(f"⚠️ Error while consuming messages: {e}")
            print(f"⚠️ Error while consuming messages: {e}")
            raise ValueError(f"Failed to consume messages: {str(e)}") from e

        return messages
        
    def consume_from_topic(self, topic: str, max_messages: int = 100, timeout_ms: int = 5000) -> List[dict]:
        """
        Consume messages from a specified Kafka topic.
        
        This method allows consuming from any topic, not just the test topic.
        It subscribes to the specified topic and polls for messages.
        
        Args:
            topic (str): Kafka topic to consume messages from
            max_messages (int, optional): Maximum number of messages to consume,
                                        defaults to 100
            timeout_ms (int, optional): Time in milliseconds to wait for messages,
                                      defaults to 5000
            
        Returns:
            List[dict]: List of consumed message values
            
        Raises:
            ValueError: If topic is empty or parameters are invalid
            ConnectionError: If consumer is not initialized
            KafkaError: If message consumption fails
        """
        # Validate parameters
        if not topic:
            raise ValueError("Topic name cannot be empty")
        if max_messages <= 0:
            raise ValueError("Maximum messages must be greater than zero")
        if timeout_ms <= 0:
            raise ValueError("Timeout must be greater than zero milliseconds")
            
        # Check consumer initialization
        if not self.consumer:
            raise ConnectionError("Consumer not initialized. Call connect() first.")
            
        messages = []

        try:
            # Subscribe to specified topic
            self.consumer.subscribe([topic])
            self.logger.log_info(f"🔍 Subscribed to topic: {topic}")
            print(f"🔍 Subscribed to topic: {topic}")

            # Poll for messages with timeout
            raw_msgs = self.consumer.poll(timeout_ms=timeout_ms, max_records=max_messages)
            
            # Process received messages
            for _, msgs in raw_msgs.items():
                for msg in msgs:
                    messages.append(msg.value)

            self.logger.log_info(f"📦 Consumed {len(messages)} message(s) from topic '{topic}'")
            print(f"📦 Consumed {len(messages)} message(s) from topic '{topic}'")
            
        except KafkaTimeoutError:
            # Timeout is not necessarily an error - might just mean no messages available
            self.logger.log_info(f"⏱️ No messages available within timeout period from topic '{topic}'")
            print(f"⏱️ No messages available within timeout period from topic '{topic}'")
            
        except KafkaError as ke:
            self.logger.log_error(f"⚠️ Kafka error while consuming messages from topic '{topic}': {ke}")
            print(f"⚠️ Kafka error while consuming messages from topic '{topic}': {ke}")
            raise
            
        except Exception as e:
            self.logger.log_error(f"⚠️ Error while consuming messages from topic '{topic}': {e}")
            print(f"⚠️ Error while consuming messages from topic '{topic}': {e}")
            raise

        return messages