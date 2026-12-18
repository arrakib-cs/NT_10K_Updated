"""Standard-library audit of the independent NT 10-K package. No extraction needed."""
from pathlib import Path,PurePosixPath
import math,json,zipfile,hashlib,io,csv,sys
from collections import defaultdict

def require(ok,reason):
    if not ok:raise ValueError(reason)

def verify(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(k.casefold() for k in names)) and z.testzip() is None,'ZIP integrity')
        sha=json.loads(z.read('PACKAGE_SHA256.json'))
        require(set(names)==set(sha)|{'PACKAGE_SHA256.json'},'Unexpected files')
        for k,h in sha.items():
            require(not (PurePosixPath(k).is_absolute() or '..' in PurePosixPath(k).parts or ':' in k or chr(92) in k),'Unsafe path')
            require(hashlib.sha256(z.read(k)).hexdigest()==h,k)
        def rows(k):
            return list(csv.DictReader(io.StringIO(z.read(k).decode('utf-8-sig'))))
        doc=json.loads(z.read('output/manifest.json'))
        for key in ('code','outputs'):
            for k,h in doc[key].items():require(sha.get(k)==h,'Master hash '+k)
        require(len(rows('docs/RESEARCH_AUDIT_TRACKER.csv'))==56,'Audit ledger')
        require(len(rows('output/final/exhibits/catalog.csv'))==22,'Tables')
        require(len(rows('test_evidence/test_cases.csv'))==doc['tests']['passed']==247,'Tests')
        require(len(rows('output/audit/primary/ml_paired.csv'))==1292,'Primary ablation coverage')
        modelsets=defaultdict(set)
        for r in rows('output/audit/primary/ml_metrics.csv'):
            if r['family']!='extra':modelsets[r['family'],r['algorithm']].add(r['spec'])
        require(len(modelsets)==24 and all(s=={'M'+str(i) for i in range(8)} for s in modelsets.values()),'Configurations')
        files=['output/tables/ml/metrics.csv','output/tables/ml/earlier_metrics.csv','output/tables/ml/unseen_metrics.csv',
             'output/tables/benchmarks/metrics.csv','output/audit/extension/metrics.csv','output/audit/primary/ml_metrics.csv']
        focus=json.loads(z.read('output/next/manifest.json'))
        require(focus['master']==doc['source_manifest_sha256'],'Phase master')
        require(all(sha.get(k)==h for k,h in focus['files'].items()),'Phase checksums')
        require(len(rows('docs/RESEARCH_AUDIT_CURRENT.csv'))==56,'Current ledger')
        require(len(rows('output/next/tables/tests.csv'))==focus['tests']==22,'Phase tests')
        files.append('output/next/tables/matched_metrics.csv')
        mm={r['model']:r for r in rows(files[-1])}
        require(len({r['train_sha256'] for k,r in mm.items() if k!='original'})==1 and len({r['test_sha256'] for r in mm.values()})==1,'Comparison IDs')
        focus_pairs=rows('output/next/tables/matched_differences.csv')
        require(len(focus_pairs)==90 and len(mm)==27,'Contrast coverage')
        for r in focus_pairs:
            a,b,metric=r['model'],r['reference'],r['metric']
            require(abs(float(mm[a][metric])-float(mm[b][metric])-float(r['estimate']))<1e-9,'Focus contrast')
        require(sum(int(r['n']) for r in rows('output/next/tables/validation_strata.csv'))==385,'Sample design')
        expected={(k,r.get('period','main'),r['model']):r for k in files for r in rows(k)}
        actual=defaultdict(list)
        for r in rows('forecast_audit/grouped_predictions.csv'):
            actual[r['metrics_file'],r['period'],r['model']].append(r)
        require(set(actual)==set(expected),'Model-period coverage')
        for key,records in actual.items():
            neg=pos=u=0
            for r in records:
                a,b=int(r['label_1']),int(r['label_0'])
                require(a+b==int(r['n'])>=20 and 0<=float(r['mean_probability'])<=1,'Group')
                u+=float(r['within_concordance'])+a*neg
                pos+=a
                neg+=b
            n=pos+neg
            def total(k):return math.fsum(float(r[k]) for r in records)
            values=dict(roc_auc=u/(pos*neg),n=n,prevalence=pos/n,log_loss=total('log_loss_sum')/n,
                        brier=total('brier_sum')/n,**{f:total(f) for f in ['tn','fp','fn','tp']})
            for k,v in values.items():
                require(abs(v-float(expected[key][k]))<1e-8,'Metric mismatch '+str((key,k,v,expected[key][k])))
        print('Verified',len(names),'members,',len(expected),'model-period results and all manifest hashes.')
if __name__=='__main__':
    verify(sys.argv[1] if len(sys.argv)>1 else 'NT10K_Independent_Audit.zip')

