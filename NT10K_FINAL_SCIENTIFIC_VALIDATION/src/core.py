from professor.panel import *
import os,zipfile,time,hashlib
F=Path(__file__).resolve().parents[1]
V=F/'private'
labels='Executive_Summary Data_Quality SEC_Evidence Trust_Score_Methodology Timeliness_Validation Credibility_Validation Integrity_Validation Construct_Validation Human_Validation Machine_Learning Econometrics Statistical_Tests Tables Figures Manuscript Reproducibility Independent_Audit Professor_Submission'.split()
dirs=[V]+[F/f'{i:02}_{n}' for i,n in enumerate(labels,1)]
for d in dirs:d.mkdir(exist_ok=True)
def put(x,k,i=13):save(x,k,dirs[i])
def tab(k,i=13):return get(k,dirs[i])
def note(i,k,s):(dirs[i]/k).write_text(s.strip()+'\n',encoding='utf8')
def panel():return pd.read_csv(V/'Final_Analysis_Dataset.csv',dtype={KEY:str,'gvkey':str,'cik':str},float_precision='round_trip').sort_values(['notice_date',KEY]).reset_index(drop=True)
def lock():
    import platform,struct,importlib.metadata as im
    from professor.verify import verify
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.prefix).resolve()==ROOT/'.venv_nt10k','environment')
    put(sorted([dict(name=d.name,version=d.version) for d in im.distributions()],key=lambda d:d['name']),'environment',16)
    files=[*sorted(p for p in ROOT.glob('*.zip') if 'FINAL_SCIENTIFIC' not in p.name),EVENTS,DATA/'Final_Analysis_Dataset.csv',AUD/'verification/sec_candidates.csv',S/'private/document_inspection.csv',PRIOR/'signals.csv',PRIOR/'spans.csv',P/'predictions.csv',AU/'Test_Results.csv',*sorted(R.glob('*.csv')),F/'src/protocol.md']
    current=pd.DataFrame([dict(file=f.relative_to(ROOT).as_posix(),bytes=f.stat().st_size,sha256=digest(f)) for f in files])
    if (dirs[16]/'inputs.csv').exists():pd.testing.assert_frame_equal(current,tab('inputs',16))
    else:put(current,'inputs',16)
    rows=[]
    for f in files:
        if f.suffix=='.zip':
            with zipfile.ZipFile(f) as z:
                require(z.testzip() is None,'legacy CRC')
                rows.append(dict(file=f.name,files=len(z.namelist()),sha256=digest(f)))
    put(rows,'prior_archives',17)
    m=verify(ROOT/'NT10K_PROFESSOR_REQUESTED_ANALYSIS.zip')
    m['archived_pass']=read(AU/'Test_Results.csv').status.eq('passed').sum()
    put([m],'previous_proof',17);print(m)
if __name__=='__main__':lock()
