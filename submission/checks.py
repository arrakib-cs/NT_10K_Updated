"""Secondary checks using original keyed rows. Never export private input records."""
from .econ import *
from . import review
import zipfile
from unittest.mock import patch
from scipy.stats import t
def power():
    from study import report
    from TRUST_SCORE_V2 import review as legacy
    def emit(rows,k):
        d=pd.DataFrame(rows)
        pd.testing.assert_frame_equal(d,pd.read_csv(OLD/'results'/(k+'.csv')),check_dtype=False,atol=1e-13)
        save(d,k)
    with patch.object(report,'table',emit),patch.object(legacy,'save',emit):
        report.power();legacy.power()
def add(g):
    # Re-evaluate prior falsification concerns, retrospective only.
    s=g[g.main].dropna(subset=list('CTI')).copy()
    s['M1']=scores(s,'CTI')
    std=(s[list('CTI')]-s[list('CTI')].mean())/s[list('CTI')].std()
    _,sv,v=np.linalg.svd(std.values,full_matrices=False)
    weights=v[0]*np.sign(v[0].sum())
    s['PC1']=std.values@weights
    save([dict(zip('CTI',weights),variance=sv[0]**2/(sv@sv))],'PCA_loadings')
    s['log_days']=np.log1p(s.days_ordinary)
    s['over30']=(s.days_ordinary>30).astype(float)
    s['lead_M1']=s.groupby('gvkey').M1.shift(-1)
    mask=(s.groupby('gvkey').year.shift(-1)==s.year+1)&(s.groupby('gvkey').report_period.shift(-1)>s.report_period)
    s.loc[~mask,'lead_M1']=np.nan
    rows=[]
    for x,y in [('lead_M1','log_days'),('days_ordinary','M1'),('PC1','log_days'),('PC1','late'),('M1','over30'),('M1','log_days')]:
        d=s.dropna(subset=[x,y])
        X=fe(d);X[x]=d[x]
        m,V,df=fit(d[y],X,d.gvkey,d.year,'OLS')
        b=m.params.iloc[-1];se=np.sqrt(V[-1,-1])
        rows.append(dict(outcome=y,regressor=x,n=len(d),firms=d.gvkey.nunique(),b=b,se=se,p=2*t.sf(abs(b/se),df)))
    r=pd.DataFrame(rows);r['holm']=multipletests(r.p,method='holm')[1];save(r,'falsification')
    print(r.to_string(index=False))
    # Sample scaling and archival checks
    bds=[]
    for scope in ['matched','available']:
        for m,terms in SETS.items():
            a=s if scope=='matched' else g[g.main].dropna(subset=list(terms))
            if terms:
                score,_,par=transform(a,a,list(terms))
                bds.append(dict(scope=scope,m=m,n=len(a),mean=score.mean(),sd=score.std(ddof=1),floor=(score==0).mean(),ceiling=(score==1).mean(),**par))
    save(bds,'retrospective_bounds')
    cells=read(ROOT/'output/historical/table_cell_checks.csv')
    save(cells[cells.table.isin(['10_robustness_pca','placebo_heterogeneity','consistency_interaction','heterogeneity_nt_filer','TABLE_16_Event_Study'])],'legacy_replay')
    d=base()
    vals=get('financial_audit')
    more=[]
    for f in ['CURR_PRICE_CLOSE','CURR_TSO','CURR_TSO_MC','PRIORQU_TSO_MARKCAP','exchg','big4','IS_ACCEL_FILER']:
        more.append(dict(**{**vals.iloc[0].to_dict(),'variable':f,'period_scope':'vendor field, vintage unresolved','populated':d[f].ne('').sum(),'later_linked_period':np.nan}))
    save(pd.concat([vals[~vals.variable.isin([x['variable'] for x in more])],pd.DataFrame(more)]),'financial_audit')
    # Bounds conditional on retaining the earlier recorded four checks.
    z=pd.read_csv(OLD/'private/ordinal.csv')
    z=z[z.C4.isna()&z.I.notna()].copy()
    z['low']=z[['C1','C2','C3','C5']].sum(axis=1,min_count=4)/5
    z['high']=z.low+.2
    require(z.low.count()==1327,'C4')
    save(z.groupby('state').agg(n=('low','size'),lower_mean=('low','mean'),upper_mean=('high','mean')).reset_index(),'C4_bounds')
    # Commitment targets are observations of wording, no automatic eligibility or truth label.
    h=read(P/'claims.csv')
    h=h.merge(read(P/'labels.csv')[[KEY,'provided_actual_date','notice_date','original_supplied','SEC_lead']],on=KEY,validate='m:1')
    h['single']=~h.duplicated(KEY,keep=False)
    h['dated']=h.target.ne('')
    h['testable']=h.dated&h.single&(h.revision=='False')&(h.conditional=='False')&(h.original_supplied=='True')&h.kind.isin(['explicit','expectation'])
    h['provisional_met']=np.where(h.testable,(h.provided_actual_date<=h.target).astype(int),np.nan)
    h['verified_met']=''
    save(h,'commitment_audit',True)
    save(h.groupby('kind').agg(statements=('kind','size'),notices=(KEY,'nunique'),dated=('dated','sum'),testable=('testable','sum'),provisional_met=('provisional_met','sum')).reset_index(),'commitments')
    from .labels import date,term
    led=read(P/'inference_review.csv')
    samp=read(S/'private/sample_panel.csv')
    docs=read(S/'private/document_inspection.csv')
    require(len(docs)==847 and docs.document_sha.str.len().eq(64).all(),'collection')
    links=led[led.sec_pair=='True'].merge(samp[['cik','accession','annual_candidate','amended','period','notice_date']],on=['cik','accession'],validate='1:1',suffixes=('','_sec'))
    links=links.merge(docs[docs.role=='original'][['cik','notice_accession','accession','filed','form','document_sha','core_match']].rename(columns={'accession':'annual_candidate','notice_accession':'accession'}),on=['cik','accession','annual_candidate'],validate='1:1')
    require(len(links)==6,'overlap')
    result=[]
    for r in links.itertuples():
        p=date.fromisoformat(r.report_period)
        c=r.status_candidate
        coherent=c in ('accelerated','regular','large') and (c!='large' or p>=date(2005,12,15))
        result.append(dict(period_matches=r.period==r.report_period,notice_matches=r.notice_date==r.notice_date_sec,
            original_matches=r.filed==r.candidate_actual==r.provided_actual_date,core=r.core_match=='True',amended=r.amended=='True',
            cover_missing=c=='unknown',class_era_conflict=c=='large' and p<date(2005,12,15),
            term_supported_by_cover_screen=coherent and term(p,c)==float(r.inferred_days),representation_unknown=r.regulatory_box=='unknown',
            classification_changed=r.late!=r.inferred_late,signed=False))
    save(links,'inference_documents',True)
    d=pd.DataFrame(result)
    save([dict(test=k,yes=int(d[k].sum()),denominator=len(d)) for k in d],'inference_documents')
    return s
