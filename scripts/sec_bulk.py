"""Two official SEC nightly bulk files. Serial transfer with version bound checkpoints."""
from pathlib import Path
import argparse, json, os, re, sys, shutil, time, zipfile
from urllib.request import Request, build_opener
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.utils.core import ROOT, require, digest
from src.data.sec_transport import valid_agent, utc, preserve, encoded, NoRedirect
STORE=ROOT/'data/external/public/edgar'
URLS=dict(submissions='https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip',
          companyfacts='https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip')

def acquire(kind,agent,base=STORE,opener=None):
    require(valid_agent(agent),'Declared institutional contact missing')
    base.mkdir(exist_ok=True,parents=True)
    path=base/(kind+'.zip')
    meta=path.with_suffix('.json')
    partial=path.with_suffix('.part')
    version=path.with_suffix('.version')
    u=URLS[kind]
    if path.exists():
        require(json.loads(meta.read_text())['sha256']==digest(path),'Corrupt cached bulk data')
        return
    stat=dict(url=u,start=utc(),status='failed',kind=kind)
    try:
        require(shutil.disk_usage(base).free>10*1024**3,'Insufficient space')
        offset=partial.stat().st_size if partial.exists() else 0
        head={'User-Agent':agent,'Accept-Encoding':'identity'}
        if offset:
            tag=version.read_text()
            require(tag and not tag.startswith('W/'),'Cannot verify a partial version')
            head.update({'Range':f'bytes={offset}-','If-Range':tag})
        time.sleep(1.1)
        with (opener or build_opener(NoRedirect())).open(Request(u,headers=head),timeout=100) as response:
            stat.update(http_status=response.status,etag=response.headers.get('ETag',''),modified=response.headers.get('Last-Modified',''))
            require(response.geturl()==u and response.status==(206 if offset else 200),'Snapshot changed during resume')
            if offset:
                require(response.headers.get('Content-Range','').startswith(f'bytes {offset}-') and
                        (stat['etag'] or stat['modified'])==tag,'Version or seek mismatch')
            else:
                version.write_text(stat['etag'] or stat['modified'])
            size=int(response.headers.get('Content-Length','0'))
            require(0<=size+offset<=8*1024**3,'Bulk size outside supported range')
            with partial.open('ab' if offset else 'xb') as f:
                while data:=response.read(1024**2):
                    f.write(data)
                    require(f.tell()<=8*1024**3,'Excessive file size')
            require(not size or partial.stat().st_size==offset+size,'Partial transfer retained')
        require(zipfile.is_zipfile(partial),'Invalid ZIP directory')
        stat.update(bytes=partial.stat().st_size,sha256=digest(partial),status='saved',end=utc())
        preserve(meta,encoded(stat))
        partial.rename(path)
        print(kind,stat,flush=True)
    except Exception as exc:
        if isinstance(exc,HTTPError):
            stat.update(http_status=exc.code,retry_after=exc.headers.get('Retry-After',''))
            exc.close()
        stat.update(end=utc(),error=type(exc).__name__,partial=partial.stat().st_size if partial.exists() else 0)
        raise
    finally:
        preserve(base/'logs'/f'{kind}_{time.time_ns()}.json',encoded(stat))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('selection',nargs='+',choices=URLS)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if not args.execute:
        print([URLS[k] for k in args.selection])
    else:
        lock=ROOT/'data/external/sec/transport.lock'
        lock.parent.mkdir(parents=True,exist_ok=True)
        with lock.open('x') as f:f.write(utc())
        try:
            for k in args.selection:acquire(k,os.getenv('NT10K_SEC_USER_AGENT',''))
        finally:
            lock.unlink()
