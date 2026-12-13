"""O2: bytes of deltas applied to rebuild an old version, size rule vs. update-count rule.

For every record and every old version k (0 .. n-2) the design rebuilds version k;
the bytes of reverse deltas it had to apply are counted inside the rebuild
(HistoryDesign.last_delta_bytes). Mean, 95th percentile and worst case are taken
over all (record, version) pairs. Full copies are not counted as delta bytes.
"""
import csv, os, random
import numpy as np
from experiments.common import build_record
from designs.aeon_style import AeonStyle
from designs.safe_history import SafeHistory
from config import ANCHOR_RECORDS, ANCHOR_VERSIONS


def measure(design_cls, num_versions, num_records=ANCHOR_RECORDS, seed=7, **kw):
    rng = random.Random(seed)
    d = design_cls(**kw)
    work, full_copies = [], []
    for _ in range(num_records):
        rid, _ = build_record(d, num_versions, rng)
        for k in range(num_versions - 1):
            d.reconstruct(rid, k)
            work.append(d.last_delta_bytes)
        coll = d.history
        key = "rid"
        full_copies.append(coll.count_documents({key: rid, "kind": "full"}))
        d.reset(rid)
    d.close()
    a = np.array(work)
    return {"mean": a.mean(), "p95": np.percentile(a, 95), "worst": a.max(),
            "full_copies": float(np.mean(full_copies))}


def main():
    os.makedirs("results", exist_ok=True)
    rows = []
    for design_cls in [AeonStyle, SafeHistory]:
        for v in ANCHOR_VERSIONS:
            r = measure(design_cls, v)
            rows.append({"design": design_cls.name, "versions": v,
                         "mean_bytes": round(r["mean"], 2), "p95_bytes": round(r["p95"], 2),
                         "worst_bytes": int(r["worst"]), "full_copies": round(r["full_copies"], 2)})
            print(f"{design_cls.name:12s} v={v:3d} mean={r['mean']:.1f} p95={r['p95']:.0f} "
                  f"worst={r['worst']:.0f} full copies/record={r['full_copies']:.2f}", flush=True)
    with open("results/anchor_comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "versions", "mean_bytes", "p95_bytes",
                                          "worst_bytes", "full_copies"])
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
