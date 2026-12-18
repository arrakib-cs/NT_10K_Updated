from .models import *
import zipfile
def run():
    records=[]
    def row(source,period,model,y,p):
        good=np.isfinite(p)&np.isfinite(y)
        y=np.asarray(y[good],int);p=np.asarray(p[good],float)
        if len(np.unique(y))!=2 or not len(p):return
        require(np.all((p>=0)&(p<=1)),'archived probabilities '+model)
        d=evaluate(y,p)
        records.append(dict(stage=source,period=str(period),model=model,**d))
    files=[('audit/extension/predictions',8),('next/private/matched_predictions',3),('study/private/expanded_predictions',3),('tables/benchmarks/predictions',5),('tables/ml/predictions',5),('tables/ml/earlier_predictions',5),('audit/primary/private_predictions',7),('submission/private/predictions',3)]
    for tag,start in files:
        z=pd.read_csv(ROOT/('output/'+tag+'.csv'),float_precision='round_trip')
        for label,r in (z.groupby('period') if 'period' in z else [('as stored',z)]):
            for col in z.columns[start:]:
                if col!='period':row(tag,label,col,r.late if 'late' in r else r.provisional_over_15,r[col])
    d=pd.read_csv(ROOT/'output/historical/ml/heldout_predictions.csv',float_precision='round_trip')
    for k in d.columns[3:]:row('historical','random',k,d.long_delay,d[k])
    q=pd.read_csv(OLD/'private/forecasts.csv',float_precision='round_trip')
    for k,r in q.groupby('model'):row('ordinal candidate','as stored',k,r.proxy,r.prediction)
    save(records,'archive_replay')
    past=ROOT/'NT10K_FINAL_PROFESSOR_SUBMISSION.zip'
    require(digest(past)=='c8cc62036bac4864ff57734369dfdf5511bda86b57c4dba67fc8fd24f95eec5c','frozen package')
    with zipfile.ZipFile(past) as z:
        require(z.testzip() is None,'CRC')
        for k,h in json.loads(z.read('PACKAGE_SHA256.json')).items():require(hashlib.sha256(z.read(k)).hexdigest()==h,'prior member')
        lineage=json.loads(z.read('15_Test_and_Verification_Evidence/lineage.json'))
        for k,h in lineage['inputs'].items():require(digest(ROOT/k)==h,'input '+k)
        for k,h in lineage['private_outputs'].items():require(digest(PRIOR/k)==h,'prior artifact '+k)
    print(len(records),'archival metrics')
if __name__=='__main__':run()

