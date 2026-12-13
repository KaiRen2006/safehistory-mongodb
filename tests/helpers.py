import random
from utils.workload import make_record, make_uneven_change, new_record_id


def build(design, n_versions, seed=1):
    """Insert a record and apply n_versions-1 updates. Returns (rid, [doc of each version])."""
    rng = random.Random(seed)
    rid = new_record_id()
    rec = make_record(rid)
    design.reset(rid)
    design.insert(rec)
    versions = [{k: v for k, v in rec.items() if k != "_id"}]
    for _ in range(n_versions - 1):
        rec = make_uneven_change(rec, rng)
        design.update(rid, rec)
        versions.append({k: v for k, v in rec.items() if k != "_id"})
    return rid, versions
