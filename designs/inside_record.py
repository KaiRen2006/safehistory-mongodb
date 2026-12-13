from designs.base import HistoryDesign, strip_id
from utils.delta import compute_reverse_delta, apply_reverse_delta, delta_bytes


class InsideRecord(HistoryDesign):
    """All old versions kept as reverse deltas inside the current document."""
    name = "inside_record"
    history_key = None               # no history collection

    def reset(self, record_id):
        self.current.delete_many({"_id": record_id})

    def insert(self, record):
        doc = dict(record)
        doc["_history"] = []
        self.current.insert_one(doc)

    def update(self, record_id, new_record):
        doc = self.current.find_one({"_id": record_id})
        hist = doc.pop("_history")
        old = strip_id(doc)
        hist.append({"version": old["version"],
                     "delta": compute_reverse_delta(old, strip_id(new_record))})
        new_doc = dict(new_record)
        new_doc["_history"] = hist
        self.current.replace_one({"_id": record_id}, new_doc)

    def reconstruct(self, record_id, target_version):
        doc = self.current.find_one({"_id": record_id})
        hist = doc.pop("_history", [])
        cur = strip_id(doc)
        if target_version > cur["version"] or target_version < 0:
            raise KeyError(f"version {target_version} of {record_id} not found")
        applied = 0
        for step in sorted(hist, key=lambda s: s["version"], reverse=True):
            if step["version"] >= target_version:
                cur = apply_reverse_delta(cur, step["delta"])
                applied += delta_bytes(step["delta"])
        self.last_delta_bytes = applied
        return cur

    def storage_bytes(self, record_id):
        return self._bson_bytes(self.current.find({"_id": record_id}))
