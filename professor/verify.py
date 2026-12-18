"""Read-only cross-checker for either archive. Uses Python standard library only."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
import io,json,hashlib,sys,math,csv,collections
def need(ok,msg):
    if not ok:raise ValueError(msg)
def verify(path):
    with ZipFile(path) as z:
        names=z.namelist()
        need(len(names)==len(set(x.casefold() for x in names)) and z.testzip() is None,'CRC or repeated name')
        h=json.loads(z.read('SHA256.json'))
        need(set(names)==set(h)|{'SHA256.json'},'manifest')
        for k,v in h.items():
            need(not PurePosixPath(k).is_absolute() and not any(x in k for x in ['..',':','\\']),'path')
            b=z.read(k);need(hashlib.sha256(b).hexdigest()==v,'hash '+k)
            if k.endswith(('.xlsx','.docx')):
                with ZipFile(io.BytesIO(b)) as nested:need(nested.testzip() is None,k)
        def records(key):
            return list(csv.DictReader(io.StringIO(z.read('10_Audit/aggregate/'+key+'.csv').decode('utf-8-sig'))))
        def check(a,b):
            need((not a and not b) or math.isclose(float(a),float(b),abs_tol=1e-8,rel_tol=1e-9),str((a,b)))
        all_rows=records('results')+records('supplement')
        metrics={r['model']:r for r in all_rows}
        need(len(metrics)==len(all_rows)==395,'models')
        buckets=collections.defaultdict(list)
        for r in records('proof')+records('supplement_proof'):buckets[r['model']].append(r)
        for k,r in metrics.items():
            pos=neg=loss=err=wins=0
            for j,b in enumerate(buckets[k]):
                n=int(b['n']);p=int(b['pos'])
                need(n>=20 and 0<=p<=n and j==int(b['bin']),'order')
                wins+=float(b['within'])+neg*p
                loss+=float(b['log_loss']);err+=float(b['brier'])
                pos+=p;neg+=n-p
            for field,x in [('roc_auc',wins/pos/neg),('positive',pos),('negative',neg),('test',pos+neg),('log_loss',loss/(pos+neg)),('brier',err/(pos+neg)),('accuracy',(int(r['tn'])+int(r['tp']))/(pos+neg))]:
                check(r[field],x)
        matched=[r for r in all_rows if r['scope']=='matched']
        need(len({(r['train_hash'],r['test_hash']) for r in matched})==1,'nonmatching IDs')
        changes=0;combos=collections.defaultdict(set)
        for r in records('contrasts')+records('supplement_pairs'):
            k=r['metric'];term='post.'+r['algorithm']
            a=metrics[r.get('reference',term+'.M0')];b=metrics[r.get('model',term+'.M1')]
            need(a['train_hash']==b['train_hash'] and a['test_hash']==b['test_hash'],'paired rows')
            if a[k] and b[k]:check(r['difference'],float(b[k])-float(a[k]));changes+=1
            else:need(not r['difference'],'undefined')
            if r.get('component') in ['C','T','I'] and r['family'] in ['A','B']:combos[(r['algorithm'],r['family'])].add((r['start'],r['end']))
        need(len(combos)==30 and all(len(v)==12 for v in combos.values()),'factorial')
        return dict(file=path.name,bytes=path.stat().st_size,files=len(names),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),models=len(metrics),paired_values=changes,edge_sets=len(combos))
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),indent=2))

