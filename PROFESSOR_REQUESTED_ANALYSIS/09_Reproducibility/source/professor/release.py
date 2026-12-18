from .panel import *
from . import verify
from submission.office import normalize
from audit_tools.build_independent import check_body
import hashlib,io,shutil,zipfile,platform,re
def h(b):return hashlib.sha256(b).hexdigest()
def copy_files():
    aggregate=AU/'aggregate';aggregate.mkdir(exist_ok=True)
    for f in R.glob('*.csv'):shutil.copyfile(f,aggregate/f.name)
    shutil.copyfile(R/'status.csv',AU/'Validation_Status.csv')
    src=REP/'source'
    prior=ROOT/'FINAL_PROFESSOR_SUBMISSION'
    with zipfile.ZipFile(ROOT/'NT10K_FINAL_PROFESSOR_SUBMISSION.zip') as z:
        for k in z.namelist():
            if not k.startswith('reproducibility/'):continue
            name=k.split('/',1)[1]
            if not (name.endswith(('.py','.json','.ps1','.txt')) or name.endswith('CODEBOOK.md')):continue
            path=src/name
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(z.read(k))
    for f in [*CODE.glob('*.py'),CODE/'design.json',CODE/'parquet.lock',ROOT/'run_professor_request.ps1']:
        path=src/f.relative_to(ROOT)
        path.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(f,path)
    for name in ['Variable_Definitions.csv','Corrected_Label_Audit.csv','Trust_Score_Version_Comparison.csv']:
        f=next(prior.glob('*_'+name));shutil.copyfile(f,AU/('P1_'+name))
    for k in ['label_errors','label_transitions','inference_documents','financial_audit','SEC_coverage','INDICATOR_OWNERSHIP_MATRIX']:
        shutil.copyfile(PRIOR.parent/'results'/(k+'.csv'),AU/('P1_'+k+'.csv'))
    ledger=read(prior/'15_Test_and_Verification_Evidence/UPDATED_SCIENTIFIC_AUDIT.csv')
    ledger['professor_request']='Inherited status retained within original scope. See Validation_Status.csv for current constraints.'
    require(len(ledger)==74,'ledger')
    save(ledger,'Issue_Ledger',AU)
    write(REP/'Execution_Instructions.md',r"""# Reproduce the professor request

Start in the authorized project root with the locked 64-bit CPython 3.12 environment, prior releases and manifest-checked local data intact. Run one command in PowerShell.

~~~powershell
.\run_professor_request.ps1
~~~

This is a downstream extension of the existing pipeline. The runner reads the frozen events and P1 outputs. Replacing upstream releases would invalidate their hashes. Keep existing data, sample evidence, test inputs and predecessor ZIPs in place. The archived source directory mirrors relative paths for use in a separate authorized copy. The wrapper uses the project interpreter and a hash-pinned Windows PyArrow 18.1.0 wheel installed only into output/professor/deps. It uses the local wheel first. No change to the base installation is needed.

The runner validates the predecessor, replays stored predictions, executes the complete tests, reconstructs all panels and folds, estimates the models and uncertainty, regenerates exhibits and performs independent checks. Exact floating-point precision can vary by platform. The local design file locks the comparison rules. The historical outcomes were previously inspected. This is not a prospective registration.

The private dataset folder contains 7,460 keyed observations and issuer histories. Keep it local. Final_Analysis_Dataset.csv and the Parquet counterpart contain retrospective scores. Use the recomputed per-fold scores for validation. Held-out training-scaled values, individual predictions and the test log are in output/professor/private. All instructions presume authorized source access.

The two public ZIPs exclude private rows. For an independent verification, extract the verifier from 09_Reproducibility/source/professor/verify.py and run it with Python and the ZIP path as its only argument. It requires only the standard library. It checks CRC, path safety, hashes, identical cohort signatures, binned prediction proofs and paired differences. It cannot authenticate the original data or reconstruct issuer draws without authorized rows.

## Interpretation and references

Tables 1–5 describe the sample and measurements. Tables 6–16 distinguish model inputs and performance. Tables 17–18 give associations. The full precision numeric sources are in 10_Audit/aggregate. A and B mean composite and separate inputs. Baseline indicators and derived controls are in models.py. Standard scaling of predictors is separate from the two MinMax operations. The outcomes are conditional date scenarios.

- [SEC Exchange Act Rules, questions 135.03 and 135.04](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/exchange-act-rules)
- [SEC historical acceleration schedule](https://www.sec.gov/files/rules/final/33-8128.htm)
- [SEC accelerated filer revisions](https://www.sec.gov/rules-regulations/2005/12/revisions-accelerated-filer-definition-accelerated-deadlines-filing-periodic-reports)
- [SEC 2020 relief announcement](https://www.sec.gov/newsroom/press-releases/2020-53)

Do not infer legal deadlines from these links without applicable period-specific review.
""")
    write(DATA/'README.md',"""# Restricted project rows

The local directory includes the complete CSV and Parquet, issuer differences, component panel and two paired comparisons. Both shareable archives omit observation-level and issuer-level files. The dictionary and aggregate coverage statistics describe the omitted content. Use text types for source, issuer and accession keys. Empty legal and voluntary outcomes remain unknown. M0 has no numeric score. See the audit aggregates for fitted bounds and group-level results.
""")
    write(AU/'Final_Audit_Report.md',"""# Professor request | Final evidence review

The new analysis preserves the prior release, annual-only scope and equal weights. All 56 original issues and earlier supplements retain their scope. See Issue_Ledger.csv and Validation_Status.csv. No software check changes an unresolved legal, financial or human judgment.

## Reconciliation

The label audit found no usable independent corrected_labels.csv. The private input ledger preserves the original dates, nominal and rolled labels, candidate accessions and empty legal fields. The archived 7,393 rows produce 3,585 nominal and 2,371 rolled positives. The proposed 1,647 and 334 counts remain unsupported. All 847 SEC inspection records are represented through the frozen sample ledger, evidence hashes and role summaries. A checked hash proves file continuity only.

There are 46 rows sharing a firm and period and 59 sharing a firm and original date. Preserve all unique source rows. Exclude ambiguous earlier opportunities at each origin. Do not use a later duplicate to retrospectively suppress an earlier input. A count of one in the vendor data coexists with visible previous annual notices on 791 matched cases. The stored penalty is retained for retrospective checks. The new reconstruction agrees with P1 on every matched observation.

## Reproduction and diagnostics

The archive replay recomputes performance from 505 stored prediction series. It includes the eight early random-split vectors, older structured, textual, nonlinear, ensemble and multi-component experiments and subsequent matched releases. Model settings remain in the frozen sources. The original full-sample transformations, timing, external raw inputs and earlier paths prevent treating these checks as independent fresh historical fits. The newly executed matched models use a different protocol and are separately labeled. Original market, PCA, alternate scoring and other prior conclusions are preserved in their releases. This analysis does not reopen them.

There are 377 final forecast rows plus 18 calibration, stack and average sensitivities. Each has three validation rows. Algorithm aliases and identical single-input representations repeat intentionally. They are not independent discoveries. The 240 matched factorial rows cover 15 learners, two experimental families and all eight inputs. Each of the 30 families has all 12 directed edges. Global and family adjustments are supplied. Inference draws condition on the fitted forecasts and clocks. The across-edge summaries average four differences per component without claiming causal importance.

For each ascending proof bin, multiply positives by the total prior negatives and add the within-bin concordance count with half credit for ties. Divide by positive-negative pairs. Divide the loss and squared-error sums by total notices. Counts are grouped with a minimum of 20 observations per bin. No individual forecast or company history is distributed.

All 378 tests passed with 14 dependency deprecation warnings. The private direct recalculations cover historical denominators, timing, arithmetic, trained ranges, paired outcome arrays, rank AUC, log loss and Brier scores. The workbook validation file records reopened worksheets and checked cell counts. Word table cells match independently read exported tables. Font-based previews of the documents and the PDF source layout were inspected. Native Office pagination was not certified. Early build checks caught an alias mismatch, missing dictionary entries, a CSV text sentinel and crowded chart ticks. These were corrected before release. The Parquet wheel required a project-local download after the sandbox network attempt failed.

## Scientific gates

Signed historical eligibility, extraordinary relief, observation end, competing exits, verified commitments, dated financial controls and independent language ratings are missing. The existing blinded pilot still requires independent readers. This exercise uses previously examined cohorts and excludes unverified financial features. The primary score remains an exploratory conditional reliability measure. The data do not establish a causal effect or incremental predictive superiority.
""")
    inputs=[ROOT/'NT10K_FINAL_PROFESSOR_SUBMISSION.zip',ROOT/'NT10K_TrustScore_V2_Independent_Audit.zip',EVENTS,PRIOR/'labels.csv',PRIOR/'signals.csv',S/'private/document_inspection.csv',S/'manifest.json',AUD/'verification/sec_candidates.csv',CODE/'design.json',ROOT/'requirements.txt',CODE/'parquet.lock']
    for path in ['audit/extension/predictions','next/private/matched_predictions','study/private/expanded_predictions','tables/benchmarks/predictions','tables/ml/earlier_predictions','tables/ml/predictions','audit/primary/private_predictions','submission/private/predictions','historical/ml/heldout_predictions']:inputs.append(ROOT/('output/'+path+'.csv'))
    inputs.append(OLD/'private/forecasts.csv')
    store(REP/'Data_Manifest.json',dict(python=platform.python_version(),seed=SEED,inputs={p.relative_to(ROOT).as_posix():digest(p) for p in inputs},restricted_outputs={f.name:digest(f) for f in [*DATA.glob('*.csv'),*DATA.glob('*.parquet'),*P.glob('*.csv')]},release_status='historical provisional'))
    store(REP/'Result_Manifest.json',{p.name:digest(p) for p in R.glob('*.csv')})
