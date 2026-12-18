from .panel import *
import uuid,subprocess,xml.etree.ElementTree as ET
def run():
    args=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests','phase_next/test_focus.py','study/test_study.py','TRUST_SCORE_V2/tests','submission/test_submission.py','professor/test_analysis.py','--basetemp',str(P/('tmp_'+uuid.uuid4().hex)),'--junitxml',str(P/'tests.xml'),'--tb=short']
    with (P/'tests.log').open('wb') as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
    c=ET.parse(P/'tests.xml').findall('.//testcase')
    require(len(c)>=378 and all(not list(r) for r in c),'suite')
    save([dict(module=r.get('classname'),test=r.get('name'),status='passed') for r in c],'Test_Results',AU)
    print('passed',len(c))
if __name__=='__main__':run()

