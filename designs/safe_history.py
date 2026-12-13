"""SafeHistory: size-based anchors + per-version digests + hash chain + safe retry.

Collections (report, Section III-B):
  safe_history_current : {_id, v, doc, s, b, r, head}
      v = current version, doc = record body, s = serialised size of doc,
      b = delta bytes since the last full copy, r = length of that run,
      head = chain link of the newest history entry
  safe_history_history : {rid, v, kind, body, fp, link}  (unique index on (rid, v))
"""
from bson.binary import Binary  # noqa: F401  (bytes are stored as BSON binary)
from pymongo.errors import DuplicateKeyError

from designs.base import HistoryDesign, strip_id
from utils.delta import compute_reverse_delta, delta_bytes, doc_bytes
from utils.hashing import GENESIS, fingerprint, chain_link
from utils.rebuild import rebuild, TamperError
from config import ANCHOR_ALPHA, ANCHOR_CAP

# Roles (report, Section III-C "Safe retry and access"): enforced here, in the
# Python interface. scripts/mongo_roles.js defines the same policy as MongoDB roles.
ROLES = {
    "writer": {"read", "write"},      # may add history, never change or delete it
    "reader": {"read"},
    "auditor": {"read", "audit"},
}


class StaleUpdate(Exception):
    """The current record changed since it was read (version guard failed)."""


class SafeHistory(HistoryDesign):
    name = "safe_history"
    history_key = ("rid", "v")

    def __init__(self, role: str = "writer", alpha: float = ANCHOR_ALPHA, cap: int = ANCHOR_CAP):
        super().__init__()
        if role not in ROLES:
            raise ValueError(f"unknown role {role!r}")
        self.role, self.alpha, self.cap = role, alpha, cap

    def _require(self, permission: str):
        if permission not in ROLES[self.role]:
            raise PermissionError(f"role {self.role!r} may not {permission}")

    # ------------------------------------------------------------------ writes
    def reset(self, record_id):
        """Test/experiment helper (administrator action, not part of the role policy)."""
        self.current.delete_many({"_id": record_id})
        self.history.delete_many({"rid": record_id})

    def insert(self, record):
        self._require("write")
        doc = strip_id(record)
        self.current.insert_one({
            "_id": record["_id"], "v": doc["version"], "doc": doc,
            "s": doc_bytes(doc), "b": 0, "r": 0, "head": GENESIS,
        })

    def update(self, record_id, new_record):
        """Algorithm 1 (SafeUpdate)."""
        self._require("write")
        cur = self.current.find_one({"_id": record_id})
        new_doc = strip_id(new_record)
        delta = compute_reverse_delta(cur["doc"], new_doc)
        dsz = delta_bytes(delta)
        b, r = cur["b"], cur["r"]
        if b + dsz > self.alpha * cur["s"] or r >= self.cap:       # Eq. (1)
            kind, body, b, r = "full", cur["doc"], 0, 0
        else:
            kind, body, b, r = "delta", delta, b + dsz, r + 1
        fp = fingerprint(cur["doc"])
        link = chain_link(fp, cur["head"])                          # Eq. (2)
        entry = {"rid": record_id, "v": cur["v"], "kind": kind, "body": body,
                 "fp": fp, "link": link}
        try:
            self.history.insert_one(dict(entry))
        except DuplicateKeyError:
            # Retry of an interrupted update: carry on only if the stored entry is identical.
            stored = self.history.find_one({"rid": record_id, "v": cur["v"]})
            stored.pop("_id", None)
            if stored != entry:
                raise TamperError(f"history entry {cur['v']} exists but differs")
        res = self.current.update_one(
            {"_id": record_id, "v": cur["v"]},                      # version guard
            {"$set": {"v": new_doc["version"], "doc": new_doc, "s": doc_bytes(new_doc),
                      "b": b, "r": r, "head": link}})
        if res.matched_count != 1:
            raise StaleUpdate(f"record {record_id} changed since version {cur['v']} was read")

    def delete_history(self, record_id):
        """History is insert-only: no role may delete it."""
        raise PermissionError("history is insert-only")

    # ------------------------------------------------------------------- reads
    def reconstruct(self, record_id, target_version, check: bool = True):
        """Algorithm 2 (ReadVersion). check=True verifies the digest of the result."""
        self._require("read")
        cur = self.current.find_one({"_id": record_id})
        if target_version > cur["v"] or target_version < 0:
            raise KeyError(f"version {target_version} of {record_id} not found")
        first = {}

        def entries():
            for i, e in enumerate(self.history.find(
                    {"rid": record_id, "v": {"$gte": target_version}}).sort("v", 1)):
                if i == 0:
                    first["e"] = e
                yield e

        doc, applied = rebuild(cur["doc"], cur["v"], entries(), target_version, strict=check)
        self.last_delta_bytes = applied
        if check and target_version < cur["v"]:
            e = first.get("e")
            if e is None or e["v"] != target_version:
                raise TamperError(f"history entry {target_version} is missing")
            if fingerprint(doc) != bytes(e["fp"]):
                raise TamperError(f"version {target_version} fails its digest")
        return doc

    def audit(self, record_id, external_head: bytes | None = None):
        """Algorithm 3 (Audit). Walks the chain without rebuilding anything.
        Returns a list of problems; an empty list means the chain is intact."""
        self._require("read")
        cur = self.current.find_one({"_id": record_id})
        entries = {e["v"]: e for e in self.history.find({"rid": record_id})}
        link, problems = GENESIS, []
        for v in range(cur["v"]):
            e = entries.get(v)
            if e is None:
                return [f"deleted entry {v}"]
            if chain_link(e["fp"], link) != bytes(e["link"]):
                problems.append(f"chain break at {v}")
            link = bytes(e["link"])
        if bytes(cur["head"]) != link:
            problems.append("head mismatch")
        if external_head is not None and link != bytes(external_head):
            problems.append("chain differs from outside copy")
        return problems

    def verify(self, record_id, external_head: bytes | None = None):
        """Full check used by the tamper experiment: chain audit plus a checked
        read of every stored version. Returns the list of problems found."""
        problems = self.audit(record_id, external_head)
        cur = self.current.find_one({"_id": record_id})
        for k in range(cur["v"]):
            try:
                self.reconstruct(record_id, k, check=True)
            except TamperError as exc:
                problems.append(str(exc))
        return problems

    def chain_head(self, record_id) -> bytes:
        """The value to keep outside the database (the 'outside copy')."""
        return bytes(self.current.find_one({"_id": record_id})["head"])

    def storage_bytes(self, record_id):
        docs = list(self.history.find({"rid": record_id}))
        docs += list(self.current.find({"_id": record_id}))
        return self._bson_bytes(docs)
