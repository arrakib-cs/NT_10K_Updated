"""Cache only deterministic offline SEC parsing. Every byte must still match."""
import hashlib
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CACHE = ROOT / 'output/checkpoints/evidence'
DEPENDENCIES = {
    '03_sec_stage': ('sec_stage', 'sec_transport', 'bulk', 'evidence'),
    '03_universe': ('universe', 'sec_stage', 'sec_transport', 'bulk', 'evidence'),
    '05_public_facts': ('public_facts', 'sec_stage', 'sec_transport', 'bulk', 'evidence'),
}

def fingerprint(name: str, state: dict) -> str:
    paths = ['src/data/'+x+'.py' for x in DEPENDENCIES[name]]
    paths += ['scripts/'+name+'.py','scripts/sec_bulk.py','scripts/evidence_checkpoint.py',
              'src/utils/core.py','config/settings.json','requirements.txt']
    parent = {} if name == '03_sec_stage' else {
        k:v for k,v in state['outputs'].items() if k.startswith('output/audit/sec/')}
    if name != '03_sec_stage' and not parent:
        raise ValueError('Missing current upstream stage')
    key = [platform.python_version(),{p:state['code'][p] for p in paths},
           state['inputs'],state['supporting_inputs'],parent]
    return hashlib.sha256(json.dumps(key,sort_keys=True).encode()).hexdigest()

def verified(root: Path, item: dict, primary: str, key: str, sha) -> bool:
    files = item.get('files',{})
    return (item.get('key') == key and primary in files and
        all((root/p).resolve().is_relative_to(root.resolve()) and (root/p).is_file()
            and sha(root/p)==h for p,h in files.items()))

def lookup(name, state, primary, sha):
    if name not in DEPENDENCIES:
        return None
    path = CACHE / (name+'.json')
    if not path.exists():
        return None
    try:
        item = json.loads(path.read_text())
        if verified(ROOT,item,primary,fingerprint(name,state),sha):
            return item
    except (OSError,ValueError,KeyError,TypeError):
        return None

def commit(name, state, files):
    if name in DEPENDENCIES:
        CACHE.mkdir(parents=True,exist_ok=True)
        path = CACHE / (name+'.json')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(key=fingerprint(name,state),files=files,run=state['run_id']),indent=2))
        tmp.replace(path)

