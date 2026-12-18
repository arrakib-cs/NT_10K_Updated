"""Offline verifier using the Python standard library only."""
import zipfile,json,csv,hashlib,sys,io,math
ROOT='TRUST_SCORE_V2/'
def require(ok,why):
    if not ok:raise ValueError(why)
def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(z.testzip() is None and len(names)==len(set(k.casefold() for k in names)),'CRC or duplicate')
        require(all('..' not in k.split('/') and ':' not in k and not k.startswith(('/','data/')) and chr(92) not in k and '/private/' not in k for k in names),'unsafe path')
        hashes=json.loads(z.read('PACKAGE_SHA256.json'))
        require(set(hashes)==set(names)-{'PACKAGE_SHA256.json'} and all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in hashes.items()),'member hash')
        m=json.loads(z.read(ROOT+'manifest.json'))
        require(all(hashes[k]==h for k,h in m['outputs'].items()),'release manifest')
        def rows(name):return list(csv.DictReader(io.StringIO(z.read(ROOT+'results/'+name+'.csv').decode('utf-8-sig'))))
        require(len(rows('UPDATED_RESEARCH_AUDIT'))==62 and len(rows('tests'))==m['tests_passed'] and all(r['status']=='passed' for r in rows('tests')),'coverage')
        models={r['model']:r for r in rows('M0_M7_ABLATION_RESULTS')}
        require(len(models)==24 and len(set((v['train_sha'],v['test_sha']) for v in models.values() if v['cohort']=='matched'))==1,'cohorts')
        require(not any(v['version']=='V3' and v['spec'] in ('M1','M3','M4','M6') for v in models.values()),'invented history')
        proof=rows('prediction_proof')
        for key,r in models.items():
            g=[v for v in proof if v['model']==key]
            pos=neg=u=0
            for t in g:
                p=int(t['pos']);n=int(t['n'])
                require(0<=p<=n and n>=20,'group')
                u+=float(t['within'])+p*neg
                pos+=p;neg+=n-p
            require(pos+neg==int(r['test']) and abs(u/(pos*neg)-float(r['roc_auc']))<1e-9,'concordance')
            for k in ['log_loss','brier']:
                require(abs(math.fsum(float(x[k]) for x in g)/(pos+neg)-float(r[k]))<1e-10,k)
        pairs=rows('paired')
        for r in pairs:
            val=lambda k:float(models[r[k]][r['metric']])
            require(abs(val('model')-val('reference')-float(r['estimate']))<1e-9,'pair')
        print('CRC and hashes passed for',len(names),'members.',len(models),'forecast rows and',len(pairs),'paired differences verified.')
if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else 'NT10K_TrustScore_V2_Independent_Audit.zip')

