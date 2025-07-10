import redis
import json
import time
from db._db_connectors.base_db_connector import BaseDBConnector

class RedisConnector(BaseDBConnector):
    def __init__(self, host: str, port: int, db: int):
        self.host = host
        self.port = port
        self.db = db
        self.client = None

    def connect(self):
        self.client = redis.StrictRedis(host=self.host, port=self.port, db=self.db, decode_responses=True)
        return self.client

    def close(self):
        # redis-py doesn't have a close method; this is a placeholder for cleanup
        self.client = None

    def zrange_by_score(self, key: str, start: int, end: int):
        return self.client.zrangebyscore(key, start, end)

    def get_messages(self, key: str, days: int = 90):
        start, end = self._calculate_epoch_time(days)
        entries = self.zrange_by_score(key, start, end)
        messages = []

        for entry in entries:
            try:
                data = json.loads(entry)
                messages.append(data.get("message", entry) if isinstance(data, dict) else entry)
            except Exception:
                messages.append(entry)

        return messages

    def _calculate_epoch_time(self, days: int):
        now = int(time.time())
        start = now - days * 86400
        return start, now
