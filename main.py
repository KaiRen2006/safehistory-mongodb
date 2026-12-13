"""One-command runner: experiments -> tests -> figures. Needs MongoDB running locally."""
import subprocess, sys

STEPS = [
    ("Unit tests", ["-m", "pytest", "tests/", "-q"]),
    ("Storage (O1)", ["-m", "experiments.run_storage_experiment"]),
    ("Rebuild work, size rule vs update-count rule (O2)", ["-m", "experiments.run_anchor_experiment"]),
    ("Trade-off sweep (O2, extra)", ["-m", "experiments.run_tradeoff_sweep"]),
    ("Tampering (O3)", ["-m", "experiments.run_tamper_experiment"]),
    ("Latency (O3)", ["-m", "experiments.run_latency_experiment"]),
    ("Figures", ["-m", "experiments.plot_results"]),
]

if __name__ == "__main__":
    for label, args in STEPS:
        print(f"\n=== {label} ===", flush=True)
        if subprocess.run([sys.executable] + args).returncode != 0:
            sys.exit(f"step failed: {label}")
    print("\nAll steps finished. See the results/ folder.")
