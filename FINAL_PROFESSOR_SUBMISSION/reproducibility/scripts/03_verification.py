"""Run after 10_validate, 05_public_facts and 03_bridge. No network operations."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data.verification import run


if __name__ == "__main__":
    result = run()
    print({k: v for k, v in result.items() if not k.endswith("_sha256")})
