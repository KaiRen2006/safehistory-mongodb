"""Central settings. Every number quoted in the report comes from here."""
import os

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("SAFEHISTORY_DB", "safehistory_db")

# --- SafeHistory (report, Section III-C) ---------------------------------
ANCHOR_ALPHA = 1.0     # alpha: full copy when delta bytes in a run exceed alpha * record size
ANCHOR_CAP = 32        # ... or when the run of deltas reaches this many notes
DIGEST_BYTES = 16      # 128-bit truncated SHA-256 (NIST SP 800-107)

# --- AeonG-style anchoring (report, Section III-A) -----------------------
AEON_INTERVAL = 10     # full copy every 10 changes (AeonG default tier, tau1 = 1,000)

# --- Experiment sizes (report, Section III-D) ----------------------------
VERSION_COUNTS = [5, 10, 20, 40]
RECORD_COUNTS = [100, 200, 500, 1000]
STORAGE_RECORDS = 100          # records per design in the versions experiment
ANCHOR_RECORDS = 100           # records per design in the rebuild-work experiment
ANCHOR_VERSIONS = [20, 40]
TAMPER_TRIALS = 50             # per attack and design
TAMPER_VERSIONS = 10           # versions per record in a tamper trial
LATENCY_UPDATES = 500          # updates applied to one record per repeat
LATENCY_READS = 250            # random old-version reads per repeat
LATENCY_ROUNDS = 5             # rounds; each round measures every design once, in turn
