import random
import pytest
from designs.safe_history import SafeHistory
from tests.helpers import build
from utils.workload import make_uneven_change


def test_reader_and_auditor_cannot_write():
    w = SafeHistory(role="writer")
    rid, versions = build(w, 3)
    rec = dict(versions[-1], _id=rid)
    new = make_uneven_change(rec, random.Random(2))
    for role in ("reader", "auditor"):
        r = SafeHistory(role=role)
        with pytest.raises(PermissionError):
            r.update(rid, new)
        assert r.reconstruct(rid, 0) == versions[0]      # reading is allowed
        r.close()
    w.reset(rid); w.close()


def test_nobody_may_delete_history():
    for role in ("writer", "reader", "auditor"):
        d = SafeHistory(role=role)
        with pytest.raises(PermissionError):
            d.delete_history("any")
        d.close()


def test_auditor_can_audit():
    w = SafeHistory(role="writer")
    rid, _ = build(w, 3)
    a = SafeHistory(role="auditor")
    assert a.audit(rid) == []
    a.close()
    w.reset(rid); w.close()
