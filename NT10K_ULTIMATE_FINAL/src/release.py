from .common import *
from .verify import verify,sha
from audit_tools.build_independent import check_body
from datetime import datetime,timezone
def safe(body):
    flat={}
    for k,b in body.items():
        if k.endswith(('.docx','.xlsx')):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for name in z.namelist():
                    if name.endswith(('.xml','.rels')):check_body({k+'/'+name:z.read(name)})
        else:flat[k]=b
    check_body(flat)
def run():
    assert __debug__
    v2()
    assert load('tests').status.eq('passed').all()
    save([dict(dataset=p.name,bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(P.iterdir()) if p.suffix in ('.csv','.parquet')],'restricted_hashes',19)
    files={f.relative_to(U).as_posix():f.read_bytes() for p in DIR[1:] for f in p.iterdir() if f.is_file() and f.suffix in ('.md','.docx','.xlsx','.png','.svg','.csv','.txt')}
    files['verify.py']=(U/'src/verify.py').read_bytes()
    files['START_HERE.md']=(U/'START_HERE.md').read_bytes()
    source={}
    with zipfile.ZipFile(ROOT/'NT10K_FINAL_SCIENTIFIC_INDEPENDENT_AUDIT_V2.zip') as z:
        for k in z.namelist():
            if k.startswith('source/'):source[k]=z.read(k)
    for p in [*sorted((U/'src').glob('*.py')),*sorted((U/'src').glob('*.md')),ROOT/'run_nt10k_ultimate_final.ps1']:
        source['source/'+p.relative_to(ROOT).as_posix()]=p.read_bytes()
    for k in ['src/verify.py','src/runner.py']:assert 'source/'+U.name+'/'+k in source
    safe({**files,**source})
    results=[]
    for arm in ['PROFESSOR_SUBMISSION','INDEPENDENT_AUDIT']:
        parts=files.copy()
        if arm=='INDEPENDENT_AUDIT':parts.update(source)
        parts['INVENTORY.csv']=pd.DataFrame([dict(file=k,bytes=len(b),sha256=sha(b)) for k,b in sorted(parts.items())]).to_csv(index=False,lineterminator='\n').encode()
        parts['SHA256.json']=json.dumps({k:sha(b) for k,b in sorted(parts.items())},indent=2).encode()
        out=ROOT/('NT10K_ULTIMATE_FINAL_'+arm+'.zip')
        draft=P/out.name
        with zipfile.ZipFile(draft,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for k,b in sorted(parts.items()):
                z.writestr(zipfile.ZipInfo(k,date_time=(2026,12,18,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
        result=verify(draft)
        if out.exists() and digest(out)!=result['sha256']:
            old=P/('preserved_'+digest(out)+'_'+out.name)
            if not old.exists():shutil.copyfile(out,old)
            assert digest(old)==digest(out)
        if not out.exists() or digest(out)!=result['sha256']:shutil.copyfile(draft,out)
        assert digest(out)==result['sha256']
        with zipfile.ZipFile(out) as z:
            assert all(z.read(k)==b for k,b in parts.items())
        result.update(path=str(out),modified_utc=datetime.fromtimestamp(out.stat().st_mtime,timezone.utc).isoformat())
        results.append(result);print(result,flush=True)
    save(results,'receipts')
    v2()
if __name__=='__main__':run()
