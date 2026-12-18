"""Explicit S1-only collection. Four workers share one start-rate limit and one workspace lock."""
import csv,json,time,os,shutil,threading,sys
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from urllib.request import build_opener
from urllib.error import HTTPError
from src.utils.core import ROOT,digest,require
from src.data import sec_transport as sec
from pathlib import Path
STORE=ROOT/'data/evidence_S1'
BASE=ROOT/'output/next'
FROZEN=ROOT/'study/freeze.json'
def plans():
    f=json.loads(FROZEN.read_text())
    index=BASE/'tables/batches.csv'
    require(digest(index)==f['batches'] and digest(BASE/'private/draw.csv')==f['frame'] and digest(ROOT/'phase_next/design.json')==f['design_sha256'],'Wrong plan')
    result=[]
    with index.open() as inp:
        for r in csv.DictReader(inp):
            a=sec.read_plan(BASE/'private/batches'/(r['batch']+'.csv'))
            require(len(a)==int(r['requests'])<=40 and sec.fingerprint(a)==r['sha256'],'batch drift')
            result.append((r['sha256'],a))
    targets=[t for h,b in result for t in b]
    require(len(set(targets))==len(targets)==845 and all(t.kind=='document' for t in targets),'scope')
    return result
def save_state(d):
    p=STORE/'progress.json'
    temp=p.with_suffix('.new')
    temp.write_text(json.dumps(d,indent=2))
    temp.replace(p)
def run():
    agent=os.getenv('NT10K_SEC_USER_AGENT','')
    require(sec.valid_agent(agent),'SEC contact required in process environment')
    plan=plans()
    STORE.mkdir(exist_ok=True,parents=True)
    mutex=threading.Lock();halt=threading.Event()
    ledger,issues,records=sec.catalog(STORE)
    quarantine={r["key"] for r in records if r["status"]=="failed" and r.get("sha256")}
    require(not [x for x in issues if x[0] in {'object','versions','selection','receipt'}],'Integrity exception')
    state=dict(run=uuid4().hex,attempts=0,saved=0,cached=len(ledger),quarantined=len(quarantine),failed=0,completed_batches=0,started=sec.utc())
    next_start=0.
    def fetch(args):
        nonlocal next_start
        h,t=args
        if t in ledger or t.key in quarantine or halt.is_set():return
        opener=build_opener(sec.NoRedirect())
        for attempt in [1,2,3]:
            with mutex:
                if halt.is_set():return
                if shutil.disk_usage(STORE).free<3*1024**3 or state['attempts']>=1050:
                    halt.set();return
                time.sleep(max(0,next_start-time.monotonic()))
                if halt.is_set():return
                next_start=time.monotonic()+.45
                state['attempts']+=1
            try:
                sec._acquire(STORE,t,opener=opener,agent=agent,plan_hash=h,attempt=attempt,batch_id=state['run'])
            except Exception as err:
                if isinstance(err,HTTPError) and (err.code in [401,403,429] or err.headers.get('Retry-After')):
                    halt.set()
                if not halt.is_set() and attempt<3 and sec.transient(err):
                    time.sleep(5*2**(attempt-1));continue
                with mutex:
                    state['failed']+=1
                    if state['failed']>=8 and state['saved']<2:halt.set()
                    save_state(state)
                return
            with mutex:
                state['saved']+=1
                if state['saved']%10==0:save_state(state)
            return
    lock=ROOT/'output/next/private/S1_transport.lock'
    with lock.open('x') as f:f.write(state['run'])
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            for h,b in plan:
                if halt.is_set():break
                sec.preserve(STORE/'plans'/(h+'.json'),sec.encoded([t.record() for t in b]))
                list(pool.map(fetch,[(h,t) for t in b]))
                if not halt.is_set():state['completed_batches']+=1
                save_state(state)
                print('batches',state['completed_batches'],'saved',state['saved'],'unresolved',state['failed'],flush=True)
    finally:
        state.update(stopped=sec.utc(),halted=halt.is_set());save_state(state)
        lock.unlink()
    if halt.is_set() or state['failed']:raise RuntimeError('Review S1 receipts before recovery')
if __name__=='__main__':
    require(sys.argv[1:]==['--execute-s1'],'Explicit execution required')
    run()
