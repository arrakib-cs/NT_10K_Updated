from .core import *
from .verify import verify
from audit_tools.build_independent import check_body
from submission.office import normalize
import shutil,io,re
def h(x):return hashlib.sha256(x).hexdigest()
def run():
    from .triage import run as prepare
    prepare()
    from .crosscheck import run as recalculate
    recalculate()
    shutil.copyfile(F/'src/protocol.md',dirs[16]/'protocol.md')
    shutil.copyfile(ROOT/'output/final/exhibits/archive_rules.csv',dirs[17]/'archive_rules.csv')
    shutil.copyfile(ROOT/'requirements.txt',dirs[16]/'requirements.txt')
    for k in ['ADVERSARIAL_TEST_RESULTS','I5','C4_transition','link_sensitivity','applicability','robustness','SEC_language','commitments']:
        require(read(dirs[8]/(k+'.csv')).equals(read(PRIOR.parent/'results'/(k+'.csv'))),'inherited table '+k)
    require(len(tab('tests',17))==400 and len(tab('models',10))==500 and len(tab('pairs',12))==3620,'record counts')
    require(tab('workbook_checks',17).workbook.nunique()==len(list(dirs[13].glob('*.xlsx')))==22,'workbooks')
    for r in tab('documents',17).itertuples():require(digest(next(F.glob('*/'+r.file)))==r.sha256,'word hash')
    for r in tab('figures',17).itertuples():
        for ext in ('png','svg'):require(digest(dirs[14]/(r.figure+'.'+ext))==getattr(r,ext),'figure hash')
    for r in tab('inputs',16).itertuples():require(digest(ROOT/r.file)==r.sha256,'original changed')
    files=[]
    for p in [*sorted(V.glob('*.csv')),*sorted(V.glob('*.parquet')),*sorted((V/'review').glob('*/*.zip')),PRIOR/'spans.csv',PRIOR/'commitment_audit.csv']:
        if p.name=='local_manifest.csv':continue
        files.append(dict(file=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=digest(p)))
    put(files,'local_manifest',0)
    more=[]
    dictionaries={'Historical_Timeliness_Evidence':'Earlier NT candidates per origin. earlier is the prior source key. A blank maturity hides information unavailable at origin. Success, weight and discount require used=true.',
        'Final_Model_Predictions':'Each ID and model is unique. y is provisional exceedance, p is its forecast. fold 3 is the inspected evaluation. mature is the supplied original filing date.',
        'Corrected_Outcome_Labels':'C and D denote provisional success and failure. E means insufficient support. Signed outcomes, observation ends and applicable legal deadlines are absent.',
        'Trust_Score_Components':'Retrospective ranges only. T3 and posterior endpoints use the development prior. TS_A through G are defined in the methodology.',
        'Feature_Availability_Ledger':'Source and use at notice origin. Retrospective and unverified fields require exclusion.',
        'Final_Analysis_Dataset':'All original annual observations in chronological order. Key identifiers are strings. This dataset contains private text.'}
    definitions=tab('Dictionary',16).drop_duplicates('variable').set_index('variable').definition.to_dict()
    definitions.update({'earlier':'source key of an earlier annual notice','origin':'current notice date','period':'earlier fiscal period','prior_notice':'earlier notice date','mature_on':'observable prior outcome date if earlier','unique_mature':'prior unique and mature date check','used':'passes historical screens','success':'prior conditional end met','weight':'T4 exponential decay','discount':'T5 discount','model':'scope.learner.representation.configuration','fold':'zero-based chronological window','y':'provisional exceedance indicator','p':'forecast probability','mature':'supplied original date'})
    for name,info in dictionaries.items():
        for c in pd.read_csv(V/(name+'.csv'),nrows=0):more.append(dict(dataset=name,field=c,meaning=definitions.get(c,c.replace('_',' ')),scope=info))
    put(more,'data_dictionary',16)
    note(16,'Evidence_guide.md',"""# Scope and source notes

The body of evidence concerns extension risk among supplied annual notices only. The main outcome is a calendar scenario. Retain the 1,599 insufficient cases in the inventory. The screened subset has 4,391 provisional successes and 1,470 provisional failures. The absence of a signed determination rules out a verified-only fit. A provisional success does not establish that the issuer lawfully qualified for an extension.

## Rules and collection

Consult the [SEC staff interpretations](https://www.sec.gov/rules-regulations/staff-guidance/corporation-finance-interpretations/exchange-act-rules) at 135.03 and 135.04 for business-day treatment. Read the [2002 schedule](https://www.sec.gov/files/rules/final/33-8128.htm), the [2004 postponement](https://www.sec.gov/files/rules/final/33-8507.htm), the [2005 revisions](https://www.sec.gov/rules-regulations/2005/12/revisions-accelerated-filer-definition-accelerated-deadlines-filing-periodic-reports) and [2020 relief notice](https://www.sec.gov/newsroom/press-releases/2020-53) together. Apply [Rule 12b-25](https://www.law.cornell.edu/cfr/text/17/240.12b-25) only with evidence of historical applicability and eligibility. The relief window is an exclusion screen. Investigate other relief individually.

The 385-case probability collection supplied 847 byte-checked objects. One annual amendment remains quarantined. The linked source panel had 36 mechanical pairs. For a supplemental diagnostic rank previously unpaired aligned evaluation metadata leads by a seeded source-key hash, take one per issuer and the first six. No realized delay determines rank. The 12 retrieved headers align on period, accession, form, date and CIK. Five cover classifications remain ambiguous. This targeted review is separate from probability estimates. The evidence link table records where new evidence is available without changing a label. Signed identity, acceptance and historical status remain outstanding.

The collector uses [SEC developer guidance](https://www.sec.gov/about/developer-resources), cached content hashes, no redirects, one serial request at a time, at least 1.1 seconds between new requests, a 16-attempt cap per invocation and restricted transient retries. It stops on access restrictions. The first sandboxed request was blocked. The approved retry succeeded. The original receipts and downloads remain local. No further large collection is scheduled.

## Measurement and reproducibility

The 08 tables for adversarial cases, I5, prior matching, commitment statements, C4 changes and applicability are checked copies of P1 evidence. New primary diagnostics are rebuilt from individual flags and offsets. The span and management evidence ledgers remain in output/submission/private. The 25 synthetic language cases test software only. Use 09 for the blank-form design and the coordinator instructions in the local private folder. Treat individual humans as the sole source of independent labels.

The manuscript gives the scientific scope. Decimal display is rounded. The machine-readable tables retain full precision. Zero predictions at the default threshold result in a zero precision convention in the model-level export and an undefined blank in the decision table. Prefer average precision for constant classifiers. The 500 rows correspond to 344 distinct prediction fingerprints and include repeated baseline and singleton representations. Independent tie-group integration checks both PR area and AP. Classification counts, MCC, balanced accuracy, F1, budget yields and sensitivity are checked again at both thresholds where applicable. They are not independent discoveries. Selection uses three equal-weight development windows. Nested validation uses only earlier windows. Classifier thresholds maximize the sum of sensitivity and specificity in development. Each comparison uses identical training and evaluation fingerprints. Available-case models have different denominators. Never compare their levels as paired improvements.

The training-scaled full V2 restores its binary language components. T_V2 uses only the nominal historical proxy in the new language framework. current_common is the current model restricted to the full-V2 intersection. B5T controls for the historical rate itself. T_1, T_3 and T_5 are window labels, distinct from the historical estimators T1, T3 and T5. Calibration bins group ascending predictions without splitting ties. Tests under 17 include historical suites executed again. Earlier release tallies appear separately in previous_proof. Word previews use a Windows Times layout approximation. Native Word pagination is unverified.

## Development incidents

The cold-start prototype attempted to prepare unused empty historical controls. It now fits only available base fields in that branch. An independent Newton prototype failed and differed slightly from the original tolerance. The final joint resampling uses the original logistic solver and reproduces the no-resample point. The audit also stopped after a learner cache reload rounded XGBoost probabilities. Restoring the native float32 values before conversion to double precision removed the discrepancy without changing test tolerances. The initial test discovery conflicted with the upstream src namespace. A package marker fixed the collision. The final suite records dependency deprecation warnings separately from failures. The supplemental pilot design and its rare-case prevalence screens are provisional. Do not treat a completed software test as evidence of valid human ratings.
""")
    note(0,'COORDINATOR.md',"""Keep this directory private. Preserve the original pilot and return files. Send nothing automatically. Distribute only the assigned pilot ZIP to each authorized independent reviewer. Collect declarations separately. After checking all three signed declarations, put the independent A.csv, B.csv and C.csv sheets in review/pilot/returns. Use the locked interpreter with -B -m NT10K_FINAL_SCIENTIFIC_VALIDATION.src.review_returns --independence-checked to generate private disagreements. Add resolution.csv after adjudication and rerun for adjudicated comparisons. An input hash protects each completed set. Independent C ratings precede disclosure of disagreements. Retain exact notes on adjudicated differences. Confirm reviewer identity and independence manually before computing any statistic. Do not run a legacy release writer over certified results.

Before fielding the reserved sample use pilot prevalence, missingness, group size, sampling weights and multiplicity to recalculate precision and obtain a signed design. For the representative study use inverse-probability weights and resample connected groups. The simple pilot comparator is insufficient for that analysis. Keep the rare supplement separate. Validate signed legal obligations and dated public vintages separately. No ratings or new data files can automatically unlock the analytic gates.""")
    guide="""# NT 10-K | historical scientific validation

Start with 01 and the manuscript in 15. The master workbook under 13 presents the principal results. Review 02 and 03 for provisional endpoints, 10–12 for prediction and inference, 16 for the evidence guide and 17 for verification. Every evaluation cohort was previously inspected. No legal, independent human or prospective validation is claimed.

For public verification extract verify.py, then run Python with verify.py and the ZIP path. It uses standard-library checks on inventories, nested Office files, grouped loss, Brier and concordance sums, paired differences and test evidence. It cannot authenticate raw data or reconstruct cluster membership. INVENTORY.csv covers all payload files before the inventory. SHA256.json covers the inventory and payload.

For full local reproduction use the authorized project root with the original six releases, processed data, prior private ledgers, source, S1 and SEC caches, locked 64-bit Python 3.12 environment and local PyArrow 18.1.0 dependency as recorded by professor/parquet.lock. Run .\\run_final_scientific_validation.ps1 from that root. The independent audit contains the source overlay under source. Use only an authorized copy of the project. Keep restricted rows and reviewer materials local. Stage hashes permit resumption. The -Rebuild option reruns analytical stages with verified learner checkpoints. Remove no raw files. A live request requires the runtime SEC contact variable only if a planned object is absent. The application does not authorize any larger collection.

The local private directory contains the CSV and Parquet panel, historical support, component values, labels, feature availability, prediction ledger, case evidence links and three independent reader kits for each sample. The audit archive excludes the individual observations. No email was sent.
"""
    note(18,'START_HERE.md',guide)
    members={'START_HERE.md':(guide+'\n').encode(),'verify.py':(F/'src/verify.py').read_bytes()}
    for folder in dirs[1:]:
        for f in folder.iterdir():
            if f.suffix not in ['.csv','.md','.docx','.xlsx','.png','.svg','.txt'] or f.name in ['START_HERE.md','Draft_email.md']:continue
            members[f.relative_to(F).as_posix()]=f.read_bytes()
    counter=[]
    for role in ('PROFESSOR_SUBMISSION','INDEPENDENT_AUDIT'):
        pool=members.copy()
        if role.startswith('INDEPENDENT'):
            with zipfile.ZipFile(ROOT/'NT10K_PROFESSOR_REQUESTED_ANALYSIS.zip') as z:
                for k in z.namelist():
                    if k.startswith('09_Reproducibility/source/'):pool[k.split('/',1)[1]]=z.read(k)
            for f in [F/'__init__.py',*(F/'src').glob('*.py'),F/'src/protocol.md',ROOT/'run_final_scientific_validation.ps1',ROOT/'requirements.txt']:
                pool['source/'+f.relative_to(ROOT).as_posix()]=f.read_bytes()
            for folder in ['src','study','phase_next','submission','professor','TRUST_SCORE_V2','tests','audit_tools']:
                for f in (ROOT/folder).rglob('*.py'):
                    if 'private' in f.parts or 'cache' in f.parts:continue
                    key='source/'+f.relative_to(ROOT).as_posix()
                    if key not in pool:pool[key]=f.read_bytes()
        check_body({k:b for k,b in pool.items() if not k.endswith(('.docx','.xlsx'))})
        for k,b in pool.items():
            if k.endswith(('.docx','.xlsx')):
                with zipfile.ZipFile(io.BytesIO(b)) as z:check_body({n:z.read(n) for n in z.namelist() if n.endswith('.xml')})
        inv=pd.DataFrame([dict(file=k,bytes=len(b),sha256=h(b)) for k,b in sorted(pool.items())])
        pool['INVENTORY.csv']=inv.to_csv(index=False,lineterminator='\n').encode()
        pool['SHA256.json']=json.dumps({k:h(v) for k,v in sorted(pool.items())},indent=2).encode()
        dest=ROOT/('NT10K_FINAL_SCIENTIFIC_'+role+'.zip');tmp=V/dest.name
        normalize(tmp,pool);verify(tmp)
        if dest.exists() and digest(dest)!=digest(tmp):
            old=V/'previous'/digest(dest);old.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(dest,old/dest.name);require(digest(dest)==digest(old/dest.name),'backup')
        shutil.copyfile(tmp,dest);result=verify(dest);print(result);counter.append(result)
        inv.to_csv(F/(role+'_inventory.csv'),index=False)
    save(counter,'Verified_packages',F)
if __name__=='__main__':run()
