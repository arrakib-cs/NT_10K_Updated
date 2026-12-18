"""Reproduce the immutable historical extension. This command never collects, opens a holdout or signs evidence."""
import csv,sys,subprocess,struct,uuid,zipfile,json,xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime,timezone
from scipy.stats import rankdata
from study import evidence,analysis,integrate,obligations,report
from study.evidence import T,P,A,BASE,ROOT,OUT,STORE,require,read,np,pd,table,digest
from study.verify import verify
from audit_tools import build_independent as pack
from audit_tools.release import inputs
DOC=ROOT/'docs'
SOURCE=ROOT/'study'
FROZEN=ROOT/'output/checkpoints/before_sample_S1/NT10K_Independent_Audit.zip'
def fingerprint(files):
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)}
def test():
    tmp=P/('tmp_'+uuid.uuid4().hex)
    cmd=[sys.executable,'-B','-m','pytest','-q','-p','no:cacheprovider','tests','phase_next/test_focus.py',
       'study/test_study.py','--basetemp',str(tmp),'--junitxml',str(P/'tests.xml'),'--tb=short']
    with (P/'tests.log').open('wb') as log:subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
def grouped():
    x=pd.read_csv(P/'expanded_predictions.csv',float_precision='round_trip')
    rows=[]
    for model in read(T/'benchmark.csv').model:
        y=x.provisional_over_15.to_numpy(float);p=x[model].to_numpy(float)
        order=np.argsort(p)
        cuts=[0]
        for j in range(40,len(y)-19,40):
            if p[order[j-1]]!=p[order[j]]:cuts.append(j)
        for j,(a,b) in enumerate(zip(cuts,cuts[1:]+[len(p)])):
            idx=order[a:b];z=y[idx];q=p[idx];pos=int(z.sum())
            require(len(idx)>=20 and 0<q.min()<=q.max()<1,'privacy or probability')
            rows.append(dict(model=model,bin=j+1,positive=pos,negative=len(idx)-pos,mean_probability=q.mean(),
                within=rankdata(q)[z==1].sum()-pos*(pos+1)/2,brier=((q-z)**2).sum(),
                log_loss=-(z*np.log(q)+(1-z)*np.log1p(-q)).sum()))
    table(rows,'group_proof')
