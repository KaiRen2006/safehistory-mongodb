import random
from designs.copy_everything import CopyEverything
from designs.changes_only import ChangesOnly
from designs.inside_record import InsideRecord
from designs.aeon_style import AeonStyle
from designs.safe_history import SafeHistory
from utils.workload import make_record, make_uneven_change, new_record_id

DESIGNS = [CopyEverything, ChangesOnly, InsideRecord, AeonStyle, SafeHistory]


def build_record(d, n_versions, rng):
    """Insert one record and apply n_versions-1 updates. Returns (id, [doc per version])."""
    rid = new_record_id()
    rec = make_record(rid)
    d.reset(rid)
    d.insert(rec)
    versions = [{k: v for k, v in rec.items() if k != "_id"}]
    for _ in range(n_versions - 1):
        rec = make_uneven_change(rec, rng)
        d.update(rid, rec)
        versions.append({k: v for k, v in rec.items() if k != "_id"})
    return rid, versions
