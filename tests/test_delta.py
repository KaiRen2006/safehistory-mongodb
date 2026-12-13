import random
from utils.delta import make_patch, apply_patch, compute_reverse_delta, apply_reverse_delta


def test_rfc7396_examples():
    assert apply_patch({"a": "b"}, {"a": "c"}) == {"a": "c"}
    assert apply_patch({"a": "b"}, {"b": "c"}) == {"a": "b", "b": "c"}
    assert apply_patch({"a": "b"}, {"a": None}) == {}
    assert apply_patch({"a": ["b"]}, {"a": "c"}) == {"a": "c"}
    assert apply_patch({"a": "c"}, {"a": ["b"]}) == {"a": ["b"]}
    assert apply_patch({"a": {"b": "c"}}, {"a": {"b": "d", "c": None}}) == {"a": {"b": "d"}}


def test_nested_patch_is_smaller_than_whole_subdocument():
    old = {"address": {"street": "1 Main", "city": "KL", "country": "MY"}}
    new = {"address": {"street": "2 Side", "city": "KL", "country": "MY"}}
    assert compute_reverse_delta(old, new) == {"address": {"street": "1 Main"}}


def test_round_trip_random_documents():
    rng = random.Random(0)

    def rand_doc(depth=0):
        d = {}
        for k in "abcde":
            if rng.random() < 0.6:
                d[k] = rand_doc(depth + 1) if depth < 2 and rng.random() < 0.3 else rng.choice(
                    [1, 2.5, "x", "y", [1, 2], [3]])
        return d

    for _ in range(500):
        old, new = rand_doc(), rand_doc()
        assert apply_reverse_delta(new, compute_reverse_delta(old, new)) == old
