import random
import pytest
from designs.safe_history import SafeHistory
from experiments.attacks import ATTACKS, apply_attack
from tests.helpers import build


def test_honest_history_passes_every_check():
    d = SafeHistory()
    rid, _ = build(d, 30)
    assert d.audit(rid, d.chain_head(rid)) == []
    assert d.verify(rid, d.chain_head(rid)) == []
    d.reset(rid); d.close()


@pytest.mark.parametrize("attack", ATTACKS)
def test_every_attack_is_detected_with_the_outside_copy(attack):
    rng = random.Random(4)
    for _ in range(10):
        d = SafeHistory()
        rid, _ = build(d, 10, seed=rng.randint(0, 10**6))
        outside = d.chain_head(rid)
        apply_attack(attack, d, rid, rng, 10)
        assert d.verify(rid, outside), f"{attack} not detected"
        d.reset(rid); d.close()


@pytest.mark.parametrize("attack", ["corrupt", "delete", "swap", "refingerprint"])
def test_first_four_attacks_are_caught_without_the_outside_copy(attack):
    rng = random.Random(8)
    for _ in range(10):
        d = SafeHistory()
        rid, _ = build(d, 10, seed=rng.randint(0, 10**6))
        apply_attack(attack, d, rid, rng, 10)
        assert d.verify(rid), f"{attack} not detected"
        d.reset(rid); d.close()


def test_full_chain_rewrite_needs_the_outside_copy():
    rng = random.Random(9)
    d = SafeHistory()
    rid, _ = build(d, 10)
    outside = d.chain_head(rid)
    apply_attack("chain_rewrite", d, rid, rng, 10)
    assert d.verify(rid) == []                 # internally consistent: unkeyed digests can be recomputed
    assert d.verify(rid, outside) != []        # the outside copy exposes it
    d.reset(rid); d.close()
