from .core import *
import subprocess,datetime
from importlib.metadata import version
def run():
    stages='core collect build measurement learn evaluate compare refit economy audit books figures suite report preview release'.split()
    last=sys.argv[1];require(last in stages,'stage')
    for line in (ROOT/'requirements.txt').read_text().splitlines():
        if '==' in line:
            k,v=line.split('==');require(version(k)==v,'lock mismatch '+k)
    cache=V/'stages';cache.mkdir(exist_ok=True)
    upstream=sha(''.join(digest(x) for x in sorted([*ROOT.glob('requirements*.txt'),*(F/'src').glob('protocol.md'),*[(ROOT/k) for k in ['professor/design.json','submission/lock.json','TRUST_SCORE_V2/config.json']],*[p for k in ['professor','submission','src','TRUST_SCORE_V2','study','phase_next'] for p in (ROOT/k).rglob('*.py') if 'private' not in p.parts]])))
    for stage in stages:
        start=time.perf_counter();path=cache/(stage+'.json')
        source=[F/'src'/(stage+'.py')]
        if stage=='evaluate':source.append(F/'src/extra.py')
        if stage=='suite':source.append(F/'src/test_science.py')
        if stage=='core':source.append(dirs[16]/'inputs.csv')
        upstream=sha(upstream+''.join(digest(k) for k in source))
        def inventory():
            return {p.relative_to(F).as_posix():(p.stat().st_mtime_ns,p.stat().st_size) for d in dirs for p in d.iterdir() if p.is_file() and p.suffix in ('.csv','.md','.parquet','.png','.svg','.xlsx','.docx') and p.name!='execution.csv'}
        prior=json.loads(path.read_text()) if path.exists() else {}
        skip=stage not in ['core','collect','suite','release'] and '--rebuild' not in sys.argv and prior.get('key')==upstream and all((F/k).is_file() and digest(F/k)==v for k,v in prior.get('outputs',{}).items())
        print(stage,'resume' if skip else 'execute',flush=True)
        if not skip:
            before=inventory()
            with (cache/(stage+'.log')).open('wb') as out:
                res=subprocess.run([sys.executable,'-B','-u','-m',F.name+'.src.'+stage],stdout=out,stderr=subprocess.STDOUT)
            rec=dict(stage=stage,key=upstream,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=time.perf_counter()-start,exit_code=res.returncode)
            with (cache/'history.jsonl').open('a') as log:log.write(json.dumps(rec)+'\n')
            if res.returncode:
                print((cache/(stage+'.log')).read_text(encoding='utf8',errors='replace')[-1400:])
                raise RuntimeError(stage)
            after=inventory()
            rec['outputs']={k:digest(F/k) for k,v in after.items() if before.get(k)!=v}
            store(path,rec)
        if stage=='collect':upstream=sha(upstream+digest(V/'new_headers.csv'))
        if stage!='release':put([json.loads(t) for t in (cache/'history.jsonl').read_text().splitlines()],'execution',16)
        if last==stage:break
if __name__=='__main__':run()
