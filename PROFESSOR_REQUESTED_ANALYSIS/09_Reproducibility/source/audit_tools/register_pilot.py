"""Reconcile the separately staged pilot without issuing requests or altering originals."""
import sys,json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.data.sec_transport import Target, acquire, catalog, read_plan, fingerprint, preserve, digest
from src.utils.core import require
from src.data.sec_stage import parse_document

def main():
    folder=ROOT/'data/external/pilot_pending'
    dest=ROOT/'data/external/sec'
    require(not any((x/'transport.lock').exists() for x in (dest,folder)),'Active transport')
    plan=read_plan(ROOT/'output/audit/bridge/document_sample.csv')
    reviewed=set(plan)
    selected,issues,audit=catalog(folder)
    require(all(i[0]=='retrieval' for i in issues),'Check receipt integrity')
    for row in audit:
        item=Target(row['kind'],row['key'])
        require(item in reviewed and item.kind=='document','Unplanned filing')
        if row['status']=='failed' and row.get('sha256') and item not in selected:
            path=folder/'objects'/row['sha256']
            body=path.read_bytes()
            require(digest(body)==row['sha256'] and len(body)==row['bytes'],'Bad saved payload')
            parsed=parse_document(item,body)
            require(not parsed['primary_document'] and parsed['filed']<'2001-01-01','Unexpected rejection')
            acquire(folder,item,local=path)
    selected,issues,audit=catalog(folder)
    require(all(i[0]=='retrieval' for i in issues),'Check source integrity')
    for sub in ('objects','plans','receipts'):
        for src in sorted((folder/sub).iterdir()):
            data=src.read_bytes()
            require(not src.is_symlink() and digest(data)==src.stem,'Bad source')
            preserve(dest/sub/src.name,data)
    combined,problems,all_rows=catalog(dest)
    require(all(i[0]=='retrieval' for i in problems),'Selection or receipt failure')
    print('Selected pilot',len(set(combined)&reviewed),'of',len(plan))
    print('Original outcomes',Counter((x['method'],x['status']) for x in all_rows if x['kind']=='document'))
    print('Current digest',fingerprint(plan))

if __name__=='__main__': main()

