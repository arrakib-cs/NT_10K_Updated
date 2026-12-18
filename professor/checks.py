from .tables import *
from . import verify
from scipy.stats import rankdata
from xml.etree import ElementTree as ET
import io
def run():
    checks=[]
    def assert_close(name,x,y,tol=1e-8):
        x=np.asarray(x,float);y=np.asarray(y,float)
        require(np.allclose(x,y,rtol=0,atol=tol,equal_nan=True),name)
        checks.append(dict(check=name,comparisons=x.size,max_abs_difference=float(np.nanmax(abs(x-y))),passed=True))
    g=frame()
    require(g[KEY].is_unique and len(g)==7460 and g.verified_n.sum()==0,'identity')
    require(g.columns.drop('narrative_clean').tolist()==read(DATA/'Data_Dictionary.csv').variable.tolist(),'dictionary')
    require((g.prior_latest.fillna('')<g.notice_date).all(),'prior')
    assert_close('reliability',g['T'],g.prior_success/g.prior_n.replace(0,np.nan))
    assert_close('legacy shape',g.TIMELINESS_OLD[g.TIMELINESS_OLD.notna()],1-np.minimum(g.prior_periods[g.TIMELINESS_OLD.notna()],3)/3)
    assert_close('conditional',g.late,(g.provided_actual_date>g.conditional_end).astype(int))
    assert_close('nominal',g.old,((pd.to_datetime(g.provided_actual_date)-pd.to_datetime(g.nominal)).dt.days>15).astype(int))
    # Re-evaluate the denominator independently by prior date scans on the supplied panel.
    counts=[]
    for _,q in g.groupby('gvkey'):
        q=q.sort_values(['notice_date',KEY]);vv=q.to_dict('records')
        for now in vv:
            hist=[r for r in vv if r['report_period']<now['report_period']<=now['notice_date'] and r['report_period']<=r['notice_date']<now['notice_date']]
            matured=[r for r in hist if r['provided_actual_date']<now['notice_date']]
            yes=[r for r in matured if r['main'] and sum(t['report_period']==r['report_period'] for t in hist)==1 and sum(t['provided_actual_date']==r['provided_actual_date'] for t in matured)==1 and (pd.isna(r['accession']) or sum(t['accession']==r['accession'] for t in hist)==1)]
            counts.append([now['prior_n']-len(yes),now['prior_success']-sum(r['provided_actual_date']<=r['conditional_end'] for r in yes)])
    assert_close('window rescan',counts,np.zeros_like(counts))
    a,b=split(g,2020,2025,'CTI')
    held=pd.read_csv(P/'training_scaled_holdout.csv',dtype={KEY:str},float_precision='round_trip')
    for k,t in list(SETS.items())[1:]+[('Old',['C','TIMELINESS_OLD','I'])]:
        d=held[held.spec==k].set_index(KEY).loc[b[KEY]]
        x=a[list(t)];z=b[list(t)]
        l=x.min();span=x.max()-l
        u=((x-l)/span).mean(axis=1);v=((z-l)/span).clip(0,1).mean(axis=1)
        assert_close('training bounds '+k,d.scaled_score,((v-u.min())/(u.max()-u.min())).clip(0,1))
    for k,source in [('results','predictions'),('supplement','supplement_predictions')]:
        preds=pd.read_csv(P/(source+'.csv'),dtype={KEY:str,'gvkey':str},float_precision='round_trip')
        r=get(k).set_index('model')
        dif=[]
        for name,d in preds.groupby('model'):
            t=r.loc[name];p=d.p.to_numpy();y=d.y.to_numpy()
            require(fingerprint(d)==t.test_hash,'sample fingerprint')
            if t.scope=='matched':require(np.array_equal(y,b['old' if t.get('target')=='old' else 'late'].values),'outcome drift')
            wins=rankdata(p)[y==1].sum()-y.sum()*(y.sum()+1)/2
            dif.extend([wins/y.sum()/(len(y)-y.sum())-t.roc_auc,((p-y)**2).mean()-t.brier,(-np.where(y==1,np.log(p),np.log1p(-p))).mean()-t.log_loss])
        assert_close(source,dif,np.zeros(len(dif)))
    t=base_tables()
    with zipfile.ZipFile(TB/'Research_Tables.docx') as z:
        tree=ET.fromstring(z.read('word/document.xml'))
        tables=tree.findall('.//{'+word.W+'}tbl')
        require(len(tables)==18,'word table count')
        for i,(_,d,_) in enumerate(t,1):
            disk=pd.read_csv(TB/('Table_%02d.csv'%i),float_precision='round_trip',keep_default_na=False,na_values=[''])
            require(manuscript_table(disk)==manuscript_table(d),'csv rounding '+str(i))
            found=[v.text for v in tables[i-1].iter('{'+word.W+'}t')]
            require(found==sum(manuscript_table(d),[]),'Word table mismatch '+str(i))
    all_text=[]
    for f in D.rglob('*.docx'):
        with zipfile.ZipFile(f) as z:
            tree=ET.fromstring(z.read('word/document.xml'))
            all_text.extend([v.text for v in tree.iter('{'+word.W+'}t') if v.text])
    m=get('results').set_index('model')
    for name in ['matched.Ridge.A.M1','matched.Ridge.A.M0','matched.Strong.A.M1','matched.Strong.A.M0','matched.Characters.A.M6','matched.Words.A.M0']:
        require(f'{m.at[name,"log_loss"]:.5f}' in ' '.join(all_text),'report result '+name)
    require(len(list(FIG.glob('*.png')))==len(list(FIG.glob('*.svg')))==18,'figures')
    for f in FIG.glob('*.svg'):ET.parse(f)
    save(checks,'Independent_Recalculation',AU)
    print('Private checks',len(checks))
if __name__=='__main__':run()

