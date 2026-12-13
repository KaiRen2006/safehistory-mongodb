"""RQ2 follow-up: storage vs. rebuild work over several settings of each anchor rule.

AeonG-style: full copy every `interval` changes.   SafeHistory: size fraction alpha.
Same 100 records and seed for every setting, so rows are directly comparable.
"""
import csv, os, random
import numpy as np
from experiments.common import build_record
from designs.aeon_style import AeonStyle
from designs.safe_history import SafeHistory
from config import ANCHOR_RECORDS

VERSIONS = 40
SETTINGS = [("aeon_style", {"interval": i}, f"every {i}") for i in (5, 7, 10, 15, 20)] + \
           [("safe_history", {"alpha": a}, f"alpha={a}") for a in (0.25, 0.5, 1.0, 2.0, 4.0)]


def run(design_cls, kw, seed=7):
    rng = random.Random(seed)
    d = design_cls(**kw)
    work, kb, full = [], [], []
    for _ in range(ANCHOR_RECORDS):
        rid, _ = build_record(d, VERSIONS, rng)
        for k in range(VERSIONS - 1):
            d.reconstruct(rid, k)
            work.append(d.last_delta_bytes)
        kb.append(d.storage_bytes(rid) / 1024)
        full.append(d.history.count_documents({"rid": rid, "kind": "full"}))
        d.reset(rid)
    d.close()
    a = np.array(work)
    return float(np.mean(kb)), float(a.mean()), float(np.percentile(a, 95)), int(a.max()), float(np.mean(full))


def main():
    os.makedirs("results", exist_ok=True)
    rows = []
    for name, kw, label in SETTINGS:
        cls = AeonStyle if name == "aeon_style" else SafeHistory
        kb, mean, p95, worst, full = run(cls, kw)
        rows.append({"design": name, "setting": label, "versions": VERSIONS, "avg_kb": round(kb, 2),
                     "mean_bytes": round(mean, 1), "p95_bytes": round(p95, 1),
                     "worst_bytes": worst, "full_copies": round(full, 2)})
        print(f"{name:13s} {label:10s} {kb:6.2f} KB  mean={mean:7.1f}  p95={p95:7.1f}  worst={worst:5d}  full={full:.2f}", flush=True)
    with open("results/tradeoff_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
