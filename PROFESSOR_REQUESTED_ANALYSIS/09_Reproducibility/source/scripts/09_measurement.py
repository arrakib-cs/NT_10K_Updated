"""Audit candidate measures and validation coverage after reviewed panel construction."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.features.measurement import run

if __name__ == "__main__":
    run()
