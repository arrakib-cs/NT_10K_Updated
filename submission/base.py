from TRUST_SCORE_V2.common import ROOT,KEY,EVENTS,read,require,digest,pd,np,sha,store,write,S,N,SETS,ITEMS
from pathlib import Path
import json
CODE=ROOT/'submission'
OUT=ROOT/'output/submission'
P=OUT/'private'
T=OUT/'results'
DEST=ROOT/'FINAL_PROFESSOR_SUBMISSION'
OLD=ROOT/'TRUST_SCORE_V2'
AUD=ROOT/'output/audit'
LOCK=CODE/'lock.json'
require(digest(LOCK)=='be45d0bb95b789e38c13e7ab18abc91280b71393fa6fac240be591f936fc0882','Choice drift')
def save(d,name,private=False):
    pd.DataFrame(d).to_csv((P if private else T)/(name+'.csv'),index=False)
def get(name):return pd.read_csv(T/(name+'.csv'))
def base():
    d=read(EVENTS)
    require(d[KEY].is_unique and d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'annual only')
    return d

