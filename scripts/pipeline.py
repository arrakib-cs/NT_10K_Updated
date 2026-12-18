"""Each invocation publishes only artifacts actually emitted in that invocation."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
from scripts import evidence_checkpoint as cache
EVIDENCE_ONLY = sys.argv[1:] == ['--evidence-only']
if sys.argv[1:] and not EVIDENCE_ONLY:
    raise ValueError("Unknown option")
RUN=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
LOG=ROOT/'output/logs'/RUN
CURRENT=ROOT/'output/manifest.json'
STEPS=[
('00','00_archive','output/historical/summary.json'),
('00','00_legacy_ml','output/historical/ml/settings.json'),
('01','01_inventory','data/interim/01_nt10k_inventory.csv'),
('02 03 04 05 06','02_timing','data/interim/06_timing.csv'),
('03','03_sec_stage','output/audit/sec/summary.json'),
('03','03_universe','output/audit/universe/summary.json'),
('03','03_bridge','output/audit/bridge/summary.json'),
('03','03_link','data/interim/03_linkage.csv'),
('04','04_deadlines','output/audit/deadlines/summary.json'),
('07 08 09','07_narrative','data/interim/07_narrative.csv'),
('09','08_pilot','output/audit/pilot/summary.json'),
('10','10_freeze','data/processed/10_events.csv'),
('05','05_public_facts','output/audit/public_facts/summary.json'),
('05','05_vintages','data/interim/05_vintages.csv'),
('03 04 05 06 09 10','10_validate','data/processed/10_validated.csv'),
('03','03_verification','output/audit/verification/summary.json'),
('03','pilot_review','output/audit/document_pilot/summary.json'),
('09','09_disclosure','output/audit/disclosure/summary.json'),
('09','09_measurement','output/audit/measurement/summary.json'),
('11','11_describe','output/figures/11_population.svg'),
('12','12_models','output/tables/12_estimates.csv'),
('13','13_survival','output/audit/13_survival.json'),
('13','13_risks','output/audit/risks/summary.json'),
('14 15 16','14_predict','output/reports/ml/summary.json'),
('14 15 16','15_benchmarks','output/audit/benchmarks/summary.json'),
('14 15 16','16_extension','output/audit/extension/summary.json'),
('17','17_market','output/audit/17_market.json'),
('17','public_factors','output/audit/independent/factors.json'),
('17','17_selection','output/audit/market_review/summary.json'),
('17','17_verified_market','output/audit/market_verified/summary.json'),
('18','18_independent','output/audit/independent/stats.json'),
('18','18_diagnostics','output/audit/independent/design.json'),
('18','19_certify','output/audit/independent/certification.json'),
('09 12 14 15 16 18','20_primary','output/audit/primary/summary.json'),
('18 19','19_report','output/reports/research.html')]
PHASES=[
('Historical replay','6–9, 13, 31, 32, 39, 44','Original component provenance incomplete','Scoring source and vendor definitions'),
('Inventory','4, 7, 9, 54','Conditional on supplied extract','Independent universe'),
('Identification','3–5','Conflicting linked periods retained','Dated issuer links'),
('SEC matches','4, 5','Source crosswalk lacks identifiers','Accessions and historical CIK mapping'),
('Outcomes','1, 8, 25, 45','Mechanical threshold only','Status, calendar, eligibility and relief'),
('Financials','2, 49, 51','Raw controls lack publication times','Public release vintages and units'),
('History','3, 14, 47','Left-truncated observed record','Full filing and fulfillment panel'),
('Text','6, 7','Source narrative only','Original exhibits and context'),
('Extraction','10–13, 15, 40, 56','Rule hits need validation','Human labels'),
('Measurement','10–16, 45–47','No validated composite','Independent double coding'),
('Event freeze','4, 5, 9, 35','Candidate identifiers only','Adjudication'),
('Descriptives','21, 49, 54–56','Shares conditional on sample','Population denominator'),
('Associations','18–26, 50–53','Exploratory proxy outcomes','Valid controls and identification'),
('Time to filing','27','Requires complete follow-up','Observation ends and competing events'),
('Prediction','33–40','Matched historical proxy cohort','Validated outcomes'),
('Incremental tests','17, 41–48','Prospective P2 B0–B6 sealed','Vintages, validated promises and coding'),
('Evaluation','17, 20, 36–39','Conditional uncertainty','Prospective validation'),
('Market','28–32','Independent panels gated','Security links, timestamps, returns and factors'),
('Robustness','20, 24–26, 50–52','Exploratory sensitivity only','PIT controls and validated endpoints'),
('Reporting','9, 13, 21, 53–55','No publication clearance implied','Resolve documented gates')]
GENERATED=['docs/FINANCIAL_INVENTORY.csv','docs/DATA_DICTIONARY.csv','docs/MODEL_REGISTRY.csv','docs/nlp_dictionary.csv',
           'docs/nlp_features.json','docs/SAMPLE_CONSTRUCTION.md','docs/MISSING_DATA_REPORT.md']
state={'run_id':RUN,'state':'RUNNING','phases':{f'{i:02}':{'name':v[0],'status':'PENDING'}
       for i,v in enumerate(PHASES)},'steps':[],'outputs':{},'logs':LOG.relative_to(ROOT).as_posix(),
       'skipped':['confirmatory P2 ladder','network inside offline analysis','human adjudication']}


def check(test,why):
    if not test:
        raise ValueError(why)


def atomic(path,s):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(s,encoding='utf-8')
    tmp.replace(path)


def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def code():
    files=[Path('run_pipeline.ps1'),Path('requirements.txt'),Path('docs/dispositions.txt'),Path('docs/RESEARCH_BRIEF.md'),Path('docs/HUMAN_VALIDATION_PROTOCOL.md'),Path('docs/review56.csv'),Path('docs/literature.csv'),Path('docs/literature_comparison.csv'),Path('docs/TRUST_SCORE_METHODOLOGY.md'),Path('docs/MEASUREMENT_MANUAL.md'),Path('docs/SEC_VERIFICATION_METHODS.md')]
    for folder in ['src','scripts','tests','config']:
        files += [p for p in Path(folder).rglob('*') if p.suffix in ['.py','.json','.csv','.txt','.html']]
    return {p.as_posix():sha(p) for p in sorted(files)}


def supporting_inputs():
    paths=[Path('data/reference/archive.local.json'),Path('data/reference/sec_historical_name_candidates.csv')]
    for folder in ['data/external/sec','data/external/validated','data/external/public']:
        paths.extend(Path(folder).rglob('*'))
    return {p.as_posix():sha(p) for p in sorted(paths) if p.is_file()}


def files():
    roots=['output/audit','output/tables','output/models','output/reports','output/figures','output/historical',
           'data/interim','data/processed']
    paths=[p for r in roots for p in Path(r).rglob('*') if p.is_file()]
    paths.extend(Path(x) for x in GENERATED if Path(x).is_file())
    return {p.as_posix():p.stat().st_mtime_ns for p in paths}


def checkpoint():
    data=json.dumps(state,indent=2,ensure_ascii=False)+'\n'
    if state['state']!='SUCCESS_WITH_RESEARCH_BLOCKS':
        atomic(LOG/'manifest.json',data)
        atomic(CURRENT,data)
    report=['# Reconstruction status','',f"Run {RUN} UTC · {state['state']}. Only byte-verified files listed in a successful output/manifest.json are current.",
        '', 'The project remains scientifically partial. Each command and its full output list are in the manifest. See docs/VALIDATION_REPORT.md for checks and output/logs for run history.',
        '',f"Software gates for this run: {state.get('tests','pending')}.",
        '','|Phase|Execution|Script and evidence|Issues|Limitation|Needed next|',
        '|---|---|---|---|---|---|']
    for k,v in state['phases'].items():
        name,issues,limit,needed=PHASES[int(k)]
        jobs=[f"{s['name']} ({len(s.get('files',[]))} files)" for s in state['steps'] if k in s['phases']]
        report.append(f"|{k} {name}|{v['status']}|{', '.join(jobs)}|{issues}|{limit}|{needed}|")
    report+=['','## Findings recorded this run','']
    for s in state['steps']:
        if s.get('finding'):
            report.append(f"* {s['name']} — {s['finding']}")
    pending=next((x for x in state['phases'].values() if x['status'] in ('PENDING','FAILED','RUNNING')),None)
    report+=['',('Next task is '+pending['name'] if pending else
        'Review output/audit/verification/pilot_outstanding.csv and docs/HUMAN_VALIDATION_PROTOCOL.md. Keep the prospective test sealed. See output/final for the separately verified evaluation package.')]
    atomic(ROOT/'docs/PROJECT_STATUS.md','\n'.join(report)+'\n')
    if state['state']=='SUCCESS_WITH_RESEARCH_BLOCKS':
        state['outputs']['docs/PROJECT_STATUS.md']=sha('docs/PROJECT_STATUS.md')
        for f in ('tests.log','junit.xml','pip_check.log'):
            state['outputs'][(LOG/f).relative_to(ROOT).as_posix()]=sha(LOG/f)
        check(all(sha(k)==v for k,v in state['outputs'].items()),'Result changed before certification')
        data=json.dumps(state,indent=2,ensure_ascii=False)+'\n'
        atomic(LOG/'manifest.json',data)
        atomic(CURRENT,data)


def command(name,args):
    print(f'Running {name}',flush=True)
    log=LOG/(name+'.log')
    with log.open('w',encoding='utf8') as f:
        run=subprocess.run([sys.executable,*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    msg=log.read_text(encoding='utf-8',errors='replace')
    if run.returncode:
        print(msg[-3500:])
        raise RuntimeError(f'{name} failed, see {log}')
    return msg


def environment():
    check(Path(sys.prefix).resolve()==(ROOT/'.venv_nt10k').resolve(),'Wrong interpreter')
    check(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and platform.python_implementation()=='CPython',
          'Require 64-bit CPython 3.12')
    pkgs={d.name:d.version for d in metadata.distributions()}
    for line in Path('requirements.txt').read_text().splitlines():
        package,version=line.split('==')
        check(metadata.version(package)==version,f'Version mismatch for {package}')
    pip=command('pip_check',['-m','pip','check'])
    import numpy as np
    import pandas as pd
    from src.utils.core import verify_inputs
    check(pd.Series([2,3,4]).groupby([0,0,1]).sum().tolist()==[5,4],'Groupby failure')
    state['supporting_inputs']=supporting_inputs()
    state.update(packages=pkgs,python=sys.version,executable=sys.executable,platform=platform.platform(),
        architecture=platform.machine(),numpy=np.__version__,pandas=pd.__version__,pip_check=pip.strip(),
        inputs=verify_inputs(),config={p.stem:json.loads(p.read_text()) for p in Path('config').glob('*.json')})
    state.update(seeds=dict(rebuild=state['config']['settings']['seed'],historical_ml=42,
                            python_hash=os.getenv('PYTHONHASHSEED')),code=code())
    state['code_sha256']=hashlib.sha256(json.dumps(state['code'],sort_keys=True).encode()).hexdigest()


def tests():
    report=LOG/'junit.xml'
    try:
        command('tests',['-m','pytest','-q','tests','--basetemp='+str(LOG/'tmp'),'--junitxml='+str(report)])
    finally:
        if report.exists():
            suites=ET.parse(report).findall('.//testsuite')
            counts={k:sum(int(s.get(k,0)) for s in suites) for k in ['tests','failures','errors','skipped']}
            counts['passed']=counts['tests']-counts['failures']-counts['errors']-counts['skipped']
            state['tests']=counts
    check(state['tests']['passed']>0,'No tests')


def finding(job):
    def read(name):
        return json.loads(Path('output/audit',name+'.json').read_text())
    if job=='20_primary':return str(read('primary/summary')['complete'])+' candidate equal-weight M1 scores. See docs/PRIMARY_ECON.md and output/audit/primary. All analyses exploratory.'
    if job=='00_archive':
        d=json.loads(Path('output/historical/summary.json').read_text())
        return f"{d['status']}. Historical selection {d.get('disposition')}. Numeric replay {d.get('numeric_checks')}."
    if job=='00_legacy_ml': return 'Historical split replayed. See output/historical/ml/differences_from_archive.csv for unresolved differences.'
    if job=='01_inventory':
        d=read('01_inventory_summary')
        return f"{d['nt10k_rows']:,} annual candidates, {d['unique_gvkey']:,} firms. {d['roundtrip_fields']} fields round-tripped."
    if job=='02_timing': return 'Provisional eligibility and timing diagnostics '+str(read('06_eligibility'))
    if job=='07_narrative':
        d=read('nlp_summary')
        return f"{d['extraction']}. {sum(d['evidence_spans'].values()):,} evidence spans. No validated promises."
    if job=='pilot_review':
        a=read('document_pilot/summary')
        return f"{a['header_pair']} complete document pairs received, {a['source_consistent']} aligned by screen, pending adjudication."
    if job=='19_certify':return str(read('independent/certification')['checks'])+' model-period metrics independently recalculated.'
    if job=='03_verification':
        x=read('verification/summary')
        return f"{x['sec_candidates']} candidates. {x['verified_originals']} reviewed originals."
    if job=='09_measurement':
        x=read('measurement/summary')
        return f"{x['human_validated']} human validations, {x['trust_scored']} released scores."
    if job=='16_extension':
        return 'Exploratory only. P2 verified comparisons sealed. '+str(read('extension/summary')['evaluated'])
    if job=='03_universe':
        x=read('universe/summary')
        return f"Indexed {x['notices']} independent NT issuer-accession keys and {x['issuers']} issuers. No verified vendor mapping inferred."
    if job=='03_bridge':
        x=read('bridge/summary')
        return f"{x['unique_screen']} potential two-filing links, all pending issuer review."
    if job=='05_public_facts':
        x=read('public_facts/summary')
        return f"{x['matched_notices']} indexed notices with candidate annual facts. No automatic promotion."
    if job=='09_disclosure':
        x=read('disclosure/summary')
        return f"{x['date_screens']} date screens and {x['verified_targets']} verified targets."
    if job=='13_risks':return str(read('risks/summary')['status'])
    if job=='15_benchmarks':return 'Exploratory TF-IDF, spline and Elastic Net comparisons, plus strict pre-cutoff refit.'
    if job=='17_selection':return 'Matched archive sensitivities only, see tables/market_review.'
    if job=='public_factors':return str(read('independent/factors')['daily_observations'])+' daily observations available for review.'
    if job=='18_diagnostics':return 'Exploratory cue, omitted-variable and past-outcome diagnostics, '+str(read('independent/design')['prior_n'])+' prior cases.'
    if job=='18_independent':return str(read('independent/stats')['status'])
    if job=='03_sec_stage':
        x=read('sec/summary')
        return f"Offline catalogue, {x['quarters_present']}/{x['quarters_expected']} quarters, {x['network_requests']} requests."
    if job=='03_link':
        x=read('linkage/summary')
        return f"{x['verified']} reviewed notices, {x['originals']} verified originals. Link states {x['confidence']}."
    if job=='04_deadlines':
        x=read('deadlines/summary')
        return f"{x['unique_priority']} distinct priority cases, {x['weekend_label_changes']} weekend scenario changes."
    if job=='08_pilot':
        x=read('pilot/summary')
        return f"{x['pilot_n']} blinded pilot cases, {x['validated_n']} independently validated notices."
    if job=='05_vintages':
        x=read('financial/summary')
        return f"Publication review: {x.get('status')}. Events joined {x.get('matched_events',0)}."
    if job=='10_validate':
        x=read('10_validated')
        return f"Separate evidence panel: {x['rows']} candidates, reviewed coverage {x['fields']}."
    if job=='17_verified_market':
        return 'Independent market stage: '+str(read('market_verified/summary').get('status'))
    if job=='10_freeze':
        d=read('10_freeze')
        return f"{d['rows']} × {d['fields']} fields. Full-key joins and original-value validation passed."
    if job=='11_describe': return 'Annual counts and delay bins reconcile to the frozen cohort. See output/tables/11_annual.csv.'
    if job=='12_models':
        import pandas as pd
        d=pd.read_csv('output/tables/12_estimates.csv')
        return f"{d.spec.nunique()} exploratory specifications, {len(d)} contrasts. See 12_estimates.csv and 12_estimation_ids.csv."
    if job=='13_survival': return read('13_survival').get('reason','See risk-set checks')
    if job=='14_predict':
        d=json.loads(Path('output/reports/ml/summary.json').read_text())
        return f"{d['train']} training and {d['test']} test records. Strict information sets withheld."
    if job=='17_market':
        d=read('17_market')
        return f"{d['archived_one']} archived three-day CARs. No independent reconstruction."
    return 'Sensitivity tables, summary and source checks available in output/reports/research.html.'


def execute():
    checkpoint()
    environment()
    if not EVIDENCE_ONLY:
        tests()

    checkpoint()
    for phases,name,primary in STEPS:
        if EVIDENCE_ONLY and name not in cache.DEPENDENCIES:
            continue
        if name=='19_report':
            command('track',['scripts/track.py'])
            state['outputs']['docs/RESEARCH_AUDIT_TRACKER.csv']=sha('docs/RESEARCH_AUDIT_TRACKER.csv')
        item=dict(name=name,phases=phases.split(),primary=primary,status='RUNNING')
        state['steps'].append(item)
        for phase in item['phases']:
            state['phases'][phase]['status']='RUNNING'
        checkpoint()
        reuse=cache.lookup(name,state,primary,sha)
        if reuse:
            log='Revalidated checkpoint '+reuse['run']
            print(name,log,flush=True)
            (LOG/(name+'.log')).write_text(log)
            fresh=reuse['files']
            item['revalidated_from']=reuse['run']
        else:
            before=files()
            log=command(name,['scripts/'+name+'.py'])
            fresh={p:sha(p) for p,v in files().items() if before.get(p)!=v}
            if primary in fresh:
                cache.commit(name,state,fresh)
        skipped=name=='00_legacy_ml' and 'SKIPPED' in log
        check(skipped or primary in fresh,'No current output for '+name)
        state['outputs'].update(fresh)
        item.update(files=sorted(fresh),status='SKIPPED' if skipped else 'COMPLETED',
                    finding='Archive unavailable' if skipped else finding(name))
        for phase in item['phases']:
            state['phases'][phase]['status']={'03':'BLOCKED · SEC','04':'PROVISIONAL','05':'AUDIT ONLY',
              '09':'BLOCKED · HUMAN','13':'BLOCKED · DATA','15':'PROXY ONLY','17':'ARCHIVE ONLY'}.get(phase,'COMPLETED')
        if name in ('10_validate','03_verification','09_measurement','pilot_review'):
            x=json.loads(Path('output/audit/10_validated.json').read_text())
            for phase,field in [('03','notice_accession'),('04','statutory_deadline'),('09','blind_id')]:
                if x['fields'][field]:
                    state['phases'][phase]['status']='REVIEWED SUBSET'
            if json.loads(Path('output/audit/financial/summary.json').read_text()).get('matched_events'):
                state['phases']['05']['status']='DATED SUBSET'
        if name=='13_risks' and json.loads(Path('output/audit/13_survival.json').read_text())['eligible']:
            state['phases']['13']['status']='EXPLORATORY'
        if name=='17_verified_market':
            state['phases']['17']['status']=json.loads(Path(primary).read_text())['status']
        if name in ('03_verification','pilot_review') and not json.loads(Path('output/audit/verification/summary.json').read_text())['verified_notices']:
            state['phases']['03']['status']='BLOCKED_DATA_REQUIRED'
        if name.startswith('00') and (skipped or item['finding'].startswith('blocked:')):
            state['archive_incomplete']=True
        if state.get('archive_incomplete'):
            state['phases']['00']['status']='PARTIAL'
        checkpoint()
    from src.utils.core import verify_inputs
    check(state['supporting_inputs']==supporting_inputs(),'Evidence changed during execution')
    final_code=code()
    if EVIDENCE_ONLY:
        for step in cache.DEPENDENCIES:
            check(cache.fingerprint(step,state)==cache.fingerprint(step,dict(state,code=final_code)),'Evidence parser changed')
    else:
        check(state['code']==final_code,'Code changed during execution')
    check(state['inputs']==verify_inputs(),'Inputs changed during execution')
    check(all(sha(k)==v for k,v in state['outputs'].items()),'Artifact changed during execution')
    state['state']='EVIDENCE_PREFLIGHT_ONLY' if EVIDENCE_ONLY else 'SUCCESS_WITH_RESEARCH_BLOCKS'


def validation():
    headline=f"# Validation report\n\nRun {RUN} UTC — {state['state']}\n\n"
    if state['state']=='EVIDENCE_PREFLIGHT_ONLY':
        message='Parsing checkpoint only. No research outputs certified. Run the full pipeline.'
    elif state['state']=='FAILED':
        message=f"Execution stopped. {state.get('error')} See {state['logs']}/failure.log. Treat all run outputs as incomplete."
    else:
        import pandas as pd
        counters=state['tests']
        checks=json.loads(Path('output/audit/19_checks.json').read_text())
        report=ET.parse(LOG/'junit.xml')
        counts={}
        for case in report.iter('testcase'):
            suite=case.get('classname','test').split('.')[-1]
            counts[suite]=counts.get(suite,0)+1
        tracker=pd.read_csv('docs/RESEARCH_AUDIT_TRACKER.csv')
        message=f"""## Software and environment

