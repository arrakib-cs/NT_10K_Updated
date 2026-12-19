"""Read only configured originals. All new analytical files stay in this phase."""
import sys, json, re, hashlib, zipfile, shutil, io, os, time, itertools
from pathlib import Path
import pandas as pd, numpy as np
from NT10K_FINAL_SCIENTIFIC_VALIDATION.src.core import ROOT,F,V,KEY,SETS,read,digest,panel,tab,require
U=Path(__file__).resolve().parents[1]
P=U/'private'
DIR=[P]+[U/f'{i:02}_{t}' for i,t in enumerate('Professor_Requirements Master_Data_and_Provenance Original_Project_Replication SEC_Outcome_Validation Financial_Variable_Recovery Timeliness_Validation Credibility_Validation Integrity_Validation Trust_Score_Validation Transparency_Consistency Human_Validation Machine_Learning Econometrics Event_Study Statistical_Validation Final_Tables Final_Figures Final_Manuscript Reproducibility Independent_Audit Professor_Submission'.split(),1)]
for p in DIR:p.mkdir(exist_ok=True)
config=json.loads((ROOT/'data/reference/archive.local.json').read_text())
A=Path(config['canonical'])
D=A/'data/processed'
H=ROOT/'output/historical'
RAW=ROOT/'data/raw/merged_in_.csv'
PROF=D/'data_for_professor.csv'
fin='rd2at tobQ leverage2at Cash2at capx2at ROA1'.split()
controls=fin+['LNTA','big4','firm_age']
def csv(p,**kw):return pd.read_csv(p,float_precision='round_trip',low_memory=False,**kw)
def save(t,k,i=0):
    pd.DataFrame(t).to_csv(DIR[i]/(k+'.csv'),index=False,lineterminator='\n')
def load(k):return csv(next(U.glob('*/'+k+'.csv')))
def put(k,s,i=19):(DIR[i]/k).write_text(s.strip()+'\n',encoding='utf8')
def mm(z):return (z-z.min())/(z.max()-z.min())
def num(s):return pd.to_numeric(s,errors='coerce')
def matrix():return csv(P/'NT10K_Master_All_Variables.csv',dtype={KEY:str,'gvkey':str})
def compact(t):return '|'.join(map(str,t))
def parquet(t,k):
    sys.path.insert(0,str(ROOT/'output/professor/deps'))
    import pyarrow as pa,pyarrow.parquet as pq
    a=pa.Table.from_pandas(t,preserve_index=False)
    f=P/(k+'.parquet')
    pq.write_table(a,f)
    assert pq.read_table(f).equals(a)
def v2():
    import struct
    assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.prefix).resolve()==ROOT/'.venv_nt10k'
    for name,h in [('PROFESSOR_SUBMISSION','33ec4a3caf6c8bcfb8b284103cb1ae159266c1f0e446c5ffcde45abe39899bcf'),('INDEPENDENT_AUDIT','f92946ab25edd164be610ecbedf2141f62e0c9907345686433027094de85c475')]:
        f=ROOT/('NT10K_FINAL_SCIENTIFIC_'+name+'_V2.zip')
        assert digest(f)==h
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None
            for k in z.namelist():
                if (F/k).is_file() and k.endswith(('.csv','.png','.xlsx','.docx')):assert z.read(k)==(F/k).read_bytes(),k
def inputs():
    files={'Original_Full_Master_ReadOnly':RAW,'industry crosswalk':P/'Siccodes12.zip'}
    for root,pattern,tag in [(A,'scripts/*.py','original'),(A,'data/*/*.csv','original'),(A,'data/processed/car_merged.xlsx','original'),(A,'output/*/*.csv','original'),(Path(config['reference']),'*.*','reference'),(ROOT,'*.zip','workspace'),(ROOT,'BOX/*.zip','earlier'),(F,'[01]*/*.csv','V2'),(V,'*.csv','V2 private'),(ROOT,'data/dictionaries/*.csv','local'),(ROOT,'output/submission/private/*.csv','local'),(H,'*.csv','replay'),(ROOT,'output/study/private/document_inspection.csv','local'),(ROOT,'docs/literature_comparison.csv','local')]:
        for p in root.glob(pattern):
            if p.is_file() and not p.name.startswith(('NT10K_ULTIMATE','~')):files[tag+'/'+p.relative_to(root).as_posix()]=p
    return files
if __name__=='__main__':
    v2()
    files=inputs()
    assert digest(RAW)==digest(A/'data/raw/merged_in_.csv')
    save([dict(source=k,bytes=f.stat().st_size,sha256=digest(f)) for k,f in files.items()],'source_manifest',19)
    print(len(files),'inputs')
