"""Reproducible SEC continuation. Plan only, local approved transport handles requests."""
from pathlib import Path
import hashlib,sys
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.data.sec_transport import fingerprint, read_plan
def plan():
    d=pd.read_csv("output/audit/verification/sec_candidates.csv",dtype=str,keep_default_na=False)
    d=d[(d.form=='NT 10-K')&(d.original_count=='0')].copy()
    d['key']=d.cik+'/'+d.accession
    d['sort']=d.key.map(lambda s: hashlib.sha256(('104729/'+s).encode()).hexdigest())
    d=d.sort_values('sort')
    d['rank']=d.groupby('notice_year').cumcount()
    d=d.sort_values(['rank','notice_year']).head(392)
    base=Path('output/checkpoints/notice_followup')
    base.mkdir(parents=True,exist_ok=True)
    for i in range(4):
        p=base/f'plan{i}.csv'
        block=d.iloc[i*98:(i+1)*98]
        if len(block):
            block.assign(kind='document')[['kind','key']].to_csv(p,index=False)
            print(i,len(block),fingerprint(read_plan(p)))
if __name__=='__main__': plan()
