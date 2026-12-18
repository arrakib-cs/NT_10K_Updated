"""Local coordinator only. No upgrade to verified evidence is possible in this module."""
from .core import *
from submission import review
from unittest.mock import patch
import argparse,shutil
def ingest(checked=False):
    p=V/'review/pilot';ret=p/'returns'
    frame=review.pilot_frame()
    require(set(read(p/'coordinator.csv').blind_id)==set(frame.blind_id),'wrong pilot')
    candidates={r:ret/(r+'.csv') for r in ['A','B','C','resolution'] if (ret/(r+'.csv')).exists()}
    if not candidates:
        print('No pilot ratings. No estimates produced.');return
    require(checked and all(k in candidates for k in 'ABC'),'coordinator approval and three independent sheets required')
    roles=[]
    for role,path in candidates.items():
        x=read(path);review.validate(x,frame)
        require(x.loc[x.rating=='1','note'].str.strip().ne('').all(),'positive checks require an explanation')
        if role!='resolution':roles.append(x.reader_code.iloc[0].casefold().strip())
    require(len(set(roles))==3,'distinct reader codes')
    # The original validated scorer writes to an isolated new directory only.
    target=p/'analysis'/sha(''.join(digest(k) for k in candidates.values()))
    target.mkdir(exist_ok=False,parents=True)
    (target/'returns').mkdir()
    for file in candidates.values():shutil.copyfile(file,target/'returns'/file.name)
    shutil.copyfile(PRIOR/'signals.csv',target/'signals.csv')
    def emit(x,k,private=False):save(x,k,target)
    with patch.object(review,'P',target),patch.object(review,'T',target),patch.object(review,'save',emit):
        review.run()
    print('Private exploratory review output',target.name)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--independence-checked',action='store_true',help='Coordinator has inspected signed declarations and verified independent work')
    ingest(ap.parse_args().independence_checked)
