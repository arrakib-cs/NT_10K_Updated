"""Standalone verifier. Pass one or both ZIP filenames. Standard library only."""
import zipfile,sys,csv,io,json,hashlib,math
from pathlib import Path,PurePosixPath
from xml.etree import ElementTree as ET
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(path):
    f=Path(path)
    with zipfile.ZipFile(f) as z:
        names=set(z.namelist())
        assert z.testzip() is None and len(names)==len(z.namelist())
        hashes=json.loads(z.read('SHA256.json'))
        assert set(hashes)==names-{'SHA256.json'}
        inv=list(csv.DictReader(io.StringIO(z.read('INVENTORY.csv').decode())))
        assert len(inv)==len(names)-2 and {r['file'] for r in inv}==names-{'SHA256.json','INVENTORY.csv'}
        assert all(hashes[r['file']]==r['sha256'] and z.getinfo(r['file']).file_size==int(r['bytes']) for r in inv)
        docs=books=figs=0
        for k,h in hashes.items():
            b=z.read(k);assert sha(b)==h,k
            p=PurePosixPath(k)
            assert not p.is_absolute() and not set(p.parts)&{'..','private','__pycache__','.venv_nt10k'} and p.suffix not in {'.parquet','.zip','.pkl','.env'}
            if k.endswith(('.docx','.xlsx')):
                with zipfile.ZipFile(io.BytesIO(b)) as zz:
                    assert zz.testzip() is None
                    for member in zz.namelist():
                        if member.endswith(('.xml','.rels')):ET.fromstring(zz.read(member))
                    if k.endswith('.docx'):
                        docs+=1
                        if '02_Complete' in k:
                            text=zz.read('word/document.xml').decode()
                            assert '0.286814' in text and '0.500000' in text and '0.5881' in text
                    else:
                        books+=1
                        if k.endswith('ALL_ML_RESULTS.xlsx'):
                            q=zz.read('xl/worksheets/sheet1.xml')
                            assert all(t in q for t in [b'classification_metrics_threshold',b'development_selected_threshold'])
            if k.endswith('.png') and k.startswith('17_'):figs+=1
        assert (docs,books,figs)==(16,29,22)
        def rows(name):
            (k,)=[p for p in names if p.endswith('/'+name+'.csv') and not p.startswith('source/')]
            return list(csv.DictReader(io.StringIO(z.read(k).decode('utf-8-sig'))))
        m={r['model']:r for r in rows('V2_10_models')}; d=rows('V2_10_decisions')
        assert len(m)==500 and len(d)==1000 and len(rows('extra_models'))==80
        assert all(float(v['classification_metrics_threshold'])==.5 for v in m.values())
        for r in d:
            a=m[r['model']]
            assert float(r['classification_metrics_threshold'])==(.5 if r['policy']=='default' else float(a['development_selected_threshold']))
            assert sum(int(r[k]) for k in ['tn','fp','fn','tp'])==int(a['n'])
        pairs=rows('V2_12_pairs')
        assert len(pairs)==3620
        for r in pairs:
            a,b=m[r['model']],m[r['reference']];k=r['metric']
            assert a['test_hash']==b['test_hash'] and abs(float(a[k])-float(b[k])-float(r['delta']))<1e-9
        assert len(rows('issue_ledger'))==107 and len(rows('requirements_trace'))==28
        assert len(rows('preservation'))==95 and all(r['master_equal']=='7460' for r in rows('preservation'))
        assert len(rows('tests'))>=30 and all(r['status']=='passed' for r in rows('tests'))
        for r in rows('documents'):
            assert any(k.endswith('/'+r['document']) and hashes[k]==r['sha256'] for k in hashes)
        for r in rows('figure_proof'):
            for ext in ['svg','png']:assert hashes['17_Final_Figures/'+r['figure']+'.'+ext]==r[ext]
        if 'INDEPENDENT' in f.name:assert 'source/NT10K_ULTIMATE_FINAL/src/runner.py' in names
    return dict(path=str(f.resolve()),files=len(names),bytes=f.stat().st_size,sha256=sha(f.read_bytes()),documents=docs,workbooks=books,figures=figs,tests='passed',proof='CRC, inventory, SHA-256, XML, metrics, pairs, thresholds, evidence')
if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:raise SystemExit('Use python verify.py ARCHIVE.zip without optimization')
    for p in sys.argv[1:]:print(json.dumps(verify(p)))
