from designs.base import HistoryDesign, strip_id


class CopyEverything(HistoryDesign):
    """MongoDB two-collection pattern [1]-[3]: whole old versions in a history collection."""
    name = "copy_everything"

    def reset(self, record_id):
        self.current.delete_many({"_id": record_id})
        self.history.delete_many({"record_id": record_id})

    def insert(self, record):
        self.current.insert_one(record)

    def update(self, record_id, new_record):
        old = strip_id(self.current.find_one({"_id": record_id}))
        self.history.insert_one({**old, "record_id": record_id})
        self.current.replace_one({"_id": record_id}, new_record)

    def reconstruct(self, record_id, target_version):
        self.last_delta_bytes = 0
        doc = self.history.find_one({"record_id": record_id, "version": target_version})
        if doc:
            doc.pop("_id", None)
            doc.pop("record_id", None)
            return doc
        cur = self.current.find_one({"_id": record_id})
        if cur is None or cur["version"] != target_version:
            raise KeyError(f"version {target_version} of {record_id} not found")
        return strip_id(cur)

    def storage_bytes(self, record_id):
        docs = list(self.history.find({"record_id": record_id}))
        docs += list(self.current.find({"_id": record_id}))
        return self._bson_bytes(docs)
