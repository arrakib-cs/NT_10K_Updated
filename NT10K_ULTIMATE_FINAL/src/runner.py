import subprocess, importlib.metadata as md
from .common import *
def main():
    v2()
    state=P/'stages.json';memo=json.loads(state.read_bytes()) if state.exists() else {}
    env={d.name:d.version for d in md.distributions()}
    save([dict(name=k,version=v) for k,v in sorted(env.items())],'environment',19)
    source=[*inputs().values(),ROOT/'output/study/private/vintage_review.csv',H/'ml/heldout_predictions.csv']
    for k in ['professor','submission','src','NT10K_FINAL_SCIENTIFIC_VALIDATION/src','TRUST_SCORE_V2','study']:
        source+=list((ROOT/k).rglob('*.py'))
    source+=[*sorted((P/'sec/receipts').glob('*.json')),ROOT/'professor/design.json']
    def sig(a):return hashlib.sha256(a.encode()).hexdigest()
    chain=sig(''.join(digest(p) for p in sorted(set(source)))+str(sorted(env.items())))
    stages='common evidence master economy forecast audit ledger books plots papers preview checks completion release'.split()
    folders=DIR+[U/'src']
    def snapshot():
        return {str(f.relative_to(U)):f.stat().st_mtime_ns for p in folders for f in p.iterdir() if f.is_file()}
    log=[]
    for k in stages:
        files=[U/'src/common.py',U/f'src/{k}.py']
        if k=='papers':files+=list((U/'src').glob('text*.md'))
        if k=='release':files+=[U/'src/verify.py',ROOT/'run_nt10k_ultimate_final.ps1']
        chain=sig(chain+''.join(digest(f) for f in files))
        old=memo.get(k,{})
        if k not in ('checks','release') and '--rebuild' not in sys.argv and chain==old.get('sig') and old.get('output') and all((U/f).is_file() and digest(U/f)==h for f,h in old['output'].items()):
            print(k,'checked cache');log.append(dict(stage=k,mode='hash-verified cache',seconds=old['seconds'],signature=chain));continue
        print(k,'execute',flush=True);a=snapshot();start=time.time()
        f=P/(k+'.log')
        with f.open('w',encoding='utf8') as handle:
            rc=subprocess.call([sys.executable,'-B','-u','-m','NT10K_ULTIMATE_FINAL.src.'+k],stdout=handle,stderr=subprocess.STDOUT,cwd=ROOT)
        dt=round(time.time()-start,3)
        if rc:
            print(f.read_text(encoding='utf8')[-1400:])
            with (P/'failures.log').open('a') as h:h.write(f'{time.time()} {k} rc={rc}\n')
            raise SystemExit(rc)
        out={f:digest(U/f) for f,v in snapshot().items() if a.get(f)!=v and f!=str(Path('private')/(k+'.log'))}
        memo[k]=dict(sig=chain,seconds=dt,output=out)
        state.write_text(json.dumps(memo,indent=2))
        log.append(dict(stage=k,mode='executed',seconds=dt,signature=chain))
        if k!='release':save(log,'execution',19)
        print(k,dt,'seconds')
    v2();print((P/'release.log').read_text(encoding='utf8')[-1300:])
if __name__=='__main__':main()
