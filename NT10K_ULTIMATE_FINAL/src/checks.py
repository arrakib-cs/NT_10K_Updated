"""Fail closed on identity, clocks, numerical, presentation and eligibility regressions."""
from .common import *
from sklearn.metrics import roc_auc_score,log_loss
from xml.etree import ElementTree as ET
import openpyxl
def run():
    rows=[]
    def check(name,ok,n,note=''):
        rows.append(dict(test=name,denominator=n,status='passed' if ok else 'failed',scope=note))
        if not ok:save(rows,'tests',20);raise AssertionError(name)
    v2();check('pinned Reporting V2 CRC and hashes',True,2)
    a=read(RAW);d=read(P/'NT10K_Master_All_Variables.csv')
    annual=a.FORM_FKEY.str.strip().str.upper().eq('NT 10-K')
    check('both forms preserved',a.shape==(19039,95) and annual.sum()==7460 and a.FORM_FKEY.str.strip().eq('NT 10-Q').sum()==11579,len(a))
    check('literal cell equality',d[a.columns].equals(a[annual].reset_index(drop=True)),d.shape[0]*95)
    check('unique source identities',d[KEY].is_unique and np.array_equal(num(d[KEY]),a.index[annual]+1),len(d))
    check('historical copy',digest(PROF)==digest(P/'Professor_Original_Replication.csv') and read(PROF).shape==(7393,151),7393)
    check('historical original columns',set(a)<=set(read(PROF)) and load('preservation').other_difference.sum()==0,7393*95)
    check('screen layer',read(P/'NT10K_Final_Scientific_Analysis.csv').equals(d[d.main=='True'].reset_index(drop=True)),5861)
    import sys
    sys.path.insert(0,str(ROOT/'output/professor/deps'))
    import pyarrow.parquet as pq
    for k in ['NT10K_Master_All_Variables','NT10K_Final_Scientific_Analysis']:
        z=pq.read_table(P/(k+'.parquet'))
        check(k+' parquet',z.num_columns==d.shape[1] and z.num_rows==(7460 if 'Master' in k else 5861),z.num_rows)
    m=matrix().set_index(KEY);g=panel().set_index(KEY)
    check('independent memberships',(m.flag__professor&m.flag__mapped_industry).sum()==7166 and m.flag__professor.sum()==7199 and m.flag__six.sum()==7231 and m.flag__mapped_industry.sum()==7198,len(m))
    check('missing SIC stays missing',m.ff12_verified.isna().all() and m[m.flag__archive].ff12_missing.sum()==33 and m.ff12_candidate.dropna().eq(m.loc[m.ff12_candidate.notna(),'ff12_original']).all(),len(m))
    h=m[m.flag__archive];y=h.DelayDays
    check('targets',y.gt(0).eq(h.delay_dum).all() and y.gt(y.quantile(.75)).eq(h.prof__exceed_ext).all() and y.gt(30).eq(h.Y4).all() and y.gt(y.median()).eq(h.Y2).all(),len(h))
    check('archived three inputs',np.allclose(mm(h[['prof__CREDIBILITY','prof__TIMELINESS','prof__INTEGRITY']].apply(mm).mean(axis=1)),h.prof__Trust_Score_EW),len(h))
    check('nominal adjusted transitions',h.old.sum()==3585 and h.late.sum()==2371 and (h.late!=h.old).sum()==1214,len(h))
    from submission.labels import roll,DAY
    from datetime import date
    check('conditional dates',all(str(roll(roll(date.fromisoformat(r.nominal))+15*DAY))==r.conditional_end and r.late==int(r.provided_actual_date>r.conditional_end) for r in g.itertuples()),len(g))
    hist=csv(P/'Historical_Timeliness_Evidence.csv',dtype={KEY:str,'earlier':str});u=hist[hist.used]
    check('prior clock',((u.mature_on<u.origin)&(u.prior_notice<u.origin)).all() and not u.duplicated([KEY,'period']).any() and u[KEY].ne(u.earlier).all(),len(u))
    rates=u.groupby(KEY).success.mean().reindex(g.index)
    check('prior outcomes and missing denominator',np.allclose(rates,g.T2,equal_nan=True) and g.T2.isna().equals(g.prior_n.eq(0)),len(g))
    check('no premature verification',m[['T6','T7','T8','Y8','Y9']].isna().all().all() and not tab('finances',2).authorized_for_prediction.any(),len(m))
    check('history continuity',m.prior_text_date.dropna().lt(m.loc[m.prior_text_date.notna(),'notice_date']).all() and not m.loc[m.prior_periods==0,'continuity'].notna().any(),m.continuity.count())
    z=g[g.complete];s=mm(z[list('CTI')].apply(mm).mean(axis=1))
    check('primary arithmetic',np.allclose(z.TS_PRIMARY,s) and np.allclose(s,z.TS_A),len(z))
    tr=g[g.matched_split=='development'];te=g[g.matched_split=='evaluation']
    check('embargo and cohort',tr.provided_actual_date.max()<'2019-12-25' and te.notice_date.min()>='2020-01-01' and len(te)==222 and te.late.sum()==66 and len(tr)==2049 and te.gvkey.nunique()==133,len(tr)+len(te))
    check('raw formula available',np.allclose(1-(m.nt_count-1).clip(0,3)/3,m.T0) and np.allclose((1-m.prior_periods.clip(0,3)/3).where(m.report_period<=m.notice_date),m.T1,equal_nan=True),len(m))
    check('additional SEC review',m.extra_pair_header.sum()==4 and load('collection_update').aligned.iloc[0]==8,8,'mechanical only')
    check('public financial screen',load('financial_gate').eligible_controls.sum()==0 and not load('prior_public_facts').authorized.any(),42)
    check('blinded packets',all(not list((V/'review'/k/'returns').glob('*.csv')) and all(zipfile.ZipFile(V/'review'/k/f'blinded_{j}.zip').testzip() is None for j in 'ABC') for k in ['pilot','probability','rare']),9)
    t=tab('models',10).set_index('model');p=tab('pairs',12);ds=tab('decisions',10)
    check('paired deltas',len(p)==3620 and all(t.at[r.model,'test_hash']==t.at[r.reference,'test_hash'] and abs(t.at[r.model,r.metric]-t.at[r.reference,r.metric]-r.delta)<1e-10 and r.valid==4000 for r in p.itertuples()),len(p))
    check('threshold policy',t.classification_metrics_threshold.eq(.5).all() and np.allclose(ds.classification_metrics_threshold,np.where(ds.policy.eq('default'),.5,ds.development_selected_threshold)),len(ds))
    preds=csv(P/'Final_Model_Predictions.csv',dtype={KEY:str})
    policies=ds.set_index(['model','policy'])
    for k,b in preds.groupby('model'):
        for policy in ['default','development']:
            r=policies.loc[k,policy];q=b.p>=r.classification_metrics_threshold
            assert (r.tn,r.fp,r.fn,r.tp)==tuple(np.bincount(b.y*2+q.astype(int),minlength=4))
    check('threshold confusion counts',len(ds)==1000,len(ds))
    check('five independent prediction metrics',len(t)==len(load('metric_absolute_errors'))==500 and load('metric_absolute_errors').iloc[:,2:].max().max()<1e-9,len(t)*5)
    ex=load('extra_models').set_index('model')
    for k,b in csv(P/'supplement_predictions.csv').groupby('model'):
        assert np.isclose(roc_auc_score(b.y,b.p),ex.at[k,'roc_auc']) and np.isclose(log_loss(b.y,b.p),ex.at[k,'log_loss'])
    check('additional probability models',len(ex)==80,len(ex))
    ed=load('ridge_edges')
    check('twelve edges and full comparison',ed.groupby(['family','metric']).size().eq(13).all() and len(ed)==130,len(ed))
    path=load('six_paths')
    check('six addition orders',path.groupby(['scope','algorithm','family','path']).step.sum().eq(6).all() and path.path.nunique()==6,len(path))
    q=m[m.flag__professor];r=load('replication').query("sample=='B complete cuts' and outcome=='Y6'").iloc[0]
    x=np.column_stack([np.ones(len(q)),q.prof__Trust_Score_EW,q[r.controls.split('|')],pd.get_dummies(q.year,drop_first=True),pd.get_dummies(q.ff12,drop_first=True)]).astype(float)
    check('independent historical least squares',abs(np.linalg.lstsq(x,q.Y6,rcond=None)[0][1]-r.estimate)<1e-9,len(q))
    from professor.models import BASE
    from sklearn.linear_model import LogisticRegression
    X=tr[BASE].fillna(tr[BASE].median());Z=te[BASE].fillna(tr[BASE].median())
    c=tr[list('CTI')];v=te[list('CTI')]
    j=((v-c.min())/(c.max()-c.min())).clip(0,1).mean(axis=1);i=c.apply(mm).mean(axis=1)
    X=X.assign(composite=mm(i));Z=Z.assign(composite=((j-i.min())/(i.max()-i.min())).clip(0,1))
    fit=LogisticRegression(C=.03,max_iter=3000).fit((X-X.mean())/X.std(ddof=0),tr.late)
    pred=fit.predict_proba((Z-X.mean())/X.std(ddof=0))[:,1]
    ref=preds[preds.model=='T2.Ridge.A.M1'].set_index(KEY).loc[te.index].p
    check('independent training-only M1 reconstruction',np.allclose(pred,ref,atol=1e-9,rtol=1e-8),len(te))
    c=load('car_models').query("sample=='supplied'").iloc[[0,1,2,3,5,7]]
    h=load('saved_event_study_regressions')
    check('six CAR regressions',np.allclose(c.estimate,h.Beta_Trust,atol=5.1e-6) and np.allclose(c.n,h.N),len(c))
    check('sheet CAR values',load('sheet_overlap').aligned_values.eq(7393).all(),7393*60)
    check('preserved issue status',load('issue_ledger').final_status.iloc[:96].equals(tab('issues',17).final_status),96)
    check('requirements evidence',all((U/r.result).exists() for r in load('requirements_trace').itertuples()),28)
    check('tables reopened and checked',load('workbook_proof').workbook.nunique()==29,load('workbook_proof').cells.sum())
    docs=load('documents')
    for r in docs.itertuples():
        f=next(U.glob('*/'+r.document));assert digest(f)==r.sha256
        with zipfile.ZipFile(f) as z:
            body=ET.fromstring(z.read('word/document.xml'));txt=' '.join(body.itertext())
            assert not re.search(r'\bcompany\b',txt,re.I)
            if r.document.startswith('02_'):
                assert all(f'{v:.4f}' in txt for v in load('ridge_grid').roc_auc)
                assert all(token in txt for token in ['0.286814','0.500000','0.5881','7,199','7,166','−0.2862','+0.8203','0.0461','0.00055'])
                media={int(Path(k).stem[1:]):k for k in z.namelist() if k.startswith('word/media/')}
                assert set(media)=={2,5,6,7,8,13,14,15,16,17,18,19,20,21,22}
                for j,k in media.items():assert z.read(k)==next(DIR[17].glob(f'{j:02}_*.png')).read_bytes()
    check('manuscript and report structure',len(docs)==16,len(docs))
    charts=load('figure_proof')
    check('source-linked figure hashes',len(charts)==22 and all(digest(DIR[17]/(r.figure+'.'+ext))==getattr(r,ext) for r in charts.itertuples() for ext in ['png','svg']),44)
    save(rows,'tests',20)
    print(len(rows),'checks passed')
if __name__=='__main__':run()
