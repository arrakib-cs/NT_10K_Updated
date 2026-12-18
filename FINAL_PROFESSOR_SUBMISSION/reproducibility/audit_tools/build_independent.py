"""Package the certified run. Supplements are derived in memory. No input files are edited."""
from pathlib import Path
import tokenize,csv,io,json,hashlib,re,sys,zipfile,collections,os
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
from scipy.stats import rankdata
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from audit_tools.verify_independent import require,verify
from scripts.package_project import PRIVATE
from audit_tools.release import inputs
DEST=ROOT/'NT10K_Independent_Audit.zip'

def digest(b):return hashlib.sha256(b).hexdigest()
def encode(o):return (json.dumps(o,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
def as_csv(records):
    return pd.DataFrame(records).to_csv(index=False,lineterminator='\n').encode()
def read(k):return json.loads((ROOT/k).read_bytes())
def forecasts(m):
    def get(k):
        p=ROOT/k
        if k.startswith('output/next/'):
            require(digest(p.read_bytes())==read('output/next/analysis.json')['files'][k],'Changed '+k)
        else:require(digest(p.read_bytes())==m['outputs'][k],'Changed '+k)
        return pd.read_csv(p,dtype={'source_record_id':str},float_precision='round_trip')
    yname='provisional_over_15'
    base='output/tables/ml/'
    bench='output/tables/benchmarks/'
    ext='output/audit/extension/'
    main='output/audit/primary/'
    key='source_record_id'
    def sample(df,member,flag):
        keep=set(member.loc[member[flag].eq(True),key])
        return df.loc[df[key].isin(keep)]
    b=get(bench+'predictions.csv')
    member=get(bench+'membership.csv')
    other=get(ext+'predictions.csv')
    baseline=get(base+'predictions.csv')
    panels=[
       (base+'metrics.csv',{'main':baseline}),
       (base+'earlier_metrics.csv',{'earlier':get(base+'earlier_predictions.csv')}),
       (base+'unseen_metrics.csv',{'unseen_firm':sample(baseline,get(base+'membership.csv'),'unseen_firm_test')}),
       (bench+'metrics.csv',{**{g:q for g,q in b.groupby('period')},**{flag:sample(b[b.period.eq('main')],member[member.period.eq('main')],flag) for flag in ['unseen_firm','novel_text']}}),
       (ext+'metrics.csv',{**{g:q for g,q in other.groupby('period')},**{g+'_novel':q[q.novel.eq(True)] for g,q in other.groupby('period')}}),
       (main+'ml_metrics.csv',{'main':get(main+'private_predictions.csv')})]
    phase=read('output/next/analysis.json')
    focus_metrics='output/next/tables/matched_metrics.csv'
    focus_preds='output/next/private/matched_predictions.csv'
    for k in [focus_metrics,focus_preds]:
        require(digest((ROOT/k).read_bytes())==phase['files'][k],'Stale supplemental forecasts')
    panels.append((focus_metrics,{'main':pd.read_csv(ROOT/focus_preds,dtype={key:str},float_precision='round_trip')}))
    rows=[]
    for f,pieces in panels:
        for r in get(f).to_dict('records'):
            period=r.get('period','main')
            part=pieces[period]
            require(part[key].is_unique and len(part)==int(r['n']),'Denominator '+str((f,period,len(part),r['n'])))
            p=part[r['model']].to_numpy(float)
            y=part[yname].to_numpy(int)
            require(np.isin(y,[0,1]).all() and ((p>=0)&(p<=1)).all(),'Label or score domain')
            # Merge adjacent deciles. Never split equal probabilities across groups.
            order=p.argsort()
            cuts=[0]
            for boundary in np.arange(1,10)/10:
                end=int(np.searchsorted(p[order],boundary))
                if end-cuts[-1]>=20 and len(p)-end>=20:cuts.append(end)
            cuts.append(len(p))
            for j,(i,k) in enumerate(zip(cuts,cuts[1:]),start=1):
                ii=order[i:k]
                a=p[ii]
                t=y[ii].astype(bool)
                d=a>=.5
                clip=a.clip(np.finfo(float).eps,1-np.finfo(float).eps)
                n1=int(t.sum())
                rows.append(dict(metrics_file=f,period=period,model=r['model'],group=j,n=len(a),label_0=len(a)-n1,
                    label_1=n1,mean_probability=a.mean(),tn=int((~t&~d).sum()),fp=int((~t&d).sum()),
                    fn=int((t&~d).sum()),tp=int((t&d).sum()),brier_sum=((a-t.astype(int))**2).sum(),
                    log_loss_sum=-np.log(clip[t]).sum()-np.log1p(-clip[~t]).sum(),
                    within_concordance=rankdata(a)[t].sum()-n1*(n1+1)/2))
    return as_csv(rows)

def tests(m,body):
    root=ROOT/m['logs']
    cases=[]
    for file in ['junit.xml','tests.log','pip_check.log']:
        k=m['logs']+'/'+file
        require(digest((root/file).read_bytes())==m['outputs'][k],'Log drift')
    suites=ET.parse(root/'junit.xml')
    for c in suites.iter('testcase'):
        require(not any(c.find(k) is not None for k in ('failure','error','skipped')),'Test result changed')
        cases.append(dict(module=c.attrib['classname'],test=c.attrib['name'],seconds=c.attrib['time'],status='passed'))
    require(len(cases)==m['tests']['passed'],'Test count')
    log=(root/'tests.log').read_text(encoding='utf8')
    match=re.search(r'(\d+) passed, (\d+) warnings in ([\d.]+)s',log)
    require(match and int(match[1])==len(cases),'Missing pytest evidence')
    body['test_evidence/test_cases.csv']=as_csv(cases)
    body['test_evidence/summary.json']=encode(dict(run=m['run_id'],state=m['state'],python=m['python'],tests=m['tests'],
               warnings=int(match[2]),pytest_seconds=float(match[3]),pip_check=m['pip_check'],
               source_sha256={k.rsplit('/',1)[1]:h for k,h in m['outputs'].items() if k.startswith(m['logs']+'/')},
               scope='Existing synthetic software validation from this run. Independent package checks are separate.'))

TABLE_EXCLUDE={'membership.csv','predictions.csv','earlier_predictions.csv','earlier_cv_2010.csv',
                'earlier_cv_2013.csv','xgb_shap_local_log_odds.csv'}
EXTRA='''01_annual_variable_missing 01_dates 01_notice_forms 01_raw_variable_missing 01_underlying_forms
02_year_alignment 03_forms 04_deadline_audit 05_auditor_codes 05_formula_checks 05_industry_auditor 05_sic_industry
sec/quarters universe/quarters deadlines/calendar deadlines/overlaps pilot/coverage financial/periods_by_notice_year
measurement/accuracy extension/curves extension/errors extension/registry extension/stacking'''.split()
def check_body(body):
    banned=('data/','output/models/','output/checkpoints/','output/logs/','output/restricted','output/historical/ml/')
    for k,b in body.items():
        require(not k.startswith(banned) and not re.search(r'(?i)(?:__pycache__|\.venv|private_|\.(?:joblib|pkl|zip|pyc|env)$)',k),'Excluded '+k)
        require(not PRIVATE.search(b),'Potential credential '+k)
        if k.endswith(('.png','.pdf')):continue
        t=b.decode('utf-8-sig')
        if k.endswith('.py'):
            # Only literals and comments can hold contact details. @ is also matrix multiplication.
            t=chr(10).join(x.string for x in tokenize.generate_tokens(io.StringIO(t).readline) if x.type in (tokenize.STRING,tokenize.COMMENT,tokenize.FSTRING_MIDDLE))
        require(not re.search(r'(?i)\b[a-z]:[\\/]users[\\/]|\b[\w.+-]+@(?!example\.invalid\b)[\w-]+\.[\w.-]+|(?<!\w)sk-[A-Za-z0-9_-]{28,}|gh[pousr]_[A-Za-z0-9]{30,}|Bearer [\w.=-]{18,}',t),'Sensitive string '+k)
        if k.endswith('.csv'):
            h=set(next(csv.reader(io.StringIO(t))).copy())
            require(not {f.lower() for f in h}&{'source_record_id','record_ids','cik','gvkey','event_id','cusip','permno','accession','blind_id','narrative_text','narrative_clean','security_id'},'Row-level '+k)

def main():
    m=inputs()
    old=read('output/final/release_manifest.json')
    require(old['run']==m['run_id'] and old['master_manifest']==digest((ROOT/'output/manifest.json').read_bytes()),'Release mismatch')
    original=ROOT/old['archive']
    require(digest(original.read_bytes())==old['sha256'],'Stale evaluation package')
    with zipfile.ZipFile(original) as z:
        require(z.testzip() is None,'Base CRC')
        body={k:z.read(k) for k in old['package_files']}
    require(all(digest(b)==old['package_files'][k] for k,b in body.items()),'Prior release hash')
    body.pop('START_HERE.md')
    def add(p):
        k=p.relative_to(ROOT).as_posix()
        require(p.is_file() and p.resolve()==p,'Unexpected file '+k)
        b=p.read_bytes()
        if k in body:require(body[k]==b,'Changed archive member '+k)
        if k in m['outputs']:require(m['outputs'][k]==digest(b),'Stale result '+k)
        if k in m['code']:require(m['code'][k]==digest(b),'Code drift '+k)
        body[k]=b
    for d,exts in [('docs',{'.md','.csv','.json','.txt'}),('config',{'.json'}),('scripts',{'.py'}),
                   ('tests',{'.py'}),('src',{'.py','.html'}),('audit_tools',{'.py'}),('notebooks',{'.py'})]:
        for p in (ROOT/d).rglob('*'):
            if p.is_file() and p.suffix in exts and '__pycache__' not in p.parts:add(p)
    for p in ROOT.iterdir():
        if p.suffix in {'.ps1','.py'} or p.name=='requirements.txt':add(p)
    for k in m['outputs']:
        p=ROOT/k
        if (k.startswith('output/tables/') and p.name not in TABLE_EXCLUDE
            or k.startswith('output/audit/') and k.endswith('.json') and '/contracts/' not in k
            or k in {'output/audit/'+n+'.csv' for n in EXTRA}
            or k in {'output/reports/ml/evaluation.md','output/reports/ml/summary.json','output/historical/summary.json',
                     'output/historical/text/coverage.json','output/historical/text/comparison.csv'}
            or k.startswith('output/figures/') and p.suffix in {'.svg','.png','.pdf'}):add(p)
    require(set(m['code'])<=set(body),'Missing project code')
    tests(m,body)
    body['forecast_audit/grouped_predictions.csv']=forecasts(m)
    clean=read('output/final/manifest_public.json')
    clean.update(outputs={k:h for k,h in m['outputs'].items() if k in body},pip_check=m['pip_check'],
        scope='Sanitized current run. The full inventory digest and master hash bind private items. Only included output paths are listed individually.',
        original_outputs=len(m['outputs']),supporting_files=len(m['supporting_inputs']),archive_incomplete=m['archive_incomplete'])
    body['output/manifest.json']=encode(clean)
    body['START_HERE.md']=INTRO.encode('utf8')
    phase=read('output/next/manifest.json')
    require(phase['master']==clean['source_manifest_sha256'] and phase['local_evidence_digest']==digest((ROOT/'output/next/analysis.json').read_bytes()),'Phase master mismatch')
    for k,h in phase['files'].items():
        require(k.startswith(('phase_next/','output/next/tables/','docs/','audit_tools/')) or k in {
            'output/next/design_lock.json','output/next/results.html','output/next/additional_issues.csv','output/next/progress.json','run_focus.ps1'},'Disallowed phase path')
        add(ROOT/k)
        require(digest(body[k])==h,'Stale focused output '+k)
    add(ROOT/'output/next/manifest.json')
    check_body(body)
    publish(body)

def publish(body):
    rows=[dict(path=k,bytes=len(b),sha256=digest(b)) for k,b in sorted(body.items())]
    body['INVENTORY.csv']=as_csv(rows)
    body['PACKAGE_SHA256.json']=encode({k:digest(b) for k,b in body.items()})
    partial=DEST.with_suffix('.zip.partial')
    with zipfile.ZipFile(partial,'w') as z:
        for k,b in sorted(body.items()):
            info=zipfile.ZipInfo(k,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    require(partial.stat().st_size<10000000,'Archive exceeds 10 MB')
    verify(partial)
    os.replace(partial,DEST)
    verify(DEST)
    with zipfile.ZipFile(DEST) as z:
        listing=[dict(path=i.filename,bytes=i.file_size,compressed_bytes=i.compress_size,sha256=digest(z.read(i))) for i in z.infolist()]
    DEST.with_suffix('.files.csv').write_bytes(as_csv(listing))
    print(DEST.stat().st_size,digest(DEST.read_bytes()))
    print(collections.Counter(k.split('/')[0] for k in body))
    print('Markdown reports',sum(k.startswith('docs/') and k.endswith('.md') for k in body))
    print('Python',sum(k.endswith('.py') for k in body))

INTRO="""# Independent NT 10-K audit

Start with the [focused research update](docs/FOCUSED_RESEARCH_UPDATE.md), [matched comparisons](output/next/results.html) and [current audit ledger](docs/RESEARCH_AUDIT_CURRENT.csv). The [focused manifest](output/next/manifest.json) extends the preceding master run. The local lock requires independent registration. The 22 focused tests include 10 previously run tests. Do not add them to the prior total. No private reader kit, SEC request key or matched prediction row is included.

The earlier release remains accessible through the [final audit](docs/FINAL_RESEARCH_AUDIT.md), [22 exhibits](output/final/exhibits/index.html) and [dashboard](output/final/dashboard.html). The [method](docs/TRUST_SCORE_METHODOLOGY.md) defines equal-weight M1. The [ablation report](docs/TRUST_COMPONENT_ABLATION_REPORT.md) discusses the 12 additions, reweighting and separate-term comparisons. All empirical forecasts are exploratory. The official financial grid, human validation and verified outcomes remain blocked.

## Audit without the raw data

Extract the archive to a separate folder. Python 3.12 with the standard library suffices for the following command when run from that folder with the ZIP path adjusted to its location.

    python audit_tools/verify_independent.py ../NT10K_Independent_Audit.zip

The verifier reads the ZIP directly, checks its integrity, reconciles the research manifest and reconstructs discrimination, probability losses and counts from grouped evidence. The [run manifest](output/manifest.json) omits private paths and machine details. The public release manifest is preserved with its earlier scope. [Test results](test_evidence/summary.json) and [test cases](test_evidence/test_cases.csv) reflect the last master run. Package checks are separate. [INVENTORY.csv](INVENTORY.csv) covers all payloads before the two index files. PACKAGE_SHA256.json also checks the inventory and omits its own hash.

## Permitted prediction evidence

[Grouped predictions](forecast_audit/grouped_predictions.csv) summarize historical out-of-sample predictions by model and evaluation cohort. The project treats individual forecasts, labels, membership and feature contributions as private. No permission to redistribute the underlying row-level observations was established. There are no issuer identifiers, event keys, precise dates or cross-model row links here. Each row represents at least 20 forecasts merged from adjacent probability tenths. Counts label_1 and label_0 use the supplied delay above 15 days and its complement. These counts do not establish a missed legal filing deadline. The cohorts overlap and must not be added together. Earlier periods use 2016–19 and main periods use 2020–24.

For each metrics file, period and model, sum the four confusion counts at threshold 0.5. Divide the loss totals by total n. In increasing group order add within_concordance plus label_1 times the cumulative label_0 count of all earlier groups. Divide this sum by the product of total positive and negative counts to recover ROC AUC with half credit for ties. Per-firm bootstrap resampling and model refitting require the authorized private workspace. Model-period uncertainty, resampling design and paired results are included as aggregates.

## File map

- docs contains all research reports, reviews, dictionaries, literature matrices, issue dispositions and methods.
- output/audit/primary contains the composite and separate ML grids, full contrast families, coefficient and robustness tables, score and coverage diagnostics.
- output/tables contains descriptive statistics, correlations, paired sample sizes, earlier model comparisons, validation, feature importance and econometric results.
- output/audit contains aggregate SEC, sample, deadline, vintage, annotation, survival and market checks. Missing source documents, review sheets, row-level joins and fitted objects are intentional. See docs/VALIDATED_INPUTS.md for contracts.
- src, scripts, tests, audit_tools, config, root PowerShell runners and requirements.txt supply the project implementation. Historical documentation can mention paths and evidence available only in the private workspace. Do not run the data pipeline on this reduced package expecting to recreate the licensed source files.
"""
if __name__=='__main__':main()
