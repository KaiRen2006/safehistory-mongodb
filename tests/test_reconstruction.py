import pytest
from designs.copy_everything import CopyEverything
from designs.changes_only import ChangesOnly
from designs.inside_record import InsideRecord
from designs.aeon_style import AeonStyle
from designs.safe_history import SafeHistory
from tests.helpers import build

DESIGNS = [CopyEverything, ChangesOnly, InsideRecord, AeonStyle, SafeHistory]


@pytest.mark.parametrize("cls", DESIGNS)
@pytest.mark.parametrize("n", [2, 10, 45])      # 45 versions: several anchors and the run cap
def test_every_version_is_rebuilt_exactly(cls, n):
    d = cls()
    rid, versions = build(d, n, seed=n)
    try:
        for k, expected in enumerate(versions):
            assert d.reconstruct(rid, k) == expected, f"{d.name} wrong at version {k}"
    finally:
        d.reset(rid)
        d.close()


def test_unknown_version_raises():
    d = SafeHistory()
    rid, _ = build(d, 5)
    with pytest.raises(KeyError):
        d.reconstruct(rid, 99)
    d.reset(rid)
    d.close()
