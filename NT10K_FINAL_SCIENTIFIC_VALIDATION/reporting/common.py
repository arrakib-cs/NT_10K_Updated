"""Frozen-input reporting overlay. This module never imports the estimation pipeline."""
from pathlib import Path
import csv, io, hashlib, json, os, sys, re, zipfile
from xml.etree import ElementTree as ET
OUT=Path(__file__).resolve().parents[1]
ROOT=OUT.parent
UP=OUT
ML='10_Machine_Learning/'
AU='17_Independent_Audit/'
REP='16_Reproducibility/'
ACT='classification_metrics_threshold'
SEL='development_selected_threshold'
FILES=[ML+'models.csv',ML+'selection.csv',ML+'decisions.csv',ML+'validation.csv',AU+'archive_replay.csv']
PINS={'NT10K_FINAL_SCIENTIFIC_PROFESSOR_SUBMISSION.zip':'6bade2c952d287286b484f13d7abff7ef9834248d46ea748bbefdabe6c4d1974',
      'NT10K_FINAL_SCIENTIFIC_INDEPENDENT_AUDIT.zip':'a947ae8d6c8e12b111521465db931989ca66e02a922ca49569f5e8954c65fd33'}
PROF,AUDIT=PINS
def require(x,m):
    if not x:raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(p):return sha(p.read_bytes())
def input_path(name):
    path=ROOT/name
    if not path.exists():path=OUT/'private'/name
    require(digest(path)==PINS[name],'Changed frozen reporting input '+name)
    return path
def pinned():
    require(sys.version_info[:2]==(3,12) and sys.maxsize>2**32 and Path(sys.prefix).resolve()==ROOT/'.venv_nt10k','Use project CPython')
    for file,expected in PINS.items():require(digest(input_path(file))==expected,'Upstream archive changed '+file)
def write(k,b):
    p=OUT/k;p.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(b,str):b=b.encode('utf8')
    if p.exists() and p.read_bytes()==b:return
    tmp=p.with_suffix(p.suffix+'.writing');tmp.write_bytes(b);tmp.replace(p)
def csvbytes(data,header=None):
    f=io.StringIO(newline='')
    writer=csv.DictWriter(f,fieldnames=header or list(data[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(data);return f.getvalue().encode()
def rows(data):return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
def read(k):return rows((OUT/k).read_bytes())
def bundle(parts):
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        for k,b in sorted(parts.items()):z.writestr(zipfile.ZipInfo(k,(2026,12,18,12,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
    return f.getvalue()
def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:return {n:z.read(n) for n in z.namelist()}
def sheetmap(data):
    names=[n.get('name') for n in ET.fromstring(data['xl/workbook.xml']).findall('.//{*}sheet')]
    return {f'xl/worksheets/sheet{i}.xml':name for i,name in enumerate(names,1)}

