"""Offline issuer-accession panel using the selected stage snapshot."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.data.universe import run

if __name__=="__main__":
    print("Independent notice panel",run())
