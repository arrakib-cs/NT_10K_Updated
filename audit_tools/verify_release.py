"""Independent checksum and aggregate consistency audit. No third-party packages."""
import csv, hashlib, io, json, pathlib, sys, zipfile

def fingerprint(stream):
    return hashlib.file_digest(stream, 'sha256').hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify_file(path):
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        hashes=json.loads(archive.read('PACKAGE_SHA256.json'))
        require(len(set(names))==len(names) and set(names)==set(hashes)|{'PACKAGE_SHA256.json'},'Missing or extra member')
        for k,h in hashes.items():
            safe=pathlib.PurePosixPath(k)
            require(not safe.is_absolute() and '..' not in safe.parts and '\\' not in k and ':' not in k,'Unsafe path')
            require(not k.startswith(('data/','output/logs/','output/checkpoints/','output/models/')),'Private folder')
            with archive.open(k) as f:require(fingerprint(f)==h,'Stale '+k)
        meta=json.loads(archive.read('output/final/manifest_public.json'))
        for group in ('outputs','code'):
            for k,v in meta[group].items():
                if k in hashes:require(v==hashes[k],'Manifest conflict '+k)
        def rows(k):
            with archive.open(k) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))
        annual=rows('output/audit/verification/annual.csv')
        review=rows('docs/RESEARCH_AUDIT_TRACKER.csv')
        require(len(review)==56 and {x['issue_id'] for x in review}=={f'{i:02d}' for i in range(1,57)},'Audit coverage')
        summary=json.loads(archive.read('output/final/dashboard.json'))
        for key in ['supplied','historical_retained','sec_candidates','metadata_pairs','verified_originals']:
            require(sum(int(x[key]) for x in annual)==summary[key],key)
        for path in ('output/tables/benchmarks/metrics.csv','output/audit/extension/metrics.csv'):
            counts={}
            for r in rows(path):
                n=sum(int(float(r[k])) for k in ('tn','fp','fn','tp'))
                require(n==int(float(r['n']))==counts.setdefault(r['period'],n),'Paired denominators')
                require(0<=float(r['roc_auc'])<=1 and 0<=float(r['brier'])<=1,'Metric range')
        p='output/audit/primary/'
        grid=rows(p+'ml_metrics.csv')
        require(len(grid)==len({r['model'] for r in grid})==210,'Forecast registry')
        require(len({r['sample_sha256'] for r in grid})==1,'Prediction samples')
        require(all(sum(int(r[k]) for k in ('tn','fp','fn','tp'))==int(r['n'])==406 for r in grid),'Grid counts')
        require(len(rows(p+'ml_gates.csv'))==96,'Finance gates')
        primary={r['model']:r for r in grid}
        tests=rows(p+'ml_paired.csv')
        require(len(tests)==1292,'Contrast count')
        for r in tests:
            a,b,k=r['model'],r['reference'],r['metric']
            require(abs(float(primary[a][k])-float(primary[b][k])-float(r['estimate']))<1e-10,'Unpaired delta')
        require(len(rows('output/final/exhibits/catalog.csv'))==22,'Table inventory')
        require(all('output/final/exhibits/T%02d.csv'%i in names for i in range(1,23)),'Numbered exhibits')
        require(not any(k.startswith(p+'private_') for k in names),'Private rows')
        print(len(hashes),'verified members. Annual totals, audit coverage and classification counts agree.')
        return hashes

if __name__=='__main__':verify_file(sys.argv[1])

