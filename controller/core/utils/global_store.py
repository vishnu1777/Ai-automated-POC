import threading


class GlobalStore:
    """
    Singleton class for global shared data storage.

    This class allows setting, getting, and retrieving all values
    in a globally accessible dictionary. Only one instance of this
    class will ever exist across the application.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GlobalStore, cls).__new__(cls)
            cls._instance._store = {}  # Shared global store
        return cls._instance

    def set_value(self, key, value):
        """
        Sets a key-value pair in the global store.

        Args:
            key (str): The key to store.
            value (Any): The value associated with the key.
        """
        try:
            self._store[key] = value
        except Exception as e:
            print(f"[GlobalStore] Error setting value: {e}")

    def get_value(self, key):
        """
        Retrieves a value by key from the global store.

        Args:
            key (str): The key to retrieve.

        Returns:
            Any: The stored value, or None if not found.
        """
        try:
            return self._store.get(key)
        except Exception as e:
            print(f"[GlobalStore] Error getting value: {e}")
            return None

    def get_all_values(self):
        """
        Returns all key-value pairs stored in the global store.

        Returns:
            dict: The entire global store.
        """
        try:
            return self._store
        except Exception as e:
            print(f"[GlobalStore] Error retrieving all values: {e}")
            return {}
    

class LocalStore:
    """
    Thread-local storage for per-thread scenario data.

    Each thread gets its own isolated store, preventing interference across threads.
    """
    _thread_local = threading.local()

    def __init__(self):
        try:
            if not hasattr(self._thread_local, "store"):
                self._thread_local.store = {}
        except Exception as e:
            print(f"[LocalStore] Error initializing local store: {e}")

    def set_value(self, key, value):
        """
        Stores a key-value pair in the local store for the current thread.

        Args:
            key (str): The key to store.
            value (Any): The value to store.
        """
        try:
            self._thread_local.store[key] = value
        except Exception as e:
            print(f"[LocalStore] Error setting value: {e}")

    def get_value(self, key):
        """
        Retrieves a value by key from the local store for the current thread.

        Args:
            key (str): The key to retrieve.

        Returns:
            Any: The stored value, or None if not found.
        """
        try:
            return self._thread_local.store.get(key)
        except Exception as e:
            print(f"[LocalStore] Error getting value: {e}")
            return None

    def erase(self, key):
        """
        Deletes a key from the local store for the current thread if it exists.

        Args:
            key (str): The key to delete.
        """
        try:
            if key in self._thread_local.store:
                del self._thread_local.store[key]
        except Exception as e:
            print(f"[LocalStore] Error erasing key: {e}")

    def has_key(self, key) -> bool:
        """
        Checks if a key exists in the local store for the current thread.

        Args:
            key (str): The key to check.

        Returns:
            bool: True if key exists and has a truthy value, False otherwise.
        """
        try:
            return True if self._thread_local.store.get(key) else False
        except Exception as e:
            print(f"[LocalStore] Error checking key existence: {e}")
            return False

    def get_all_values(self):
        """
        Returns all stored key-value pairs for the current thread.

        Returns:
            dict: The local store for the current thread.
        """
        try:
            return self._thread_local.store
        except Exception as e:
            print(f"[LocalStore] Error retrieving all values: {e}")
            return {}

    def reset(self):
        """
        Resets (clears) the store for the current thread.
        """
        try:
            self._thread_local.store = {}
        except Exception as e:
            print(f"[LocalStore] Error resetting store: {e}")
