# SafeHistory: Smaller and Safer Version History for MongoDB Document Databases

Code and experiments for the SEG2102 Database Management Systems final assessment (Group 7).

By Teh Kai Ren (25023144) Lim Tze Heng (24028847) Teo Jia Ming (25026295)

SafeHistory keeps the history of MongoDB documents as reverse JSON merge patches (RFC 7396),
writes a full copy (anchor) when the deltas since the last copy exceed a fraction α of the
record size (or a run of 32 deltas), gives every version a 128-bit truncated SHA-256
fingerprint, links the fingerprints in a hash chain, and makes interrupted updates safe to retry.

## The five designs compared

| Class (`designs/`) | Report name | What the history holds |
|---|---|---|
| `copy_everything.py` | Copy-everything [4]–[6] | whole old versions in a history collection |
| `changes_only.py` | Changes-only | reverse merge patches only |
| `inside_record.py` | Inside-record | reverse merge patches inside the current record |
| `aeon_style.py` | Anchor+delta (AeonG-style) [1] | patches + a full copy every 10 changes |
| `safe_history.py` | SafeHistory | patches + size-rule full copies + fingerprints + hash chain |

Parameters are in `config.py` (α = 1.0, cap = 32, 16-byte digests, AeonG interval 10, experiment sizes).

## Requirements

Python 3.10+, MongoDB 6.0+ on `localhost:27017` (`docker compose up -d` starts one), and
`pip install -r requirements.txt`. Set `MONGO_URI` / `SAFEHISTORY_DB` to use another server or database.
## Setup (once)

Open a terminal **inside the project folder** (the one that contains `main.py`).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (PowerShell)   |   source .venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```
![Project Screenshot](Install_requirements.png)
Check that MongoDB is reachable (it should print a version number):

```bash
python -c "import pymongo; print(pymongo.MongoClient(serverSelectionTimeoutMS=3000).server_info()['version'])"
```
![Project Screenshot](CheckMongo.png)
Each time you open a new terminal, activate the environment again before running anything.
## Run

```bash
python -m pytest tests -q                        # 39 unit tests (use the database safehistory_test)
```
![Project Screenshot](Run_unit_test.png)

```bash
python main.py                 # tests, all experiments, figures (takes several minutes)

Or Run one by one (Recommended)

python -m experiments.run_storage_experiment     # results/storage_versions.csv, storage_scaling.csv  (O1)
python -m experiments.run_anchor_experiment      # results/anchor_comparison.csv                      (O2)
python -m experiments.run_tradeoff_sweep         # results/tradeoff_sweep.csv                         (O2)
python -m experiments.run_tamper_experiment      # results/tamper.csv                                 (O3)
python -m experiments.run_latency_experiment     # results/latency.csv                                (O3)
python -m experiments.plot_results               # results/fig3 ... fig7 (from the CSV files)
```

Storage, rebuild work and tamper results are deterministic (fixed seeds). Latency depends on the
device hence re-run `run_latency_experiment` on your own computer might get different results .

## Report ↔ code map

| Report | Code / output |
|---|---|
| Eq. 1, Alg. 1 (SafeUpdate) | `designs/safe_history.py: update` |
| Alg. 2 (ReadVersion) | `designs/safe_history.py: reconstruct`, `utils/rebuild.py` |
| Alg. 3 (Audit) | `designs/safe_history.py: audit` (and `verify` = audit + checked read of every version) |
| Eq. 2, digests | `utils/hashing.py` |
| Reverse merge patches [20] | `utils/delta.py` |
| Threat model, five attacks | `experiments/attacks.py` |
| Roles | `ROLES` in `designs/safe_history.py`; server-side version in `scripts/mongo_roles.js` (not part of the measured runs) |
| Tables VIII, XII / Figs. 3, 7 | `storage_versions.csv`, `storage_scaling.csv` |
| Table X / Fig. 5 | `anchor_comparison.csv` (extra: `tradeoff_sweep.csv`) |
| Table XI / Fig. 6 | `tamper.csv` |
| Table IX / Fig. 4 | `latency.csv` |
## Execution evidence and verification screenshots
## Storage Version
![Project Screenshot](results/screenshot/01_storageversion.png)


## Storage Scaling
![Project Screenshot](results/screenshot/02_storagescaling.png)


## Anchor Experiment
![Project Screenshot](results/screenshot/03_anchorexperiment.png)

## Tradeoff Sweep
![Project Screenshot](results/screenshot/04_tradeoffsweep.png)

## Tamper Experiment
![Project Screenshot](results/screenshot/05_tamperexperiment.png)

## Latency and Plot Results
Hardware Disclaimer: Latency benchmarks reflect results from our specific test environment. Real-world results may differ based on system specifications (processor, RAM, storage), display refresh rate, and network stability.

![Project Screenshot](results/screenshot/06_latency_and_plot_result.png)


