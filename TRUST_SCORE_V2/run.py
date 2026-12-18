"""Isolated phase runner. Execute with run_TRUST_SCORE_V2.ps1 from the root."""
import sys,subprocess,struct,uuid,zipfile,xml.etree.ElementTree as ET
from .common import *
from . import models,history,review,language,science,additional

def check():
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.executable).resolve()==(ROOT/'.venv_nt10k/Scripts/python.exe').resolve(),'interpreter')
    require(digest(ROOT/'NT10K_Independent_Audit.zip')==CFG['prior_zip'],'baseline mismatch')
    require(not CFG['confirmatory_access'] and not CFG['allow_promote'],'locked')
    require(not any(p.is_file() for p in (ROOT/'data/external/validated').rglob('*')),'new gated data need review')
    require(not any((P/'returns').glob('*.csv')),'Use review module for separate human evidence')
    data=json.loads((S/'manifest.json').read_text())
    for key,h in data['inputs'].items():require(digest(ROOT/key)==h,'upstream drift '+key)
    require(digest(S/'private/lineage.json')==data['local_hash'],'private manifest')
    previous=json.loads((S/'private/lineage.json').read_text())
    for key,h in previous['files'].items():require(digest(ROOT/key)==h,'source drift '+key)
    for manifest,groups in [(N/'analysis.json',['code','files']),(ROOT/'output/manifest.json',['code','outputs'])]:
        source=json.loads(manifest.read_text())
        for group in groups:
            for key,h in source[group].items():require(digest(ROOT/key)==h,'input changed '+key)
    require(len(read(S/'private/document_inspection.csv'))==847,'sample')
def tests():
    cmd=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests','phase_next/test_focus.py','study/test_study.py',
        'TRUST_SCORE_V2/tests','--basetemp',str(P/('tmp_'+uuid.uuid4().hex)),'--junitxml',str(P/'tests.xml'),'--tb=short']
    with (P/'tests.log').open('wb') as stream:subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,check=True)
    cases=ET.parse(P/'tests.xml').findall('.//testcase')
    require(len(cases)>=314 and all(not list(c) for c in cases),'incomplete test run')
    save([dict(module=c.get('classname'),name=c.get('name'),status='passed') for c in cases],'tests')
    print('Passed',len(cases))
def core():
    for path in (P,T,F,D):path.mkdir(exist_ok=True)
    check()
    print('Verified prior release')
    tests()
    d=models.build_panel();q=language.panel(d)
    history.run();review.run();additional.run()
    science.run(d,q)
    print('Measurement and history complete')
    models.run(d,q)
    print('Historical comparisons complete')
if __name__=='__main__':
    core()
    from .release import publish
    publish()