def publish():
    lock=json.loads((SOURCE/'freeze.json').read_text())
    require(digest(FROZEN)==lock['prior'],'baseline drift')
    proof=ET.parse(P/'tests.xml').findall('.//testcase')
    require(len(proof)==280 and all(not list(c) for c in proof),'incomplete suite')
    table([dict(module=c.get('classname'),name=c.get('name'),status='passed') for c in proof],'tests')
    grouped()
    report.run()
    with zipfile.ZipFile(FROZEN) as z:
        body={k:z.read(k) for k in z.namelist() if k not in ('INVENTORY.csv','PACKAGE_SHA256.json')}
    intro="""# S1 independent audit · historical evidence

Start with the [current manuscript](docs/S1_MANUSCRIPT.md), [methods and review handoff](docs/S1_METHODS.md), [56 issues](docs/S1_AUDIT.csv), [six supplementary issues](docs/S1_SUPPLEMENT.csv) and [current manifest](output/study/manifest.json). Prior reports below are versioned history. The new collection supersedes earlier retrieval counts. No confirmation, signed legal labels or completed human validation.

After extraction, run the standard-library checks from the extracted root with the archive path as an argument to study/verify.py and audit_tools/verify_independent.py. The latter checks the retained historical package. Grouped sums permit independent reconstruction of loss, Brier score and AUC. Review thresholds using group_proof.csv in ascending forecast order. No individual prediction, text, identifier or raw source is distributed. The 280-test suite includes the prior 247 tests and 12 additional focused tests plus 21 S1 tests. Do not sum prior release totals.

---

"""
    body['START_HERE.md']=intro.encode()+body['START_HERE.md']
    public=[*SOURCE.glob('*.py'),SOURCE/'freeze.json',ROOT/'run_study.ps1',DOC/'S1_METHODS.md',DOC/'S1_MANUSCRIPT.md',
        DOC/'S1_AUDIT.csv',DOC/'S1_SUPPLEMENT.csv',OUT/'figures/reversal.svg',OUT/'figures/paired.svg']
    names='amendments asof benchmark claim_disagreement context_spearman dispositions document_flow forecast_groups form_development group_proof history_coverage joint_power lead_checks levels local_cues local_horizons omissions paired ppml precision prior_review regulatory roa S1_cues S1_horizons sample_flow schedules selection strata tests transport vintages'.split()
    public.extend([T/(n+'.csv') for n in names]+[T/'gates.json',T/'pilot_state.json'])
    require(set(T.iterdir())=={p for p in public if p.parent==T},'unexpected table')
    for p in public:
        key=p.relative_to(ROOT).as_posix()
        require(p.resolve()==p and key not in body,'source collision')
        body[key]=p.read_bytes()
    require(all(p.relative_to(ROOT).as_posix() in body for p in DOC.rglob('*.md')),'missing report')
    private=[p for p in P.iterdir() if p.is_file() and p.suffix in {'.csv','.xml','.log'}]
    private.extend((P/'pilot').glob('*.html'))
    receipts=list((STORE/'receipts').glob('*.json'))+list((STORE/'recovery/receipts').glob('*.json'))
    require(all(digest(p)==p.stem for p in receipts),'receipt mismatch')
    hidden=dict(files=fingerprint(private),receipts=fingerprint(receipts),inputs=fingerprint(
        [ROOT/'output/manifest.json',BASE/'manifest.json',BASE/'analysis.json',ROOT/'data/interim/05_public_facts.csv',
         A/'sec/filings.csv',A/'universe/annual_candidates.csv',ROOT/'data/processed/10_events.csv']))
    (P/'lineage.json').write_bytes(pack.encode(hidden))
    info=dict(generated_utc=datetime.now(timezone.utc).isoformat(),state='HISTORICAL_ONLY_WITH_RESEARCH_BLOCKS',
        protocol=lock,inputs=hidden['inputs'],local_hash=digest(P/'lineage.json'),public=fingerprint(public),
        receipt_count=len(receipts),tests=dict(passed=len(proof),errors=0,skipped=0,failures=0,
            warnings='See local test log for dependency warnings',log_sha=digest(P/'tests.log'),xml_sha=digest(P/'tests.xml')),
        prior_aggregate_release=lock['prior'],prospective_open=False,reviewed_outcomes=0)
    (OUT/'manifest.json').write_bytes(pack.encode(info))
    body['output/study/manifest.json']=pack.encode(info)
    pack.check_body(body)
    # Verify the extension before the existing publisher's own atomic swap and final CRC check.
    import io
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        for k,v in body.items():z.writestr(k,v)
        z.writestr('PACKAGE_SHA256.json',pack.encode({k:pack.digest(v) for k,v in body.items()}))
    verify(stream)
    pack.publish(body)
    verify(pack.DEST)
def run():
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.executable).resolve()==(ROOT/'.venv_nt10k/Scripts/python.exe').resolve(),'wrong environment')
    for d in (P,T,OUT/'figures'):d.mkdir(exist_ok=True,parents=True)
    require(not (BASE/'private/S1_transport.lock').exists(),'collector active')
    inputs()
    pre=json.loads((BASE/'analysis.json').read_text())
    require(digest(ROOT/'output/manifest.json')==pre['master'] and all(digest(ROOT/k)==h for k,h in {**pre['files'],**pre['code']}.items()),'master or focused drift')
    test()
    evidence.run()
    analysis.run()
    integrate.run()
    obligations.run()
    publish()
if __name__=='__main__':run()
