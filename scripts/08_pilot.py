"""Build two blinded offline calibration forms, then check any human deliveries."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.pilot import run

if __name__ == "__main__":
    run(ROOT)
