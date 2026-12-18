"""Incremental stage on the byte-locked master. Keep the earlier release intact."""
from pathlib import Path
import sys,datetime,json,subprocess,hashlib,struct
import xml.etree.ElementTree as ET
import pandas as pd
from threadpoolctl import threadpool_limits
from src.utils.core import ROOT,KEY,AUDIT,save,require,digest
from src.features.primary import build_panel
from audit_tools.release import inputs
from phase_next import history,measurement,reversal,forecast,evidence

BASE=ROOT/'output/next'
OUT=BASE/'tables'
PRIVATE=BASE/'private'
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def code():
    files=['history.py','measurement.py','reversal.py','forecast.py','evidence.py','design.json','test_focus.py','run.py']
    return {k:digest(ROOT/k) for k in ['run_focus.ps1']+['phase_next/'+f for f in files]}

def tests():
    p=PRIVATE/'tests.xml'
    proc=subprocess.run([sys.executable,'-B','-m','pytest','-q','phase_next/test_focus.py','tests/test_primary.py','tests/test_primary_econ.py',
              '--junitxml',str(p)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (PRIVATE/'tests.log').write_bytes(proc.stdout)
    require(proc.returncode==0,'See output/next/private/tests.log')
    cases=ET.parse(p).findall('.//testcase')
    require(len(cases)==22 and all(not list(c) for c in cases),'test result')
    save(pd.DataFrame([dict(module=c.get('classname'),name=c.get('name'),status='passed') for c in cases]),OUT/'tests.csv')

def calculate():
    OUT.mkdir(exist_ok=True,parents=True);PRIVATE.mkdir(exist_ok=True,parents=True)
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.executable).resolve()==(ROOT/'.venv_nt10k/Scripts/python.exe').resolve(),'environment')
    m=inputs()
    key=digest(ROOT/'output/manifest.json')
    sources=code()
    prior=BASE/'analysis.json'
    if prior.exists() and '--recompute' not in sys.argv:
        state=evidence.json.loads(prior.read_text())
        if state['master']==key and state['code']==sources:
            require(all(digest(ROOT/k)==h for k,h in state['files'].items()),'Changed analysis file. Rebuild the affected stage.')
            print('Revalidated existing focused stage');return
    run=stamp()
    events=[]
    def log(note):
        events.append([stamp(),note]);save(events,BASE/'progress.json');print(note,flush=True)
    log('Synthetic tests')
    tests()
    panel=build_panel()
    log('Independent reader kits and measurement')
    ctx=measurement.run(panel,OUT,PRIVATE)
    labels=measurement.label_audit(ctx,panel,OUT)
    require(labels==0,'New human evidence requires review')
    log('As-of annual history')
    links=history.run(panel,OUT,PRIVATE)
    history.compare(panel,links,OUT)
    with threadpool_limits(1):
        log('Dynamic and within-between comparisons')
        reversal.run(panel,OUT)
        log('Single learner controlled grid')
        forecast.run(panel,ctx,OUT,PRIVATE)
    log('Independent source and version checks')
    q=evidence.review(OUT,PRIVATE)
    selected=evidence.sample(OUT,PRIVATE)
    evidence.finance(OUT,PRIVATE)
    evidence.integrate(links,q,selected,ctx,panel,OUT,PRIVATE)
    require(digest(ROOT/'output/manifest.json')==key and code()==sources,'midrun changes')
    require(not json.loads((ROOT/'phase_next/design.json').read_text())['open_automatically'],'prospective lock')
    log('Complete with evidence restrictions')
    paths=[p for d in [OUT,PRIVATE] for p in d.rglob('*') if p.is_file()]
    files={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    save(dict(started=run,finished=stamp(),master=key,base_run=m['run_id'],code=sources,files=files,
             state='EXPLORATORY_ONLY',tests=22,validated=0,confirmatory=0),prior)
if __name__=='__main__':
    calculate()
    if '--analysis-only' not in sys.argv:
        from phase_next.publish import publish
        publish()

