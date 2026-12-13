from designs.base import HistoryDesign, strip_id
from utils.delta import compute_reverse_delta, apply_reverse_delta, delta_bytes


class ChangesOnly(HistoryDesign):
    """Delta-only: one reverse merge patch per update, no anchors."""
    name = "changes_only"

    def reset(self, record_id):
        self.current.delete_many({"_id": record_id})
        self.history.delete_many({"record_id": record_id})

    def insert(self, record):
        self.current.insert_one(record)

    def update(self, record_id, new_record):
        old = strip_id(self.current.find_one({"_id": record_id}))
        delta = compute_reverse_delta(old, strip_id(new_record))
        self.history.insert_one({"record_id": record_id, "version": old["version"], "delta": delta})
        self.current.replace_one({"_id": record_id}, new_record)

    def reconstruct(self, record_id, target_version):
        cur = strip_id(self.current.find_one({"_id": record_id}))
        if target_version > cur["version"] or target_version < 0:
            raise KeyError(f"version {target_version} of {record_id} not found")
        steps = self.history.find(
            {"record_id": record_id, "version": {"$gte": target_version}}
        ).sort("version", -1)
        doc, applied = cur, 0
        for step in steps:
            doc = apply_reverse_delta(doc, step["delta"])
            applied += delta_bytes(step["delta"])
        self.last_delta_bytes = applied
        return doc

    def storage_bytes(self, record_id):
        docs = list(self.history.find({"record_id": record_id}))
        docs += list(self.current.find({"_id": record_id}))
        return self._bson_bytes(docs)
