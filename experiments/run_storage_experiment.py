"""O1: stored KB per record vs. number of versions and vs. number of records."""
import csv, os, random
from experiments.common import DESIGNS, build_record
from config import VERSION_COUNTS, RECORD_COUNTS, STORAGE_RECORDS


def run_one(design_cls, num_versions, num_records, seed=42):
    rng = random.Random(seed)
    d = design_cls()
    total = 0
    for _ in range(num_records):
        rid, _ = build_record(d, num_versions, rng)
        total += d.storage_bytes(rid)
        d.reset(rid)
    d.close()
    return total / num_records


def main():
    os.makedirs("results", exist_ok=True)
    rows = []
    for design_cls in DESIGNS:
        for v in VERSION_COUNTS:
            avg = run_one(design_cls, v, STORAGE_RECORDS)
            rows.append({"design": design_cls.name, "versions": v, "avg_kb": round(avg / 1024, 2)})
            print(f"{design_cls.name:16s} v={v:3d} -> {avg/1024:8.2f} KB/record", flush=True)
    with open("results/storage_versions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "versions", "avg_kb"])
        w.writeheader(); w.writerows(rows)

    rows2 = []
    for design_cls in DESIGNS:
        for n in RECORD_COUNTS:
            avg = run_one(design_cls, 20, n)
            rows2.append({"design": design_cls.name, "records": n, "avg_kb": round(avg / 1024, 2)})
            print(f"{design_cls.name:16s} n={n:5d} -> {avg/1024:8.2f} KB/record", flush=True)
    with open("results/storage_scaling.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["design", "records", "avg_kb"])
        w.writeheader(); w.writerows(rows2)


if __name__ == "__main__":
    main()
