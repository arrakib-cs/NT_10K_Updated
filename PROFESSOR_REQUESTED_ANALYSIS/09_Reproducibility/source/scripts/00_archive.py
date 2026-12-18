"""Reconstruct the historical pipeline in a quarantined directory."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.archive import run

if __name__ == "__main__":
    run(ROOT)
