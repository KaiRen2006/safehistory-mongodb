"""JSON Merge Patch (RFC 7396) used for reverse deltas.

A reverse delta turns the NEWER version of a record back into the OLDER one.
Limits inherited from RFC 7396: arrays are replaced whole and null cannot be
stored as a value (null means "delete this key").
"""
import json


def make_patch(src: dict, dst: dict) -> dict:
    """Merge patch that turns `src` into `dst`."""
    patch = {}
    for k, v in dst.items():
        if k not in src:
            patch[k] = v
        elif isinstance(v, dict) and isinstance(src[k], dict):
            sub = make_patch(src[k], v)
            if sub:
                patch[k] = sub
        elif src[k] != v:
            patch[k] = v
    for k in src:
        if k not in dst:
            patch[k] = None          # RFC 7396: null removes the key
    return patch


def apply_patch(target, patch):
    """Apply an RFC 7396 merge patch (returns a new object)."""
    if not isinstance(patch, dict):
        return patch
    result = dict(target) if isinstance(target, dict) else {}
    for k, v in patch.items():
        if v is None:
            result.pop(k, None)
        else:
            result[k] = apply_patch(result.get(k), v)
    return result


def compute_reverse_delta(old: dict, new: dict) -> dict:
    """Patch that turns `new` back into `old`."""
    return make_patch(new, old)


def apply_reverse_delta(new: dict, delta: dict) -> dict:
    """Rebuild the older version from the newer one."""
    return apply_patch(new, delta)


def doc_bytes(doc) -> int:
    return len(json.dumps(doc, sort_keys=True, separators=(",", ":"), default=str).encode())


def delta_bytes(delta: dict) -> int:
    """Size of a delta as compact JSON (the unit used for rebuild work)."""
    return doc_bytes(delta)
