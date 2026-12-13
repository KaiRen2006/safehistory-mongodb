from designs.aeon_style import AeonStyle
from designs.safe_history import SafeHistory
from utils.delta import doc_bytes
from tests.helpers import build


def test_aeon_style_places_a_full_copy_every_10_changes():
    d = AeonStyle()
    rid, _ = build(d, 36)
    full = [e["v"] for e in d.history.find({"rid": rid, "kind": "full"}).sort("v", 1)]
    assert full == [0, 10, 20, 30]
    d.reset(rid); d.close()


def test_size_rule_bounds_rebuild_work_by_alpha_times_record_size():
    """Report claim: reconstructing any version applies at most alpha*s bytes of deltas."""
    for alpha in (0.25, 1.0):
        d = SafeHistory(alpha=alpha)
        rid, versions = build(d, 60, seed=11)
        s_max = max(doc_bytes(v) for v in versions)
        worst = 0
        for k in range(len(versions)):
            d.reconstruct(rid, k)
            worst = max(worst, d.last_delta_bytes)
        assert worst <= alpha * s_max, (alpha, worst, s_max)
        d.reset(rid); d.close()


def test_run_cap_forces_a_full_copy():
    d = SafeHistory(alpha=1e9, cap=5)        # size rule never fires, only the cap
    rid, _ = build(d, 20)
    full = [e["v"] for e in d.history.find({"rid": rid, "kind": "full"}).sort("v", 1)]
    assert full == [5, 11, 17]               # every 6th entry: 5 deltas, then a copy
    d.reset(rid); d.close()