{counters['passed']} passed, {counters['failures']} failed, {counters['errors']} errors and {counters['skipped']} skipped. Unit tests use synthetic records. See [test log](../{state['logs']}/tests.log) for library warnings and [JUnit XML](../{state['logs']}/junit.xml) for individual cases. The earlier financial join failed on second versus nanosecond timestamps. It now normalizes precision before requiring strictly earlier, same-firm records.

{pd.Series(counts,name='cases').rename_axis('suite').reset_index().to_markdown(index=False)}

{state['python']} on {state['platform']} ({state['architecture']}). NumPy {state['numpy']} and pandas {state['pandas']} loaded. The groupby smoke test passed. pip check returned {state['pip_check']}

## Empirical integrity gates

* Source hashes matched before and after execution. An independent CSV reader compared every selected field, with a second comparison at freeze. Duplicate records remain flagged.
* The frozen dataset has {checks['dictionary_fields']} registered fields. Both joins preserved exactly one result per source ID. Annual totals, delay buckets, eligibility and market linkage reconcile to the same cohort.
* Verified {checks['regression_rows']} estimable contrasts across {checks['specifications']} specifications against sample IDs, Student t probabilities, confidence bounds, stars and Holm corrections. Within-estimator coefficients and corrected covariance agree with an explicit dummy regression on an unbalanced test panel.
* Checked {checks['prediction_models']} registered models against the dataset fingerprint and mature label dates. The main test contains {checks['held_out']} matched prediction IDs. Historical models are separate.
* Reviewed inputs remain separate from the provisional freeze. See [linkage](../output/audit/linkage/summary.json), [deadline cases](../output/audit/deadlines/summary.json), [financial vintages](../output/audit/financial/summary.json), [coding](../output/audit/pilot/summary.json) and [evidence coverage](../output/audit/10_validated.json).
* All newly written result hashes were rechecked. Code fingerprint is {state['code_sha256']}. [Manifest](../output/manifest.json) includes output hashes and dependency versions. The historical source inventory contains the original file hashes.

