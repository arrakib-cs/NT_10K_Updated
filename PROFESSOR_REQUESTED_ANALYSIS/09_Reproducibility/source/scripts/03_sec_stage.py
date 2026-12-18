"""Stage receipts offline. No network code is invoked in this pipeline step."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.data.sec_stage import stage
from src.data.bulk import supplement


if __name__ == "__main__":
    stage(ROOT/"data/external/sec",ROOT/"output/audit/sec")
    print("SEC offline staging",supplement(ROOT))
