"""Only run after independent annotations and adjudication are locked."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.annotations import score_annotations


if __name__ == "__main__":
    scores = score_annotations(ROOT)
    for name in ["coder_a", "coder_b", "adjudicated"]:
        path = ROOT / "data/external/annotations" / f"{name}.csv"
        scores[f"{name}_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    path = ROOT / "data/interim/07_narrative.csv"
    scores["features_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    scores.to_csv(ROOT / "output/audit/nlp_annotation_scores.csv", index=False)
    print("Independent coding comparison only. Research eligibility remains subject to review.")
