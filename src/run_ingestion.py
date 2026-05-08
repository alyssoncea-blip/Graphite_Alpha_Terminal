"""
run_ingestion.py
Orchestrates bronze-layer data procurement from all sources.
Usage: python src/run_ingestion.py
"""
import subprocess
import sys
from pathlib import Path

SCRIPTS = [
    "src/ingest_yahoo.py",
    "src/ingest_fred.py",
    "src/ingest_crypto.py",
]

if __name__ == "__main__":
    print("=" * 70)
    print("GRAPHITE ALPHA TERMINAL — BRONZE LAYER INGESTION PIPELINE")
    print("=" * 70)

    for script in SCRIPTS:
        print(f"\n>>> Running {script}")
        result = subprocess.run([sys.executable, script], cwd=Path.cwd())
        if result.returncode != 0:
            print(f"[FAIL] {script} exited with code {result.returncode}")
            # Continue with next source rather than aborting entirely
        else:
            print(f"[DONE] {script}")

    print("\n" + "=" * 70)
    print("INGESTION PIPELINE COMPLETE")
    print("=" * 70)
