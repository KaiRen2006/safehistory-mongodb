import pytest
from unittest import mock
from designs.safe_history import SafeHistory, StaleUpdate
from utils.rebuild import TamperError
from utils.workload import make_record, make_uneven_change, new_record_id
import random


def _setup():
    d = SafeHistory()
    rid = new_record_id()
    rec = make_record(rid)
    d.reset(rid); d.insert(rec)
    return d, rid, rec


def test_crash_between_the_two_writes_is_repaired_by_a_retry():
    d, rid, rec = _setup()
    new = make_uneven_change(rec, random.Random(1))
    with mock.patch.object(d.current, "update_one", side_effect=RuntimeError("crash")):
        with pytest.raises(RuntimeError):
            d.update(rid, new)
    assert d.history.count_documents({"rid": rid}) == 1       
    d.update(rid, new)                                         
    assert d.history.count_documents({"rid": rid}) == 1       
    assert d.current.find_one({"_id": rid})["v"] == 1
    assert d.verify(rid, d.chain_head(rid)) == []
    d.reset(rid); d.close()


def test_retry_with_a_different_existing_entry_is_refused():
    d, rid, rec = _setup()
    new = make_uneven_change(rec, random.Random(1))
    with mock.patch.object(d.current, "update_one", side_effect=RuntimeError("crash")):
        with pytest.raises(RuntimeError):
            d.update(rid, new)
    d.history.update_one({"rid": rid, "v": 0}, {"$set": {"body.notes": "tampered"}})
    with pytest.raises(TamperError):
        d.update(rid, new)
    d.reset(rid); d.close()


def test_stale_writer_cannot_create_a_second_version():
    d, rid, rec = _setup()
    new = make_uneven_change(rec, random.Random(1))
    real = d.current.update_one
    def racing(flt, upd, *a, **k):
        d.current.update_one = real                
        d.current.update_one({"_id": rid}, {"$set": {"v": 7}})
        return real(flt, upd, *a, **k)
    with mock.patch.object(d.current, "update_one", side_effect=racing):
        with pytest.raises(StaleUpdate):
            d.update(rid, new)
    d.reset(rid); d.close()