def run():
    copy_files()
    allowed={'Data_Dictionary.csv','README.md'}
    def include(f):return f.parent!=DATA or f.name in allowed
    members={p.relative_to(D).as_posix():p.read_bytes() for p in sorted(D.rglob('*')) if p.is_file() and include(p) and p.name not in ('SHA256.json','File_Inventory.csv') and not p.name.startswith('~')}
    require(all(Path(k).suffix in {'.svg','.pdf','.png','.csv','.md','.json','.py','.ps1','.xlsx','.docx','.tex','.txt','.lock'} for k in members),'unexpected type')
    check_body({k:b for k,b in members.items() if not k.endswith(('.xlsx','.docx'))})
    for k,b in members.items():
        if k.endswith(('.xlsx','.docx')):
            with zipfile.ZipFile(io.BytesIO(b)) as obj:
                for x in obj.namelist():
                    if x.endswith(('.xml','.rels')):
                        q=obj.read(x)
                        require(not re.search(rb'(?i)[a-z]:[\\/]users[\\/]|[\w.+-]+@[\w-]+\.[\w.-]+|Bearer [\w.=-]{18,}',q),'sensitive office content')
    for full in [True,False]:
        body={k:b for k,b in members.items() if full or not k.endswith(('.xlsx','.png','.svg'))}
        key='NT10K_PROFESSOR_REQUESTED_ANALYSIS' if full else 'NT10K_PROFESSOR_INDEPENDENT_AUDIT'
        inv='10_Audit/File_Inventory.csv'
        body[inv]=pd.DataFrame([dict(path=k,bytes=len(b),sha256=h(b)) for k,b in body.items()]).to_csv(index=False,lineterminator='\n').encode()
        body['SHA256.json']=(json.dumps({k:h(v) for k,v in body.items()},indent=2,sort_keys=True)+'\n').encode()
        if full:
            (D/inv).write_bytes(body[inv]);(D/'SHA256.json').write_bytes(body['SHA256.json'])
        temp=P/(key+'.zip')
        normalize(temp,body)
        result=verify.verify(temp)
        archive=ROOT/temp.name;shutil.copyfile(temp,archive)
        require(verify.verify(archive)==result,'copy')
        write(ROOT/(key+'.sha256'),result['sha256']+'  '+archive.name)
        (ROOT/(key+'.files.csv')).write_bytes(body[inv])
        print(result)
if __name__=='__main__':run()

