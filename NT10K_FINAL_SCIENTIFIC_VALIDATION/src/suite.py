from .core import *
import uuid,subprocess,xml.etree.ElementTree as ET
def run():
    args=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests','phase_next/test_focus.py','study/test_study.py','TRUST_SCORE_V2/tests','submission/test_submission.py','professor/test_analysis.py',str(F/'src/test_science.py'),'--basetemp',str(V/('tmp_'+uuid.uuid4().hex)),'--junitxml',str(V/'tests.xml'),'--tb=short']
    with (V/'tests.log').open('wb') as out:r=subprocess.run(args,stdout=out,stderr=subprocess.STDOUT)
    tests=ET.parse(V/'tests.xml').findall('.//testcase')
    put([dict(module=t.get('classname'),test=t.get('name'),status='passed' if not list(t) else 'inspect log') for t in tests],'tests',17)
    print(len(tests),r.returncode);require(r.returncode==0 and tests and all(not list(t) for t in tests),'inspect private/tests.log')
if __name__=='__main__':run()
