"""Inspect local, checksum-matched SEC Companyfacts only."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.data.public_facts import run
from src.utils.core import ROOT, AUDIT, INTERIM, TABLES, save


if __name__=="__main__":
    folder=AUDIT/"public_facts"
    try:
        result=run(ROOT/"data/external/public/edgar",AUDIT/"sec",INTERIM/"05_public_facts.csv",
                   TABLES/"public_facts",folder)
    except Exception as exc:
        save(dict(status="FAILED",error=type(exc).__name__,strict_controls=[]),folder/"summary.json")
        raise
    print(result)