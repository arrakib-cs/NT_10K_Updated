"""Read the sealed pre-upgrade checkpoint. Verify the prior denominator and AUC from scratch."""
import csv, hashlib, io, json, xml.etree.ElementTree as ET
from collections import Counter
from itertools import product
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'output/checkpoints/pre_upgrade'

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def pair_auc(y,p):
    """Mann–Whitney probability of higher positive rank with half credit for ties."""
    if len(p)!=len(y) or set(y)!={0,1} or any(not 0<=v<=1 for v in p):
        raise ValueError('Invalid binary predictions')
    positive,negative=([x for i,x in zip(y,p) if i==k] for k in (1,0))
    return sum((a>b)+.5*(a==b) for a,b in product(positive,negative))/(len(positive)*len(negative))

def test_count(data):
    doc=ET.fromstring(data)
    return Counter('failed' if c.find('failure') is not None else 'error' if c.find('error') is not None
                   else 'skipped' if c.find('skipped') is not None else 'passed' for c in doc.iter('testcase'))

def run():
    base=json.loads((FOLDER/'baseline.json').read_text())
    snap=FOLDER/'private_snapshot.zip'
    if sha(snap)!=base['snapshot_sha256']: raise ValueError('Baseline changed')
    with ZipFile(snap) as z:
        for k in z.namelist():
            with z.open(k) as handle:
                if hashlib.file_digest(handle,'sha256').hexdigest()!=base['hashes'][k]:
                    raise ValueError('Snapshot member changed '+k)
        def read(p):
            with z.open(p) as f:
                return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')))
        old=json.loads(z.read('output/manifest.json'))
        prior=test_count(z.read(old['logs']+'/junit.xml'))
        pred=[r for r in read('output/tables/benchmarks/predictions.csv') if r['period']=='main']
        auc=pair_auc([int(float(r['provisional_over_15'])) for r in pred],[float(r['Ridge_HSN_text']) for r in pred])
        ledger=Counter(r['historical_status'] for r in read('output/historical/historical_disposition.csv'))
        annual={(r['cik'],r['accession']) for r in read('output/audit/sec/universe.csv') if r['form']=='NT 10-K'}
        issues=read('docs/RESEARCH_AUDIT_TRACKER.csv')
        if len(issues)!=56 or len(set(i['issue_id'] for i in issues))!=56: raise ValueError('Issue coverage')
    with (ROOT/'data/raw/merged_in_.csv').open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        forms=Counter(r['FORM_FKEY'].strip().upper() for r in reader)
    retest=test_count((FOLDER/'retest.xml').read_bytes())
    if (ledger!=base['historical'] or len(annual)!=base['sec_keys'] or
        prior['passed']!=base['passed'] or abs(auc-base['auc'])>1e-14 or
        forms['NT 10-K']!=base['annual'] or sum(forms.values())!=base['source'] or
        len(reader.fieldnames)!=base['fields'] or any(sha(ROOT/k)!=h for k,h in old['inputs'].items())):
        raise ValueError('Baseline reconciliation failed')
    public={k:v for k,v in base.items() if k!='hashes'}
    public.update(retrospective_junit=prior,retest=retest,inventory_sha256=sha(FOLDER/'baseline.json'),
                  inventory_scope='Private ledger includes input, code, config and derived artifacts. Excludes caches and environments.',
                  forms=forms,core_inputs=old['inputs'],previous_manifest_sha256=base['hashes']['output/manifest.json'],
                  predictions_sha256=base['hashes']['output/tables/benchmarks/predictions.csv'],
                  retest_sha256=sha(FOLDER/'retest.xml'))
    out=ROOT/'docs'
    (out/'baseline_inventory.json').write_text(json.dumps(public,indent=2)+'\n',encoding='utf-8')
    changed=base['mismatches']
    report=f"""# Baseline audit

Captured {base['utc']} before changes to research code. Previous master run `{base['manifest']}`. [Machine inventory](baseline_inventory.json) records checksums and discrepancies. The private read-only comparison set is in output/checkpoints/pre_upgrade. Rerun scripts/baseline_audit.py against that original checkpoint only. Its full baseline.json identifies every one of {base['files']} inventoried files by SHA-256. Source evidence was hashed in place. Code, reports and derived outputs were privately snapshotted and rehashed.

|Independent check|Observation|
|---|---|
|Original CSV|{sum(forms.values()):,} logical rows, {len(reader.fieldnames)} fields. All four pinned inputs match.|
|Normalized form|{forms['NT 10-K']:,} annual candidates from {base['firms']:,} firms. {forms['NT 10-Q']:,} quarterly rows stay outside analysis.|
|Historical ledger|{ledger['retained']:,} retained after {ledger['missing_text']} missing texts and {ledger['collapsed_firm_year']} collapsed rows. Apply those exclusions only in the historical replay.|
|Public index|{len(annual):,} distinct annual issuer-accession keys. These require separate adjudication.|
|Issue ledger|{len(issues)} separate dispositions. {base['issues']['FIXED_AND_VERIFIED']} narrow fixes verified.|
|Software|Prior JUnit recorded {prior['passed']} passes. Executing the expanded pre-edit test tree returned {retest['passed']} passes, {retest['failed']} failures and {retest['error']} errors. The two trees differ.|
|Exploratory forecast|Ridge_HSN_text scored {auc:.7f} AUC by all positive-negative pairs on {len(pred)} historical test notices, {base['positive']} positive. The later benchmark export was outside the old manifest. The original phase 14 comparison did not include that model.|

The manifest was stale. Among {base['compared']['code']} previously tracked code and configuration entries, {len(changed['code'])} changed. Of {base['compared']['outputs']} previously listed outputs, {len(changed['outputs'])} failed hash comparison. Those ten all belong to the SEC stage. Additional files absent from the old manifest cannot be certified by that run. The later retrieval ledger includes 28 support indexes and a locally revalidated notice after an envelope parsing failure. Rebuild from selected receipts and locked bulk archives before using any new evidence.

AUC describes ranking on a previously inspected, selected cohort using the supplied deadline proxy. It cannot substantiate disclosure trust or an out-of-time legal compliance claim. No untouched cohort was opened.

Private snapshot SHA-256 `{base['snapshot_sha256']}`.
"""
    (out/'BASELINE_AUDIT.md').write_text(report,encoding='utf-8')
    print('Checked baseline',len(pred),auc,prior,retest)

if __name__=='__main__':run()

