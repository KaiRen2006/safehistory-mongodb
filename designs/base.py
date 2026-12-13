from abc import ABC, abstractmethod
import bson
from pymongo import MongoClient, ASCENDING
from config import MONGO_URI, DB_NAME


def strip_id(doc: dict) -> dict:
    return {k: v for k, v in doc.items() if k != "_id"}


class HistoryDesign(ABC):
    """Common interface. Every design owns two collections:
    <name>_current and <name>_history (Inside-record uses only the first)."""
    name: str = "base"
    history_key = ("record_id", "version")   # unique index on every history collection

    def __init__(self):
        self.client = MongoClient(MONGO_URI)
        self.db = self.client[DB_NAME]
        self.current = self.db[f"{self.name}_current"]
        self.history = self.db[f"{self.name}_history"]
        self.last_delta_bytes = 0            # delta bytes applied by the last reconstruct()
        if self.history_key:
            self.history.create_index([(k, ASCENDING) for k in self.history_key], unique=True)

    @abstractmethod
    def reset(self, record_id: str): ...

    @abstractmethod
    def insert(self, record: dict): ...

    @abstractmethod
    def update(self, record_id: str, new_record: dict): ...

    @abstractmethod
    def reconstruct(self, record_id: str, target_version: int) -> dict: ...

    @abstractmethod
    def storage_bytes(self, record_id: str) -> int: ...

    @staticmethod
    def _bson_bytes(docs) -> int:
        """Stored size: BSON size of each document (what MongoDB keeps)."""
        return sum(len(bson.encode(d)) for d in docs)

    def drop_all(self):
        self.current.drop()
        self.history.drop()
        if self.history_key:
            self.history.create_index([(k, ASCENDING) for k in self.history_key], unique=True)

    def close(self):
        self.client.close()
