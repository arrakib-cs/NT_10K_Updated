"""Create V2 archives from live, checked reporting files. Preserve the original ZIPs."""
from .common import *
from .verify import verify
from audit_tools.build_independent import check_body
from datetime import datetime
def instructions():
    note="""# V2 threshold reporting

The live project directory is NT10K_FINAL_SCIENTIFIC_VALIDATION. The public filenames end in _V2.zip. Use the V2 suffix to distinguish this reporting revision from the earlier archives and from the V2 measurement comparator in the research.

The model and selection results have two separate fields. classification_metrics_threshold is 0.5 for the summary metrics. development_selected_threshold is the cutoff originally selected in development. The policy field of decisions.csv identifies the rule applied to each row. For a development row the actual classification threshold equals the model's development-selected cutoff. The rules can coincide. Use the full saved values for comparisons, even when the tables display fewer digits.

The correction preserves the original 500 model rows and their estimates. The 400 tests in tests.csv belong to the scientific release. See reporting_tests.csv for the 16 checks executed for this reporting update. These include a comparison with the original data cells across 95 worksheets, confusion matrix and classification metric calculations using the saved evaluation probabilities, checks on 1,354 saved development vectors and tests of the original development cutoff, paired identities and grouped predictions. Other validation and archive replay rows are checked against the original values and counts. No model fit is required. The earlier marks on data quality, independent review and statistical uncertainty remain in force.

For a public check extract verify.py from the root of either V2 archive and run Python with verify.py and the path to the archive. The verifier reads the actual packaged CSVs, opens the nested workbooks and reports, checks both policy cutoffs and classification counts, recomputes grouped prediction metrics and differences, and checks the inventory and SHA-256 manifest. It cannot authenticate the underlying private source records.

For local reproduction retain the original two unversioned archives at the root or in the project private directory, and the authorized project including private predictions. From the project root run the following PowerShell command with the locked interpreter.

    .\\.venv_nt10k\\Scripts\\python.exe -B -m NT10K_FINAL_SCIENTIFIC_VALIDATION.reporting.run

This reporting-only route applies the label correction to the frozen public data, updates the live files, verifies the results and generates both archives. It does not run training or remote data collection. The audit ZIP contains the current implementation. The inventory excludes itself and SHA256.json. The hash manifest covers every member except the manifest itself. External package checksums are recorded separately.
"""
    write(REP+'Reporting_instructions.md',note)
    write('verify.py',(OUT/'reporting/verify.py').read_bytes())
    write(AU+'reporting_inputs.csv',csvbytes([dict(archive=k,sha256=h,bytes=input_path(k).stat().st_size) for k,h in PINS.items()]))
def pack():
    pinned()
    instructions()
    require(len(read(AU+'reporting_tests.csv'))==16,'run all reporting tests')
    with zipfile.ZipFile(input_path(PROF)) as z:
        public={k:(OUT/k).read_bytes() for k in z.namelist() if k not in ['INVENTORY.csv','SHA256.json']}
        for k in [AU+'threshold_worksheets.csv',AU+'reporting_tests.csv',AU+'reporting_inputs.csv',REP+'Reporting_instructions.md']:
            public[k]=(OUT/k).read_bytes()
        require(all(public[k]!=z.read(k) for k in FILES),'all five reporting CSVs must be revised')
        require(all(public['13_Tables/'+r['workbook']]!=z.read('13_Tables/'+r['workbook']) for r in read(AU+'threshold_worksheets.csv')),'workbook refresh')
    with zipfile.ZipFile(input_path(AUDIT)) as z:
        source={k:z.read(k) for k in z.namelist() if k.startswith('source/')}
    for f in [OUT/'__init__.py',*sorted((OUT/'src').glob('*.py')),*sorted((OUT/'reporting').glob('*.py'))]:
        source['source/'+f.relative_to(ROOT).as_posix()]=f.read_bytes()
    for name,b in public.items():
        if name.endswith(('.xlsx','.docx')):
            check_body({k:v for k,v in parts(b).items() if k.endswith('.xml')})
    check_body({k:v for k,v in {**source,**public}.items() if not k.endswith(('.xlsx','.docx'))})
    results=[];staged=[]
    for role in PINS:
        body=public.copy()
        if role==AUDIT:body.update(source)
        index=csvbytes([dict(file=n,bytes=len(b),sha256=sha(b)) for n,b in sorted(body.items())])
        body['INVENTORY.csv']=index
        body['SHA256.json']=json.dumps({k:sha(v) for k,v in sorted(body.items())},indent=2).encode()
        name=role[:-4]+'_V2.zip'
        tmp=OUT/'local'/name
        write(tmp,bundle(body))
        verify(tmp)
        staged.append((name,tmp,index,role))
    for name,tmp,index,role in staged:
        dest=ROOT/name
        if dest.exists() and digest(dest)!=digest(tmp):
            write('private/versions/'+digest(dest)+'/'+name,dest.read_bytes())
        write(dest,tmp.read_bytes())
        write(role.removeprefix('NT10K_FINAL_SCIENTIFIC_')[:-4]+'_inventory.csv',index)
        with zipfile.ZipFile(dest) as z:
            # Compare all embedded public members against the live reporting directory.
            for k in public:require(z.read(k)==(OUT/k).read_bytes(),'live file mismatch '+k)
            require(sha(z.read(ML+'models.csv'))==digest(OUT/ML/'models.csv'),'model CSV mismatch')
        result=verify(dest)
        result.update(path=str(dest),modified=datetime.fromtimestamp(dest.stat().st_mtime).astimezone().isoformat(),models_csv_sha256=digest(OUT/ML/'models.csv'))
        results.append(result)
    pinned()
    write('Verified_packages.csv',csvbytes(results))
    write('SHA256SUMS.txt',''.join(r['sha256']+'  '+r['file']+'\n' for r in results))
    print(json.dumps(results,indent=2))
if __name__=='__main__':pack()
