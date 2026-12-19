"""Package the corrected public copy and a source overlay, without refitting."""
from .common import *
from .verify import verify
from audit_tools.build_independent import check_body
from importlib.metadata import version
def local():
    hashes=[]
    for f in [UP/'private/metrics_raw.csv',*sorted((UP/'private/fits').glob('*-metrics.csv'))]:
        k=f.relative_to(UP)
        data=rows(f.read_bytes())
        fields=list(data[0]);fields.insert(fields.index('accuracy'),ACT)
        write(k,csvbytes([dict(row,**{ACT:'0.5'}) for row in data],fields))
        for old,r in zip(data,read(k),strict=True):
            require(r.pop(ACT)=='0.5' and old==r,'private metric drift')
        hashes.append(dict(file=k.as_posix(),upstream=digest(f),corrected=digest(OUT/k)))
    write('private/metrics_manifest.csv',csvbytes(hashes))
def run():
    pinned()
    local()
    instruction="""# Reporting-only release

Start with START_HERE.md. The corrected CSV fields and corresponding Excel headers distinguish the threshold used for classification from the threshold selected on development data. All source cutoffs were copied without optimization. No model, transformation, score, target, confidence interval or research conclusion was modified.

## Verification scope

The corrected public payload comes from the two checksummed submission archives. Files in source/NT10K_FINAL_SCIENTIFIC_VALIDATION are the unchanged historical research source. The additional reporting overlay is in source/NT10K_FINAL_SCIENTIFIC_VALIDATION_REPORTING_CORRECTION. Only the overlay implements this release. The public verifier is at the root of both archives.

The 400 entries in tests.csv and the upstream execution history document the original scientific phase. The current reporting checks are recorded separately in reporting_tests.csv. They compare the frozen data values, test the 1,000 policy rows using saved evaluation predictions, and check both tables and figures. Of 1,460 development rows, 1,354 have archived fold vectors. The remaining supplemental and stacking or calibration rows are checked against the original CSV data and confusion counts. The 505 historical replay rows also retain their original values and use the same 0.5 rule. No new threshold was selected. Public verification reconstructs threshold metrics from counts. Only the authorized local checks access the original predictions.

All 95 worksheets were reopened. The corrected copies contain 524,780 data cells. The changes are listed in threshold_worksheets.csv. For undefined precision, the original summary uses zero and the decision table uses a blank. Development thresholds retain their original precision in the CSVs. The two Word comparison tables and Figure 14 round only for display. Document previews approximate Word layout with local fonts.

## Reproduce

Use the locked 64-bit project interpreter at the original project root. Retain the two unmodified ZIPs at the root and the frozen release directory with its private predictions. Run the following reporting-only command in PowerShell.

    .\\.venv_nt10k\\Scripts\\python.exe -B -m NT10K_FINAL_SCIENTIFIC_VALIDATION_REPORTING_CORRECTION.reporting.run

For public checks extract verify.py and run Python with the script and either corrected ZIP path. The original research runner is unnecessary for this correction. Each manifest includes the inventory. The manifest itself is excluded from its own hash. Each inventory excludes the inventory and manifest. The outer ZIP hashes are recorded alongside the two corrected archives.

## Build notes

An initial XML encoding spelling prevented a workbook preview. The writer now emits explicit UTF-8. Initial reporting checks caught the Excel convention of omitting trailing blank cells and an incomplete threshold label in the interpretation note. The corrected checks pad only blank trailing positions, compare all original values, and require explicit terminology in the affected reports.
"""
    write(REP+'Reporting_instructions.md',instruction)
    write('verify.py',(OUT/'reporting/verify.py').read_bytes())
    write(AU+'reporting_inputs.csv',csvbytes([dict(archive=k,sha256=h,bytes=(ROOT/k).stat().st_size) for k,h in PINS.items()]))
    with zipfile.ZipFile(ROOT/PROF) as z:
        public={k:(OUT/k).read_bytes() for k in z.namelist() if k not in ['INVENTORY.csv','SHA256.json']}
        for k in [AU+'threshold_worksheets.csv',AU+'reporting_tests.csv',AU+'reporting_inputs.csv',REP+'Reporting_instructions.md']:
            public[k]=(OUT/k).read_bytes()
    with zipfile.ZipFile(ROOT/AUDIT) as z:
        source={k:z.read(k) for k in z.namelist() if k.startswith('source/')}
    for f in [OUT/'__init__.py',*sorted((OUT/'reporting').glob('*.py'))]:
        source['source/'+f.relative_to(ROOT).as_posix()]=f.read_bytes()
    for d in read(AU+'documents.csv'):
        require(sha(next(v for k,v in public.items() if k.endswith('/'+d['file'])))==d['sha256'],'report hash')
    for name,b in public.items():
        if name.endswith(('.xlsx','.docx')):
            check_body({k:v for k,v in parts(b).items() if k.endswith('.xml')})
    check_body({k:v for k,v in {**source,**public}.items() if not k.endswith(('.xlsx','.docx'))})
    write('local/reporting_outputs.csv',csvbytes([dict(file=k,bytes=len(b),sha256=sha(b)) for k,b in sorted(public.items())]))
    results=[]
    for role in PINS:
        body=public.copy()
        if role==AUDIT:body.update(source)
        index=csvbytes([dict(file=n,bytes=len(b),sha256=sha(b)) for n,b in sorted(body.items())])
        body['INVENTORY.csv']=index
        body['SHA256.json']=json.dumps({k:sha(v) for k,v in sorted(body.items())},indent=2).encode()
        tmp=OUT/'local'/role
        write(tmp,bundle(body));verify(tmp)
        dest=OUT/role
        if dest.exists() and digest(dest)!=digest(tmp):write('local/versions/'+digest(dest)+'/'+role,dest.read_bytes())
        write(role,tmp.read_bytes())
        write(role[:-4]+'_inventory.csv',index)
        r=verify(dest);print(r);results.append(r)
    pinned()
    write('Verified_packages.csv',csvbytes(results))
    write('SHA256SUMS.txt',''.join(r['sha256']+'  '+r['file']+'\n' for r in results))
if __name__=='__main__':run()
