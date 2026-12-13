"""O3 (detection): five attacks x five designs x TAMPER_TRIALS trials.

Only SafeHistory has an integrity check; for the four baselines `detected` is 0
by construction. To show that the attacks are real, `changed` counts the trials in
which a plain read afterwards returned data different from the true history (or
failed) - for the baselines this happens silently.

Extra SafeHistory rows:
  control                      no attack: false alarms must be 0
  chain_rewrite_no_outside     full chain rewrite checked WITHOUT the outside copy
"""
import csv, os, random
from experiments.common import DESIGNS, build_record
from experiments.attacks import ATTACKS, apply_attack
from designs.safe_history import SafeHistory
from config import TAMPER_TRIALS, TAMPER_VERSIONS


def plain_read_changed(d, rid, truth):
    """True if reading the stored versions now gives anything but the true history."""
    for k, expected in enumerate(truth[:-1]):
        try:
            got = d.reconstruct(rid, k, check=False) if isinstance(d, SafeHistory) else d.reconstruct(rid, k)
        except Exception:
            return True
        if got != expected:
            return True
    return False


def trial(design_cls, attack, rng):
    d = design_cls()
    rid, truth = build_record(d, TAMPER_VERSIONS, rng)
    outside = d.chain_head(rid) if isinstance(d, SafeHistory) else None
    try:
        if attack != "control":
            real = "chain_rewrite" if attack == "chain_rewrite_no_outside" else attack
            apply_attack(real, d, rid, rng, TAMPER_VERSIONS)
        changed = plain_read_changed(d, rid, truth)
        if isinstance(d, SafeHistory):
            ext = None if attack == "chain_rewrite_no_outside" else outside
            detected = bool(d.verify(rid, ext))
        else:
            detected = False
        return detected, changed
    finally:
        d.reset(rid)
        d.close()


def main():
    os.makedirs("results", exist_ok=True)
    rng = random.Random(99)
    rows = []
    plan = [(c, a) for c in DESIGNS for a in ATTACKS]
    plan += [(SafeHistory, "chain_rewrite_no_outside"), (SafeHistory, "control")]
    for design_cls, attack in plan:
        detected = changed = 0
        for _ in range(TAMPER_TRIALS):
            det, chg = trial(design_cls, attack, rng)
            detected += det
            changed += chg
        rows.append({"design": design_cls.name, "attack": attack, "trials": TAMPER_TRIALS,
                     "detected": detected, "rate_pct": round(100.0 * detected / TAMPER_TRIALS, 1),
                     "changed": changed})
        print(f"{design_cls.name:16s} {attack:26s} detected {detected}/{TAMPER_TRIALS}"
              f"  data changed in {changed}", flush=True)
    with open("results/tamper.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "attack", "trials", "detected", "rate_pct", "changed"])
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
