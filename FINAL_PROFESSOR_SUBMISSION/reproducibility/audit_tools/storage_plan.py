"""Count public data requirements without requests, sampling or identity assumptions."""
import sys, json, zipfile, csv
from collections import defaultdict, Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.utils.core import digest, require, save
from src.data.sec_transport import read_plan,fingerprint

def estimate():
    sec=ROOT/'output/audit/sec'
    meta=json.loads((sec/'summary.json').read_text())
    bulk=ROOT/'data/external/public/edgar/submissions.zip'
    require(digest(bulk)==meta['bulk']['source'],'Unverified bulk source')
    plan=read_plan(sec/'document_requests.csv')
    require(fingerprint(plan)==meta['requests']['document']['sha256'],'Inconsistent queue')
    by_issuer=defaultdict(set)
    for t in plan:
        i,a=t.key.split('/')
        by_issuer[i].add(a)
    status=Counter()
    with zipfile.ZipFile(bulk) as z:
        for issuer,targets in by_issuer.items():
            try:
                f=json.loads(z.read('CIK'+issuer+'.json'))
                require(str(int(f['cik'])).zfill(10)==issuer,'Issuer conflict')
                filings=f['filings']
            except (ValueError, KeyError):
                status['issuer_unreadable']+=len(targets)
                continue
            values=defaultdict(list)
            def read(block):
                if len(block.get('size',[]))!=len(block.get('accessionNumber',[])):return
                for acc,n in zip(block.get('accessionNumber',[]),block.get('size',[])):
                    if acc in targets and type(n)==int and n>0:values[acc].append(n)
            read(filings['recent'])
            for old in filings.get('files',[]):
                try:read(json.loads(z.read(old['name'])))
                except (ValueError,KeyError):continue
            for a in targets:
                if len(values[a])!=1:status['size_unresolved']+=1
                else:
                    status['sized']+=1
                    status['listed_bytes']+=values[a][0]
                    status['above_regular_limit']+=int(values[a][0]>128*1024**2)
    require(status['sized']+status['issuer_unreadable']+status['size_unresolved']==len(plan),'Count disagreement')
    result=dict(requests=len(plan),min_wait_hours=len(plan)*1.1/3600,sha256=meta['requests']['document']['sha256'],
        bulk_sha256=meta['bulk']['source'],listed_GiB=status['listed_bytes']/1024**3,**status)
    return result

if __name__=='__main__':
    result=estimate()
    save(result,ROOT/'output/final/storage_plan.json')
    print(result)

