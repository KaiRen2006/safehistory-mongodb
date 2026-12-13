"""O3 (cost): mean wall-clock time per update and per old-version read, including the
round trip to MongoDB.

Each round measures every design once, in turn (interleaved, so that drift in machine
load affects all designs alike): one new record receives LATENCY_UPDATES updates, then
LATENCY_READS random old versions are read. The mean of each round is computed, and the
CSV reports the mean and the standard deviation over LATENCY_ROUNDS rounds.
SafeHistory reads include the digest check (check=True)."""
import csv, os, random, statistics, time
from experiments.common import DESIGNS
from utils.workload import make_record, make_uneven_change, new_record_id
from config import LATENCY_UPDATES, LATENCY_READS, LATENCY_ROUNDS


def one_round(design_cls, seed, updates=LATENCY_UPDATES, reads=LATENCY_READS):
    rng = random.Random(seed)
    d = design_cls()
    rid = new_record_id()
    rec = make_record(rid)
    d.reset(rid)
    d.insert(rec)
    upd, rd = [], []
    for _ in range(updates):
        rec = make_uneven_change(rec, rng)
        t0 = time.perf_counter()
        d.update(rid, rec)
        upd.append((time.perf_counter() - t0) * 1e6)
    for _ in range(reads):
        k = rng.randint(0, updates - 1)
        t0 = time.perf_counter()
        d.reconstruct(rid, k)
        rd.append((time.perf_counter() - t0) * 1e6)
    d.reset(rid)
    d.close()
    return sum(upd) / len(upd), sum(rd) / len(rd)


def main():
    os.makedirs("results", exist_ok=True)
    per = {c.name: ([], []) for c in DESIGNS}
    for rnd in range(LATENCY_ROUNDS):
        for design_cls in DESIGNS:
            u, r = one_round(design_cls, seed=11 + rnd)
            per[design_cls.name][0].append(u)
            per[design_cls.name][1].append(r)
        print(f"round {rnd + 1}/{LATENCY_ROUNDS} done", flush=True)
    rows = []
    for design_cls in DESIGNS:
        us, rs = per[design_cls.name]
        rows.append({"design": design_cls.name,
                     "update_us_mean": round(statistics.mean(us), 2),
                     "update_us_sd": round(statistics.stdev(us), 2),
                     "read_us_mean": round(statistics.mean(rs), 2),
                     "read_us_sd": round(statistics.stdev(rs), 2)})
        r = rows[-1]
        print(f"{design_cls.name:16s} update={r['update_us_mean']:9.1f} (sd {r['update_us_sd']:.0f}) us"
              f"  read={r['read_us_mean']:9.1f} (sd {r['read_us_sd']:.0f}) us")
    with open("results/latency.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
