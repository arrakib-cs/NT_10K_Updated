import sys,subprocess,uuid,xml.etree.ElementTree as ET,struct
from .base import *
def check():
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.executable).resolve()==(ROOT/'.venv_nt10k/Scripts/python.exe').resolve(),'locked interpreter')
    require(digest(ROOT/'NT10K_TrustScore_V2_Independent_Audit.zip')==json.loads(LOCK.read_text())['prior'],'prior release')
    for path in [P,T,DEST]:path.mkdir(parents=True,exist_ok=True)
    from TRUST_SCORE_V2.run import check as prior
    prior()
def tests():
    cmd=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests','phase_next/test_focus.py','study/test_study.py','TRUST_SCORE_V2/tests','submission/test_submission.py','--basetemp',str(P/('tmp_'+uuid.uuid4().hex)),'--junitxml',str(P/'tests.xml'),'--tb=short']
    with (P/'tests.log').open('wb') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
    cases=ET.parse(P/'tests.xml').findall('.//testcase')
    require(len(cases)>=357 and all(not list(c) for c in cases),'incomplete test run')
    save([dict(module=c.get('classname'),name=c.get('name'),status='passed') for c in cases],'tests')
    print('Passed',len(cases))
if __name__=='__main__':
    check()
    tests()
    if '--tests' not in sys.argv:
        from . import labels,cases,language,audit,evidence,review,econ,forecast,publish
        labels.labels()
        for mod in [cases,language,audit,evidence,review,econ,forecast,publish]:mod.run()

