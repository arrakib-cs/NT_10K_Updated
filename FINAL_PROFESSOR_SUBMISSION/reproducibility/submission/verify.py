"""Independent public archive verifier. Standard library only."""
from zipfile import ZipFile
from pathlib import Path,PurePosixPath
from hashlib import sha256
import io,csv,sys,json,math
from xml.etree import ElementTree as ET
def require(b,k):
    if not b:raise ValueError(k)
def verify(path):
    with ZipFile(path) as z:
        names=z.namelist()
        require(z.testzip() is None and len({k.casefold() for k in names})==len(names),'CRC or duplicate')
        h=json.loads(z.read('PACKAGE_SHA256.json'))
        require(set(names)==set(h)|{'PACKAGE_SHA256.json'},'members')
        for k,v in h.items():
            require(not PurePosixPath(k).is_absolute() and not any(s in k for s in ['\\','..',':']),'path')
            b=z.read(k)
            require(sha256(b).hexdigest()==v,k)
            if k.endswith(('.docx','.xlsx')):
                with ZipFile(io.BytesIO(b)) as obj:
                    require(obj.testzip() is None,'nested')
                    for key in obj.namelist():
                        if key.endswith(('.xml','.rels')):ET.fromstring(obj.read(key))
        def rows(k):
            return list(csv.DictReader(io.StringIO(z.read('10_Final_Tables_and_Figures/'+k+'.csv').decode('utf-8-sig'))))
        def close(a,b):require(math.isclose(float(a),float(b),abs_tol=1e-8,rel_tol=1e-9),str((a,b)))
        models=rows('ML');proof=rows('proof')
        matched={r['model']:r for r in models if r['scope']=='matched'}
        require(len(matched)==33 and len(models)==41 and len(set((r['train_hash'],r['test_hash']) for r in matched.values()))==1,'cohort')
        for r in models:
            s=[u for u in proof if u['model']==r['scope']+'_'+r['model']]
            pos=neg=win=loss=sq=0
            for j,u in enumerate(s):
                n=int(u['n']);p=int(u['pos'])
                require(n>=20 and 0<=p<=n and j==int(u['bin']),'bin')
                win+=float(u['within'])+neg*p
                pos+=p;neg+=n-p
                loss+=float(u['log_loss']);sq+=float(u['brier'])
            close(r['test'],pos+neg);close(r['positive'],pos)
            close(r['roc_auc'],win/(pos*neg));close(r['log_loss'],loss/(pos+neg));close(r['brier'],sq/(pos+neg))
        pairs=rows('ML_pairs')
        require(len(pairs)==145,'comparison count')
        for r in pairs:
            key=r['metric']
            close(r['estimate'],float(matched[r['model']][key])-float(matched[r['reference']][key]))
        for r in rows('label_counts'):
            close(r['rolled'],int(r['original'])-int(r['became_on_time'])+int(r['became_late']))
        require(all(r['passed']=='True' for r in rows('ADVERSARIAL_TEST_RESULTS')),'fixture')
    return {'name':path.name,'files':len(names),'bytes':path.stat().st_size,'sha256':sha256(path.read_bytes()).hexdigest(),'verified_models':len(models),'verified_differences':len(pairs)}
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),indent=2))

