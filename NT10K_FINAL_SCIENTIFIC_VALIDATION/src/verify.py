"""Read-only, standard-library audit. python verify.py <zip>"""
from pathlib import Path
from zipfile import ZipFile
import collections,io,csv,json,hashlib,math,sys
from xml.etree import ElementTree as ET
def check(ok,why):
    if not ok:raise ValueError(why)
def verify(path):
    with ZipFile(path) as z:
        files=z.namelist()
        check(len({k.casefold() for k in files})==len(files) and z.testzip() is None,'duplicate or CRC')
        manifest=json.loads(z.read('SHA256.json'))
        check(set(files)==set(manifest)|{'SHA256.json'},'inventory')
        def rows(key):
            return list(csv.DictReader(io.StringIO(z.read(key).decode('utf-8-sig'))))
        for k,h in manifest.items():
            check(not k.startswith('/') and not any(j in k for j in ('..',':','\\','/private/','__pycache__')),'path')
            b=z.read(k);check(hashlib.sha256(b).hexdigest()==h,k)
            if k.endswith(('.xlsx','.docx')):
                with ZipFile(io.BytesIO(b)) as w:
                    check(w.testzip() is None,k)
                    for p in w.namelist():
                        if p.endswith('.xml'):ET.fromstring(w.read(p))
        for r in rows('INVENTORY.csv'):check(manifest[r['file']]==r['sha256'] and z.getinfo(r['file']).file_size==int(r['bytes']),'index')
        def same(a,b):check(math.isclose(float(a),float(b),abs_tol=1e-9),'recompute')
        m=rows('10_Machine_Learning/models.csv')
        models={r['model']:r for r in m};check(len(m)==len(models),'model identifiers')
        sums=collections.defaultdict(list)
        for v in rows('17_Independent_Audit/proof.csv'):sums[v['model']].append(v)
        for name,r in models.items():
            pos=neg=wins=ll=bs=0
            for j,v in enumerate(sums[name]):
                p=int(v['pos']);n=int(v['n']);check(n>=20 and 0<=p<=n and int(v['bin'])==j,'grouping')
                wins+=neg*p+float(v['within']);pos+=p;neg+=n-p
                ll+=float(v['log_loss']);bs+=float(v['brier'])
            tn,fp,fn,tp=[int(r[k]) for k in ('tn','fp','fn','tp')]
            for key,x in dict(n=pos+neg,positive=pos,negative=neg,roc_auc=wins/pos/neg,log_loss=ll/(pos+neg),brier=bs/(pos+neg),accuracy=(tn+tp)/(pos+neg),recall=tp/pos,specificity=tn/neg).items():same(r[key],x)
            check(tn+fp==neg and tp+fn==pos,'confusion')
        diffs=rows('12_Statistical_Tests/pairs.csv')
        for r in diffs:
            a,b=models[r['model']],models[r['reference']]
            check(all(a[k]==b[k] for k in ['train_hash','test_hash','positive','test']),'sample')
            same(float(a[r['metric']])-float(b[r['metric']]),r['delta'])
            check(int(r['valid'])>=2000 and float(r['lower'])<=float(r['upper']),'interval')
        tests=rows('17_Independent_Audit/tests.csv');check(all(v['status']=='passed' for v in tests),'tests')
        check(len(rows('17_Independent_Audit/issues.csv'))>=74,'audit')
        return dict(file=path.name,bytes=path.stat().st_size,files=len(files),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),models=len(m),paired=len(diffs),tests=len(tests))
if __name__=='__main__':print(verify(Path(sys.argv[1])))