## Audit dispositions

{tracker.status.value_counts().rename_axis('status').reset_index(name='issues').to_markdown(index=False)}

These are computational checks on the specified extract. Independent event, legal, return, availability and human-validation requirements remain open. See [missing evidence](MISSING_DATA_REPORT.md). No blocked inference was treated as a passed scientific result.
"""
    atomic(ROOT/'docs/VALIDATION_REPORT.md',headline+message)
    state['outputs']['docs/VALIDATION_REPORT.md']=sha('docs/VALIDATION_REPORT.md')


if __name__=='__main__':
    LOG.mkdir(parents=True,exist_ok=False)
    for folder in ['data/interim','data/processed','output/audit','output/models','output/tables',
                   'output/figures','output/reports','output/historical','docs']:
        Path(folder).mkdir(exist_ok=True,parents=True)
    try:
        execute()
    except BaseException as exc:
        state.update(state='FAILED',error=str(exc))
        if state['steps'] and state['steps'][-1]['status']=='RUNNING':
            state['steps'][-1]['status']='FAILED'
        for phase in state['phases'].values():
            if phase['status']=='RUNNING':
                phase['status']='FAILED'
            elif phase['status']=='PENDING':
                phase['status']='SKIPPED'
        (LOG/'failure.log').write_text(traceback.format_exc(),encoding='utf-8')
        raise
    finally:
        validation()
        checkpoint()
        print(state['state'],CURRENT)
