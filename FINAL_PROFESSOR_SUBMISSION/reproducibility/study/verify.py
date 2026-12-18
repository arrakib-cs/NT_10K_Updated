"""Offline independent S1 aggregate checks. Run from extracted archive root."""
import csv,io,sys,json,hashlib,zipfile,math
from pathlib import Path
def need(x,label):
    if not x:raise ValueError(label)
def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        need(len(set(k.casefold() for k in names))==len(names) and z.testzip() is None,'CRC or duplicate')
        digest=lambda k:hashlib.sha256(z.read(k)).hexdigest()
        package=json.loads(z.read('PACKAGE_SHA256.json'))
        need(set(names)==set(package)|{'PACKAGE_SHA256.json'} and all(digest(k)==v for k,v in package.items()),'package hash')
        need(all('/private/' not in k and not k.startswith(('data/','output/checkpoints/')) for k in names),'restricted')
        manifest=json.loads(z.read('output/study/manifest.json'))
        need(all(digest(k)==v for k,v in manifest['public'].items()),'stage hash')
        def read(k):
            return list(csv.DictReader(io.StringIO(z.read(k).decode('utf-8-sig'))))
        def table(k):return read('output/study/tables/'+k+'.csv')
        need(len(read('docs/S1_AUDIT.csv'))==56 and len(read('docs/S1_SUPPLEMENT.csv'))==6,'issues')
        tests=table('tests')
        need(len(tests)==manifest['tests']['passed'] and all(r['status']=='passed' for r in tests),'tests')
        need(len(set((r['module'],r['name']) for r in tests))==len(tests),'test duplication')
        need(sum(int(r['n']) for r in table('document_flow'))==847,'filing flow')
        need(sum(int(r['collected']) for r in table('strata'))==385,'draw')
        need(len(table('ppml'))==16 and len({r['sample_sha256'] for r in table('ppml')})==1,'PPML coverage')
        models={r['model']:r for r in table('benchmark')}
        need(len(models)==14 and all('tuned_M'+str(i) in models for i in range(8)),'model coverage')
        comparisons=table('paired')
        need(len(comparisons)==90,'missing comparisons')
        for r in comparisons:
            gap=float(models[r['model']][r['metric']])-float(models[r['reference']][r['metric']])
            need(abs(gap-float(r['estimate']))<1e-10,'pair mismatch')
        for k in models:
            rows=[r for r in table('group_proof') if r['model']==k]
            pos=neg=u=0
            for r in rows:
                a,b=int(r['positive']),int(r['negative'])
                need(a+b>=20,'group size')
                u+=a*neg+float(r['within'])
                neg+=b;pos+=a
            need(pos+neg==406 and abs(u/(pos*neg)-float(models[k]['roc_auc']))<1e-9,'AUC')
            for metric in ['log_loss','brier']:
                need(abs(math.fsum(float(r[metric]) for r in rows)/406-float(models[k][metric]))<1e-9,metric)
        print('Verified',len(names),'members, 14 grouped models, 90 differences and',len(tests),'tests.')
if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else 'NT10K_Independent_Audit.zip')

