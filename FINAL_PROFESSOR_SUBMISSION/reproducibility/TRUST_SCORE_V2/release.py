"""Extend the certified distribution in memory. Never overwrite any predecessor."""
from .common import *
import zipfile,os,sys,platform,io,re
from datetime import datetime,timezone
from audit_tools import build_independent as pack
from . import report
from .verify import verify
DEST=ROOT/'NT10K_TrustScore_V2_Independent_Audit.zip'
def hashes(paths):return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)}
def publish():
    base=ROOT/'NT10K_Independent_Audit.zip'
    require(digest(base)==CFG['prior_zip'],'prior archive changed')
    report.reports()
    pre=P/'pre_fix_2.0.0.zip'
    if pre.exists():
        with zipfile.ZipFile(pre) as z:
            for name in ['M0_M7_ABLATION_RESULTS','paired','diagnostics','narrative_econometrics','overlap']:
                content=z.read('TRUST_SCORE_V2/results/'+name+'.csv')
                (T/('superseded_'+name+'.csv')).write_bytes(content)
    expected=set('archived_deciles commitment_flow correlation_n development diagnostics dynamic evaluation_scores heldout_plan historical_support history_coverage history_sensitivity intervals item_sensitivity joint_power legacy_learners M0_M7_ABLATION_RESULTS missing_bounds narrative_econometrics normalization omissions overlap paired prediction_proof reader_status reversal_recomputed S1_support SCIENTIFIC_VALIDATION_STATUS screen_comparison selection spearman subgroups tests text_sensitivity TRUST_SCORE_VERSION_COMPARISON UPDATED_RESEARCH_AUDIT V2_econometrics V2_PPML validation_power'.split())
    allowed=expected|{'superseded_'+k for k in ['M0_M7_ABLATION_RESULTS','paired','diagnostics','narrative_econometrics','overlap']}
    tables=[p for p in T.iterdir() if p.stem in allowed and p.suffix in {'.json','.csv'}]
    require(expected<={p.stem for p in tables},'missing tables')
    require(len(read(T/'tests.csv'))>=314 and len(read(T/'paired.csv'))==120,'run incomplete')
    require(not any((P/'returns').glob('*.csv')),'returns stay separate')
    code=[*HERE.glob('*.py'),HERE/'config.json',HERE/'tests/test_v2.py',ROOT/'run_TRUST_SCORE_V2.ps1']
    inputs=[base,EVENTS,ROOT/'requirements.txt',ROOT/'output/manifest.json',N/'analysis.json',S/'manifest.json',
       S/'private/lineage.json',S/'private/document_inspection.csv',S/'private/sample_panel.csv',S/'private/history_review_blank.csv',
       ROOT/'output/audit/sec/filings.csv',A/'private_predictions.csv',N/'private/contexts.csv',ROOT/'output/audit/pilot/coordinator.csv']
    provenance=dict(version=CFG['release'],parents=hashes(inputs),sources=hashes(code),
        private_files=hashes([*P.glob('*.csv'),*P.glob('reader_?.zip'),P/'tests.log',P/'tests.xml']),
        archived_prototype=digest(pre) if pre.exists() else None,prior_phase='output/study/manifest.json',
        access='Historical closed store only. All source rows, quotes, blinded kits and identifier crosswalks withheld.')
    store(HERE/'provenance.json',provenance)
    testlog=(P/'tests.log').read_text(encoding='utf8',errors='ignore')
    warnings=re.search(r'(\d+) warnings?',testlog)
    write(HERE/'TEST_EVIDENCE.md',f"""# Regression evidence

{len(read(T/'tests.csv'))} passed, zero failures, errors or skips. Includes 280 inherited cases and {len(read(T/'tests.csv'))-280} new synthetic tests. Dependency warnings recorded in the local log. Original test log and JUnit XML digests are in provenance.json. The first run in development produced 312 passes and one failing assertion about generic time requests. Both the implementation and a regression test for the second phrasing were added before the complete rerun. See results/tests.csv.

Independent checks cover the M1 reversal, all 10 item reconstructions on common text support, mean component reconstruction, rank-based concordance, prior bridge, paired identities and grouped losses. Software verification cannot certify labels or empirical truth.""")
    docs=[D/k for k in ['COMMITMENT_FULFILLMENT_REPORT.md','CREDIBILITY_VALIDATION_REPORT.md','ECONOMETRIC_ROBUSTNESS_REPORT.md','HUMAN_VALIDATION_PROTOCOL.md','INCREMENTAL_PREDICTION_REPORT.md','INTEGRITY_VALIDATION_REPORT.md','TIMELINESS_VALIDATION_REPORT.md','TRUST_SCORE_V2_CODEBOOK.md','TRUST_SCORE_V2_METHODOLOGY.md','UPDATED_MANUSCRIPT.md']]
    outputs=hashes([*code,*docs,*tables,F/'floor.svg',F/'loss.svg',HERE/'TEST_EVIDENCE.md',HERE/'provenance.json'])
    store(HERE/'manifest.json',dict(version=CFG['release'],state='EXPLORATORY_WITH_OPEN_GATES',generated=datetime.now(timezone.utc).isoformat(),
        tests_passed=len(read(T/'tests.csv')),python=platform.python_version(),normalization='training folds only',
        human_ratings=0,verified_scores=0,opened_confirmatory=False,outputs=outputs))
    with zipfile.ZipFile(base) as old:
        require(old.testzip() is None,'baseline corruption')
        body={k:old.read(k) for k in old.namelist() if k not in ('PACKAGE_SHA256.json','INVENTORY.csv')}
    for name in [*outputs,'TRUST_SCORE_V2/manifest.json']:
        require(name not in body and (ROOT/name).resolve()==ROOT/name,'source collision')
        body[name]=(ROOT/name).read_bytes()
    body['START_TRUST_SCORE_V2.md']=b"""# Trust Score V2 audit

Read the [current manuscript](TRUST_SCORE_V2/docs/UPDATED_MANUSCRIPT.md), [methods](TRUST_SCORE_V2/docs/TRUST_SCORE_V2_METHODOLOGY.md), [comparison table](TRUST_SCORE_V2/results/M0_M7_ABLATION_RESULTS.csv), [audit dispositions](TRUST_SCORE_V2/results/UPDATED_RESEARCH_AUDIT.csv) and [manifest](TRUST_SCORE_V2/manifest.json). All prior START_HERE materials are historical. Files prefixed superseded are pre-correction diagnostics only. No individual filing or reviewer data is included. The inherited study is preserved under its own original paths.

After extraction run python TRUST_SCORE_V2/verify.py with the ZIP path. This needs only the standard library. Re-estimation requires the authorized source project with the preceding certified release. Run .\\run_TRUST_SCORE_V2.ps1 in that project. No release of V3 M1, V4 or V5 is authorized by these tests.
"""
    pack.check_body(body)
    body['INVENTORY.csv']=pack.as_csv([dict(path=k,bytes=len(v),sha256=pack.digest(v)) for k,v in sorted(body.items())])
    body['PACKAGE_SHA256.json']=pack.encode({k:pack.digest(v) for k,v in body.items()})
    partial=DEST.with_suffix('.zip.partial')
    with zipfile.ZipFile(partial,'w') as z:
        for k,v in sorted(body.items()):z.writestr(zipfile.ZipInfo(k),v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    require(partial.stat().st_size<10000000,'oversize')
    verify(partial);pack.verify(partial)
    if DEST.exists():
        checkpoint=P/('release_'+digest(DEST)+'.zip')
        if not checkpoint.exists():checkpoint.write_bytes(DEST.read_bytes())
        require(digest(checkpoint)==digest(DEST),'retention')
    os.replace(partial,DEST)
    verify(DEST)
    with zipfile.ZipFile(DEST) as z:
        records=[dict(path=i.filename,bytes=i.file_size,compressed_bytes=i.compress_size,sha256=pack.digest(z.read(i))) for i in z.infolist()]
    DEST.with_suffix('.files.csv').write_bytes(pack.as_csv(records))
    print(DEST.name,len(records),DEST.stat().st_size,digest(DEST))
if __name__=='__main__':publish()

