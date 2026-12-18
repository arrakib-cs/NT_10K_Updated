from pathlib import Path
import json
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / 'config/settings.json').read_text())
AUDIT = ROOT / 'output/audit'
INTERIM = ROOT / 'data/interim'
EVENTS = ROOT / 'data/processed/10_events.csv'
TABLES = ROOT / 'output/tables'
FIGURES = ROOT / 'output/figures'
DOCS = ROOT / 'docs'
REPORTS = ROOT / 'output/reports'
RAW = ROOT / CONFIG['raw']
KEY = 'source_record_id'


def digest(path):
    with open(path, 'rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def strings(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding='utf-8-sig', skip_blank_lines=False)


def save(obj, path):
    path.parent.mkdir(exist_ok=True, parents=True)
    if isinstance(obj, pd.DataFrame):
        obj.to_csv(path, index=False, lineterminator='\n')
    else:
        path.write_text(json.dumps(obj, indent=2, default=str, allow_nan=False)+'\n', encoding='utf-8')


def checked_join(left, right, key=KEY):
    if set(left[key]) != set(right[key]) or left[key].isna().any() or left[key].eq('').any():
        raise ValueError('Missing or unmatched join key')
    if set(left) & set(right) != {key}:
        raise ValueError('Ambiguous field ownership')
    return left.merge(right, on=key, validate='one_to_one', how='left', sort=False)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_inputs():
    hashes = {k: digest(ROOT/k) for k in CONFIG['inputs']}
    require(hashes == CONFIG['inputs'], 'Source mismatch. Review source versions before updating settings.')
    return hashes
