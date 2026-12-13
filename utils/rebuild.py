"""Version reconstruction shared by the anchor+delta designs (report Alg. 2).

Entry v of the history holds version v of the record:
  kind == "full"  -> body is the whole document of version v (an anchor)
  kind == "delta" -> body is the reverse merge patch that turns version v+1
                     into version v.
To rebuild version k we start at the nearest full copy at or above k (or at the
current document if there is none) and apply the deltas below it, newest first.
"""
from utils.delta import apply_patch, delta_bytes


class TamperError(Exception):
    """Raised when stored history fails an integrity check."""


def rebuild(cur_doc: dict, cur_v: int, entries, k: int, strict: bool = False):
    """entries: iterable of history entries with v >= k, ascending by v.

    Returns (document, bytes_of_deltas_applied).
    strict=True raises TamperError if an entry is missing; strict=False (the
    unchecked baselines) silently skips what is missing.
    """
    if k == cur_v:
        return dict(cur_doc), 0
    chain = []
    base, expect = None, k
    for e in entries:
        if e["v"] >= cur_v:
            break
        if strict and e["v"] != expect:
            raise TamperError(f"history entry {expect} is missing")
        if e["kind"] == "full":
            base = e["body"]
            break
        chain.append(e)
        expect = e["v"] + 1
    if base is None:
        if strict and expect != cur_v:
            raise TamperError(f"history entry {expect} is missing")
        base = cur_doc
    doc, applied = base, 0
    for e in reversed(chain):
        doc = apply_patch(doc, e["body"])
        applied += delta_bytes(e["body"])
    return doc, applied