def recompute(s):
    results=[]
    def verify(name,n,error):
        require(np.isfinite(error) and error<1.e-8,name)
        results.append(dict(check=name,n=n,max_abs_error=error,status='passed'))
    def err(x,y):return float(np.max(np.abs(np.asarray(x)-np.asarray(y))))
    v=s[s.gvkey.duplicated(False)]
    e=get('econometrics')
    for kind in ['LPM','within']:
        x=pd.get_dummies(v[['year'] if kind=='within' else ['year','ff12']].astype(str),dtype=float,drop_first=True)
        x.insert(0,'score',v.M1)
        y=v.late.astype(float)
        if kind=='within':
            x=x-x.groupby(v.gvkey).transform('mean')
            y=y-y.groupby(v.gvkey).transform('mean')
        else:x['constant']=1.
        beta=np.linalg.lstsq(x.values,y.values,rcond=None)[0]
        vec=x.to_numpy()@np.linalg.inv(x.T@x)[:,0]
        cluster=((y-x.values@beta)*vec).groupby(v.gvkey).sum()
        G=len(cluster)
        se=np.sqrt(cluster.dot(cluster)*G/(G-1)*(len(v)-1)/(len(v)-x.shape[1]-(G if kind=='within' else 0)))
        r=e[(e['sample']=='reversal')&(e.model==kind)].iloc[0]
        verify(kind+' slope and issuer SE',len(v),err([beta[0],se],[r.estimate,r.se]))
    ml=get('ML');m=ml[ml.scope=='matched'].set_index('model')
    q=pd.read_csv(P/'predictions.csv',dtype={KEY:str,'gvkey':str},float_precision='round_trip')
    require(set(m.index)==set(q.columns[3:]) and m.test_hash.eq(fingerprint(q)).all() and m.train_hash.nunique()==1,'predictions')
    y=q.late.to_numpy()
    vals=[]
    for k,r in m.iterrows():
        p=np.clip(q[k].values,1e-12,1-1e-12)
        dif=p[y==1,None]-p[y==0]
        auc=(dif>0).mean()+.5*(dif==0).mean()
        vals.append(err([auc,(-np.log(np.where(y,p,1-p))).mean(),((p-y)**2).mean()],[r.roc_auc,r.log_loss,r.brier]))
    verify('raw probability AUC loss Brier',len(m),max(vals))
    pairs=get('ML_pairs')
    verify('paired point differences',len(pairs),max(abs(m.at[r.model,r.metric]-m.at[r.reference,r.metric]-r.estimate) for r in pairs.itertuples()))
    require(len(set(zip(pairs.model,pairs.reference,pairs.metric)))==len(pairs),'duplicate comparisons')
    for c in 'ABC':
        with zipfile.ZipFile(P/('blinded_'+c+'.zip')) as kit:
            f=read(kit.open('checks.csv'))
            require(not kit.testzip() and len(f)==2880 and f.case.nunique()==60 and f.rating.eq('').all(),'blank kits')
    v=read(P/'labels.csv')
    require(v[KEY].is_unique and v.extension_miss.eq('').all() and v.unresolved.eq('True').all(),'legal labels')
    verify('conditional arithmetic',len(v),err((v.provided_actual_date>v.conditional_end).astype(int),v.late.astype(int)))
    save(results,'recomputed')
def run():
    power()
    with threadpool_limits(1):recompute(add(frame()))
if __name__=='__main__':run()

