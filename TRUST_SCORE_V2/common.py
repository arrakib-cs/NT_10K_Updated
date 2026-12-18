from pathlib import Path
import json,hashlib
import pandas as pd
import numpy as np
from src.utils.core import ROOT,KEY,require,digest,EVENTS
from src.features.primary import SETS
HERE=ROOT/'TRUST_SCORE_V2'
P=HERE/'private'
T=HERE/'results'
D=HERE/'docs'
F=HERE/'figures'
S=ROOT/'output/study'
N=ROOT/'output/next'
A=ROOT/'output/audit/primary'
CFG=json.loads((HERE/'config.json').read_text())
ITEMS=[f'{k}{i}' for k in 'CI' for i in range(1,6)]
def read(path):return pd.read_csv(path,dtype=str,keep_default_na=False)
def save(data,name,private=False):
    pd.DataFrame(data).to_csv((P if private else T)/(name+'.csv'),index=False)
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def store(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf8')
def write(path,text):path.write_text(text.strip()+'\n',encoding='utf8')
def check_frame(d):
    require(d.FORM_FKEY.str.strip().str.upper().eq(CFG['population']).all() and d[KEY].is_unique,'population or key')

