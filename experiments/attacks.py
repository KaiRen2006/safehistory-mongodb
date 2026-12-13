"""The five tampering attacks of the threat model (report, Section III-D).

The attacker can edit both collections, as a database administrator can, but
cannot change the outside copy of the chain head.
"""
from utils.hashing import GENESIS, fingerprint, chain_link

ATTACKS = ["corrupt", "delete", "swap", "refingerprint", "chain_rewrite"]

# design name -> (id field, version field, payload field holding the stored change/copy)
_LAYOUT = {
    "copy_everything": ("record_id", "version", None),
    "changes_only": ("record_id", "version", "delta"),
    "aeon_style": ("rid", "v", "body"),
    "safe_history": ("rid", "v", "body"),
}


def _inside_index(d, rid, version):
    hist = d.current.find_one({"_id": rid})["_history"]
    return next(i for i, h in enumerate(hist) if h["version"] == version)


def forge(d, rid, t):
    """Change the stored content of history entry t (a forged value in the notes field)."""
    if d.name == "inside_record":
        i = _inside_index(d, rid, t)
        d.current.update_one({"_id": rid}, {"$set": {f"_history.{i}.delta.notes": "tampered"}})
        return
    idf, vf, payload = _LAYOUT[d.name]
    path = f"{payload}.notes" if payload else "notes"
    d.history.update_one({idf: rid, vf: t}, {"$set": {path: "tampered"}})


def delete(d, rid, t):
    if d.name == "inside_record":
        d.current.update_one({"_id": rid}, {"$pull": {"_history": {"version": t}}})
        return
    idf, vf, _ = _LAYOUT[d.name]
    d.history.delete_one({idf: rid, vf: t})


def swap(d, rid, a, b):
    """Exchange the version numbers of entries a and b (through a temporary value,
    because the unique index forbids two entries with the same version)."""
    if d.name == "inside_record":
        ia, ib = _inside_index(d, rid, a), _inside_index(d, rid, b)
        d.current.update_one({"_id": rid}, {"$set": {
            f"_history.{ia}.version": b, f"_history.{ib}.version": a}})
        return
    idf, vf, _ = _LAYOUT[d.name]
    d.history.update_one({idf: rid, vf: a}, {"$set": {vf: -1}})
    d.history.update_one({idf: rid, vf: b}, {"$set": {vf: a}})
    d.history.update_one({idf: rid, vf: -1}, {"$set": {vf: b}})


def fix_fingerprint(d, rid, t):
    """SafeHistory only: make entry t's fingerprint match its forged content."""
    doc_t = d.reconstruct(rid, t, check=False)
    d.history.update_one({"rid": rid, "v": t}, {"$set": {"fp": fingerprint(doc_t)}})


def rewrite_chain(d, rid):
    """SafeHistory only: recompute every fingerprint and link of the record and the head."""
    n = d.current.find_one({"_id": rid})["v"]
    docs = [d.reconstruct(rid, k, check=False) for k in range(n)]
    link = GENESIS
    for k in range(n):
        fp = fingerprint(docs[k])
        link = chain_link(fp, link)
        d.history.update_one({"rid": rid, "v": k}, {"$set": {"fp": fp, "link": link}})
    d.current.update_one({"_id": rid}, {"$set": {"head": link}})


def apply_attack(attack, d, rid, rng, num_versions):
    """Apply one attack to a record with `num_versions` versions (entries 0..n-2)."""
    last_entry = num_versions - 2
    if attack == "swap":
        t = rng.randint(0, last_entry - 1)
        swap(d, rid, t, t + 1)
        return
    t = rng.randint(0, last_entry)
    if attack == "corrupt":
        forge(d, rid, t)
    elif attack == "delete":
        delete(d, rid, t)
    elif attack == "refingerprint":
        forge(d, rid, t)
        if d.name == "safe_history":
            fix_fingerprint(d, rid, t)
    elif attack == "chain_rewrite":
        forge(d, rid, t)
        if d.name == "safe_history":
            rewrite_chain(d, rid)
    else:
        raise ValueError(attack)
