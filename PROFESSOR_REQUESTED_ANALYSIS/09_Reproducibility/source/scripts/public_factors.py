"""Collect only the Ken French data library US daily three-factor zip, or validate the cache."""
from pathlib import Path
import io, json, re, sys, time, zipfile
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.utils.core import ROOT, AUDIT, save, require, digest

URL='https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip'
ROOTDIR=ROOT/'data/external/public'
DEST=ROOTDIR/'ff3_daily.zip'
META=ROOTDIR/'ff3_daily.json'

def parse(body):
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        require(len(z.infolist())==1 and z.infolist()[0].file_size<8_000_000,'Unexpected archive layout')
        text=z.read(z.namelist()[0]).decode('latin1').splitlines()
    heads=[i for i,s in enumerate(text) if s.lower().replace(' ','')==',mkt-rf,smb,hml,rf']
    require(len(heads)==1,'Unexpected series')
    rows=[]
    for s in text[heads[0]+1:]:
        if not s.strip() or s.strip().lower().startswith('copyright'):continue
        v=[c.strip() for c in s.split(',')]
        require(len(v)==5 and re.fullmatch('[0-9]{8}',v[0]),'Unexpected daily record')
        rows.append(v)
    x=pd.DataFrame(rows,columns='session mkt_rf smb hml rf'.split())
    x.session=pd.to_datetime(x.session,format='%Y%m%d',errors='raise')
    require(len(x)>0 and x.session.is_monotonic_increasing and x.session.is_unique and
            (x.loc[x.session.dt.year.ge(1998),'session'].dt.dayofweek<5).all(),'Repeated, unordered or weekend date')
    nums=x.iloc[:,1:].astype(float)
    require(np.isfinite(nums).all().all() and (nums.abs()<90).all().all(),'Missing code or unit error')
    x[nums.columns]=nums/100
    x['market']=x.mkt_rf+x.rf
    return x['session market rf mkt_rf smb hml'.split()]

def download():
    if DEST.exists():
        return
    ROOTDIR.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).isoformat()
    try:
        with urlopen(Request(URL,headers={'User-Agent':'NT10K research public factors/1.0'}),timeout=35) as r:
            require(r.geturl()==URL and r.status==200,'Unexpected server response')
            b=r.read(3_000_001)
            require(len(b)<=3_000_000,'Response size')
            parse(b)
            with DEST.open('xb') as w:w.write(b)
            save(dict(url=URL,utc=stamp,sha256=digest(DEST),bytes=len(b),last_modified=r.headers.get('Last-Modified')),META)
    except Exception as e:
        save(dict(url=URL,utc=stamp,error=str(e)),ROOTDIR/f'failure_{time.time_ns()}.json')
        raise

def run():
    a=dict(url=URL,status='missing',daily_observations=0)
    if DEST.exists() or META.exists():
        m=json.loads(META.read_text())
        require(m['url']==URL and m['sha256']==digest(DEST),'Changed factor source')
        frame=parse(DEST.read_bytes())
        x=frame[frame.session.between('1998-01-01','2026-12-31')]
        require(x.session.min()<=pd.Timestamp('1999-01-04') and x.session.max()>=pd.Timestamp('2024-12-31'),'Incomplete study horizon')
        save(x,AUDIT/'independent/factors_candidate.csv')
        a.update(m,status='parsed, exchange calendar and provider vintage review pending',
            daily_observations=len(x),first=str(x.session.min().date()),last=str(x.session.max().date()))
    save(a,AUDIT/'independent/factors.json')
    print(a)

if __name__=='__main__':
    if sys.argv[1:]==['--download']:download()
    run()
