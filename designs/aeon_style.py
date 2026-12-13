from designs.base import HistoryDesign, strip_id
from utils.delta import compute_reverse_delta
from utils.rebuild import rebuild
from config import AEON_INTERVAL


class AeonStyle(HistoryDesign):
    """AeonG's anchor+delta strategy [6] adapted to JSON documents.

    A full copy (anchor) is stored every AEON_INTERVAL changes, reverse merge
    patches in between. Anchor placement counts updates and ignores their size.
    """
    name = "aeon_style"
    history_key = ("rid", "v")

    def __init__(self, interval: int = AEON_INTERVAL):
        super().__init__()
        self.interval = interval

    def reset(self, record_id):
        self.current.delete_many({"_id": record_id})
        self.history.delete_many({"rid": record_id})

    def insert(self, record):
        self.current.insert_one(record)

    def update(self, record_id, new_record):
        old = strip_id(self.current.find_one({"_id": record_id}))
        v = old["version"]
        if v % self.interval == 0:
            kind, body = "full", old
        else:
            kind, body = "delta", compute_reverse_delta(old, strip_id(new_record))
        self.history.insert_one({"rid": record_id, "v": v, "kind": kind, "body": body})
        self.current.replace_one({"_id": record_id}, new_record)

    def reconstruct(self, record_id, target_version):
        cur = strip_id(self.current.find_one({"_id": record_id}))
        if target_version > cur["version"] or target_version < 0:
            raise KeyError(f"version {target_version} of {record_id} not found")
        entries = self.history.find(
            {"rid": record_id, "v": {"$gte": target_version}}).sort("v", 1)
        doc, applied = rebuild(cur, cur["version"], entries, target_version, strict=False)
        self.last_delta_bytes = applied
        return doc

    def storage_bytes(self, record_id):
        docs = list(self.history.find({"rid": record_id}))
        docs += list(self.current.find({"_id": record_id}))
        return self._bson_bytes(docs)
