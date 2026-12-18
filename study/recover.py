"""One alternate EDGAR archive location for the same S1 submission after documented gateway failure."""
import os,json
from urllib.request import build_opener
from study.collect import plans,STORE,sec,require
class Archive(sec.Target):
    @property
    def url(self):
        base,file=super().url.rsplit('/',1)
        return base+'/'+file[:-4].replace('-','')+'/'+file
def run():
    cache=STORE/'recovery'
    already,issues,records=sec.catalog(STORE)
    require(all(x[0]=='retrieval' for x in issues),'review catalog')
    missing=[(h,t) for h,b in plans() for t in b if t not in already and not any(
        r['key']==t.key and r.get('sha256') for r in records)]
    if not missing:return
    require(len(missing)==1 and not (STORE.parents[1]/'output/next/private/S1_transport.lock').exists(),'scope')
    h,t=missing[0]
    failures=[r for r in records if r['key']==t.key]
    require(len(failures)>=3 and all(r['http_status']==504 and not r.get('retry_after') for r in failures),'gateway failures required')
    agent=os.environ['NT10K_SEC_USER_AGENT']
    alt=Archive(t.kind,t.key)
    sha=sec._acquire(cache,alt,opener=build_opener(sec.NoRedirect()),agent=agent,plan_hash=h,batch_id='alternate_location')
    sec._acquire(STORE,t,local=cache/'objects'/sha,plan_hash=h,batch_id='alternate_location')
if __name__=='__main__':run()
