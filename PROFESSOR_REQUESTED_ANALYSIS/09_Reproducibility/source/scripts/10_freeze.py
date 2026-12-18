from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.core import (KEY, EVENTS, AUDIT, INTERIM, RAW, checked_join, digest, require, save, strings, verify_inputs)
from src.data.inventory import candidates


def run():
    verify_inputs()
    d = strings(INTERIM/'01_nt10k_inventory.csv')
    merge = []
    for file in ['06_timing.csv','07_narrative.csv']:
        extra = strings(INTERIM/file)
        d = checked_join(d, extra)
        merge.append(dict(file=file,sha256=digest(INTERIM/file), matched=len(d), cardinality='1:1'))
    require(d.event_id.is_unique and d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(), 'Population failure')
    save(d, EVENTS)
    ref = candidates(strings(RAW)).reset_index(drop=True)
    ref[KEY]=ref[KEY].astype(str)
    require(ref.equals(strings(EVENTS)[list(ref)]),'Original field drift at freeze')
    save(dict(sha256=digest(EVENTS),rows=len(d),fields=len(d.columns),joins=merge,
         verified_legal=int(d.regulatory_breach.ne('').sum()),validated_commitments=int(d.commitment_date.ne('').sum())),
         AUDIT/'10_freeze.json')
    print(f'Frozen {len(d)} candidates, {len(d.columns)} columns, all source fields intact')


if __name__ == '__main__':
    run()
