"""Retain all original strings and assign source-relative record numbers."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.inventory import run

if __name__ == '__main__':
    run()
