"""Check the verified follow-up gate before estimating resolution hazards."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.econometrics.survival import run

if __name__ == "__main__":
    run()
