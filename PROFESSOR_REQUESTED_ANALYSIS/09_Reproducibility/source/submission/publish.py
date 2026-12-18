from . import paper,checks,office,notes,verify
from .notes import *
from .run import check
from zipfile import ZipFile
from hashlib import sha256
from audit_tools.build_independent import check_body
from collections import Counter
import io,sys,importlib.metadata as meta
def prep():
    prior=ROOT/'NT10K_TrustScore_V2_Independent_Audit.zip'
    hist=V/'prior_aggregates'
    hist.mkdir(exist_ok=True)
    src={}
    with ZipFile(prior) as z:
        for k in z.namelist():
            if k.endswith(('.py','.ps1')) or k.startswith('config/') or k in ['requirements.txt','TRUST_SCORE_V2/config.json','study/freeze.json','phase_next/design.json','TRUST_SCORE_V2/docs/TRUST_SCORE_V2_CODEBOOK.md']:
                src[k]=z.read(k)
            elif k.startswith('TRUST_SCORE_V2/results/') and k.endswith(('.csv','.json')):
                (hist/Path(k).name).write_bytes(z.read(k))
    for f in [*CODE.glob('*.py'),LOCK,CODE/'replay.json',ROOT/'run_submission.ps1']:
        src[f.relative_to(ROOT).as_posix()]=f.read_bytes()
    for k,v in src.items():
        p=R/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
    for k in ['sample_flow','amendments','document_flow','roa','vintages','prior_review','lead_checks','benchmark','paired','asof','regulatory','group_proof']:
        shutil.copyfile(S/'tables'/(k+'.csv'),hist/('S1_'+k+'.csv'))
    shutil.copyfile(N/'tables/finance_checks.csv',hist/'finance_checks.csv')
    checksums=[prior,ROOT/'NT10K_Independent_Audit.zip',EVENTS,LOCK,OLD/'private/ordinal.csv',S/'manifest.json',S/'private/lineage.json',S/'private/document_inspection.csv',S/'private/sample_panel.csv',S/'private/history_review_blank.csv',N/'private/links.csv',AUD/'verification/sec_candidates.csv',AUD/'17_links.csv',AUD/'pilot/coordinator.csv',ROOT/'data/reference/car_data.csv',ROOT/'output/historical/historical_disposition.csv',ROOT/'output/historical/table_cell_checks.csv',ROOT/'output/historical/manuscript.txt']
    extra=[P/(k+'.csv') for k in ['labels','predictions','signals','claims','commitment_audit','SEC_population','spans','held_scores']]
    store(V/'lineage.json',dict(python=sys.version.split()[0],seed=104729,packages={v.split('==')[0]:meta.version(v.split('==')[0]) for v in (ROOT/'requirements.txt').read_text().splitlines() if '==' in v},inputs={p.relative_to(ROOT).as_posix():digest(p) for p in checksums},private_outputs={p.name:digest(p) for p in extra},source={k:sha256(v).hexdigest() for k,v in src.items()},tests_xml_sha256=digest(P/'tests.xml')))
    write(V/'README.md',f"""# Verification evidence

The complete suite ran with the locked CPython interpreter. {len(get('tests'))} tests passed, including {get('tests').module.str.contains('submission').sum()} in the new module. No skips or failures. Matplotlib issued 14 dependency deprecation warnings in the submission run. Exact test names are listed in tests.csv. Synthetic tests do not authenticate external facts.

Recomputed.csv checks source-date arithmetic, the two key regression slopes and cluster errors, all matched prediction AUCs, squared and logarithmic loss, and 145 differences. Public grouped proofs cover all 41 model rows. A tied predictive rank counts half. Add each bin's within-bin wins to its positives times all earlier negatives. Divide the total by positives times negatives. Divide the two loss sums by total observations. These grouped summaries do not reconstruct issuer bootstrap paths or reveal case identities.

The local replay comparison in reproducibility/submission/replay.json covers 39 common research CSVs. Thirty-five were byte-identical including the 165 matched metric estimates and intervals. Four differed at byte level (development, ML, ML_pairs and proof). All development choices were unchanged. The largest detected validation loss difference was 1.12e-16 or smaller. All paired point differences follow from the unchanged matched metrics. No claim of byte identity is made for the detailed paired intervals or grouped proof.

The installed Word automation job stalled during export. Document XML and embedded figure packages were parsed and a separate local font-based page preview was inspected. Exact Microsoft Word pagination was not confirmed. Workbooks were reopened and compared against all source data cells. Word counts use whitespace tokens in the document body, excluding the automatic footer. Prose excludes headings, captions, tables and bibliography. Prior aggregates preserve earlier evidence and may have different populations. Never add old test totals to the present suite. Independent checks require the archive verifier and, for private record validation, the authorized inputs.
""")
def build():
    prep()
    rootfiles={p.relative_to(DEST).as_posix():p.read_bytes() for p in sorted(DEST.rglob('*')) if p.is_file() and not p.name.startswith('~') and p.name not in ['PACKAGE_SHA256.json','CONTENTS.csv']}
    require(all(not 'private/' in k and Path(k).suffix in {'.csv','.json','.md','.docx','.xlsx','.py','.ps1','.txt','.png'} for k in rootfiles),'extension or location')
    plain={k:b for k,b in rootfiles.items() if not k.endswith(('.docx','.xlsx'))}
    check_body(plain)
    for k,b in rootfiles.items():
        if k.endswith(('.docx','.xlsx')):
            with ZipFile(io.BytesIO(b)) as z:
                check_body({x:z.read(x) for x in z.namelist() if x.endswith(('.xml','.rels'))})
    for i in range(1,17):require(any(k.startswith('%02d_'%i) for k in rootfiles),'deliverable '+str(i))
    for base in ['NT10K_FINAL_PROFESSOR_SUBMISSION','NT10K_TrustScore_V2_Correction_Independent_Audit']:
        body=dict(rootfiles)
        if 'Correction' in base:
            body['READ_FIRST.md']=b'# Independent correction audit\n\nBegin with TRUST_SCORE_CORRECTION_REPORT in section 10 and the issue ledger in section 15. The human codebook is in section 14. P1 is provisional. See section 13 for independent archive checks.\n'
        index=pd.DataFrame([dict(path=k,bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in sorted(body.items())]).to_csv(index=False,lineterminator='\n').encode()
        body['CONTENTS.csv']=index
        body['PACKAGE_SHA256.json']=(json.dumps({k:sha256(v).hexdigest() for k,v in body.items()},indent=2,sort_keys=True)+'\n').encode()
        if 'PROFESSOR' in base:
            for k in ['CONTENTS.csv','PACKAGE_SHA256.json']:(DEST/k).write_bytes(body[k])
        temp=P/(base+'.zip')
        office.normalize(temp,body)
        res=verify.verify(temp)
        target=ROOT/temp.name
        shutil.copyfile(temp,target)
        require(res==verify.verify(target),'copy')
        (ROOT/(base+'.files.csv')).write_bytes(index)
        write(ROOT/(base+'.sha256'),res['sha256']+'  '+target.name)
        print(res)
    require(digest(ROOT/'NT10K_TrustScore_V2_Independent_Audit.zip')==json.loads(LOCK.read_text())['prior'],'old changed')
def run():
    check()
    from . import support
    checks.run()
    support.run()
    notes.reports()
    office.charts();office.sheets();paper.run()
    build()
if __name__=='__main__':run()

