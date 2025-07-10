from enum import Enum
from dataclasses import dataclass, field
from typing import Type, Dict, TypeVar
from abc import ABC

# Step 3: Create a generic `instantiate_config` function
T = TypeVar("T")

def instantiate_config(cls: Type[T], **kwargs) -> T:
    """
    Instantiate a configuration class with given keyword arguments.

    Args:
        cls (Type[T]): The class type to instantiate.
        **kwargs: Keyword arguments to pass to the class constructor.

    Returns:
        T: An instance of the given configuration class.
    """
    return cls(**kwargs)

class DBProviders(Enum):
    """
    Enumeration for supported database provider types.
    """
    MYSQL = 'mysql'
    POSTGRESQL = 'postgresql'
    SQLITE = 'sqlite'
    ORACLE = 'oracle'
    SQLSERVER = 'sqlserver'
    KAFKA = 'kafka'
    REDIS = 'redis'
    MONGODB = 'mongodb'

@dataclass
class MySqlDBConfig(ABC):
    """
    Abstract base configuration class for MySQL-like databases.
    """
    host: str
    username: str
    password: str
    port: int
    database: str

@dataclass
class PerzDBConfig(MySqlDBConfig):
    """
    Concrete MySQL configuration for the Perz (Personalization) database.
    """
    host: str = "rb-perz-auth-db1.ccoqqognomd8.ap-southeast-1.rds.amazonaws.com"
    username: str = "rb_perz_user"
    password: str = "BetterTimeRBPerz@675$"
    port: int = 3306
    database: str = ""

@dataclass
class KafkaConfig:
    """
    Configuration holder for Kafka environments (DEV, PROD, TEST).
    """
    LMB_LTR_LOGS_DEV: Dict[str, any] = field(default_factory=lambda: {
        "bootstrap_servers": ["mum-stream1.redbus.com", "mum-stream2.redbus.com", "mum-stream3.redbus.com"],
        "group_id": "capi-automation-dev",
        "auto_offset_reset": "earliest",
        "test_topic": "lmb_ltr_logs"
    })
    LMB_LTR_LOGS_PROD: Dict[str, any] = field(default_factory=lambda: {
        "bootstrap_servers": ["mum-stream1.redbus.com", "mum-stream2.redbus.com", "mum-stream3.redbus.com"],
        "group_id": "capi-automation-prod",
        "auto_offset_reset": "earliest",
        "test_topic": "lmb_ltr_logs"
    })
    LMB_LTR_LOGS_TEST: Dict[str, any] = field(default_factory=lambda: {
        "bootstrap_servers": ["mum-stream1.redbus.com", "mum-stream2.redbus.com", "mum-stream3.redbus.com"],
        "group_id": "capi-automation-test",
        "auto_offset_reset": "earliest",
        "test_topic": "lmb_ltr_logs"
    })

class DBHost(Enum):
    """
    Enumeration to map logical host keys to their configuration classes.
    """
    PERZ_AUTH = PerzDBConfig
    KAFKA = KafkaConfig
