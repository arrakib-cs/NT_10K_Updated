from .common import *
import subprocess
def run():
    report=OUT/'local'/'reporting.xml'
    args=[sys.executable,'-B','-m','pytest','-s','-q','-p','no:cacheprovider','--tb=short',str(OUT/'reporting/test_reporting.py'),str(OUT/'src/test_science.py')+'::test_classification_rule',str(OUT/'src/test_science.py')+'::test_reproducible_proof',str(OUT/'src/test_science.py')+'::test_paired_identity','--junitxml',str(report)]
    proc=subprocess.run(args,capture_output=True)
    write('local/reporting.log',proc.stdout+proc.stderr)
    print((proc.stdout+proc.stderr).decode('utf8',errors='replace')[-1700:])
    require(proc.returncode==0,'reporting tests')
    t=ET.parse(report).findall('.//testcase')
    require(len(t)>=16 and all(not list(r) for r in t),'incomplete reporting checks')
    write(AU+'reporting_tests.csv',csvbytes([dict(test=r.get('name'),status='passed') for r in t]))
if __name__=='__main__':run()
