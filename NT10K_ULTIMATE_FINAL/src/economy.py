from .common import *
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from scipy.stats import t as student
def fit(rows,d,label,y,terms,ctrl=(),fe=('year','ff12'),method='ols',cluster=True):
    cols=list(dict.fromkeys([y,'gvkey','year',*terms,*ctrl,*fe]))
    z=d[cols].dropna()
    x=sm.add_constant(pd.concat([z[[*terms,*ctrl]],*[pd.get_dummies(z[k],prefix=k,drop_first=True) for k in fe]],axis=1).astype(float))
    assert np.linalg.matrix_rank(x)==x.shape[1],label
    op=dict(cov_type='cluster',cov_kwds={'groups':z.gvkey},use_t=True) if cluster else {}
    fit=(sm.OLS(z[y],x) if method=='ols' else sm.GLM(z[y],x,family=sm.families.Binomial())).fit(**op)
    for k in terms:
        rows.append(dict(sample=label,outcome=y,term=k,n=len(z),firms=z.gvkey.nunique(),start=z.year.min(),end=z.year.max(),controls=compact(ctrl),FE=compact(fe),method=method,covariance='firm' if cluster else 'classical',estimate=fit.params[k],se=fit.bse[k],lower=fit.conf_int().loc[k,0],upper=fit.conf_int().loc[k,1],p=fit.pvalues[k],sample_hash=hashlib.sha256(compact(z.index).encode()).hexdigest()))
def export(rows,k,i):
    t=pd.DataFrame(rows);t['holm_table']=multipletests(t.p,method='holm')[1];save(t,k,i)
def econ(m):
    d=m[m.flag__professor].copy()
    d['legacy']=d.prof__Trust_Score_EW
    d['positive_days']=d.prof__delay_days_w
    now=[k+'_W_complete' for k in fin]+controls[-3:]
    raw=['prof__'+k for k in controls]
    lag='lag_tobq lag_leverage2at lag_Cash2at lag_capx2at lag_ROA1 lag_lnta lag_firm_age big4'.split()
    rows=[]
    for label,e,c in [('B complete cuts',d,now),('B raw',d,raw),('B prior cuts',d,[k+'_before_drop' for k in fin]+controls[-3:]),('B reported SIC',d[d.flag__prof_sic],now),('A available lags',m[m.flag__archive].assign(legacy=m.prof__Trust_Score_EW,positive_days=m.prof__delay_days_w),lag)]:
        for k in ['Y1','Y2','Y3','Y4','Y5','Y6','positive_days','Y7']:
            sub=e[e[k]>0] if k=='positive_days' else e
            fit(rows,sub,label,k,['legacy'],c)
            if k in ['Y1','Y3','Y7'] and label=='B complete cuts':fit(rows,sub,label,k,['legacy'],c,method='logit')
    z=m[m.flag__mapped_industry].copy();z['legacy']=z.prof__Trust_Score_EW
    z['ln_at']=np.log(z['at']);z['positive_days']=z.prof__delay_days_w
    for k in ['ROA1','leverage2at','tobQ']:z[k]=z[k].clip(*m.loc[m.flag__archive,k].quantile([.01,.99]))
    for k in ['Y1','Y3','Y5','Y6','positive_days']:
        fit(rows,z[z[k]>0] if k=='positive_days' else z,'07 six controls analogue',k,['legacy'],'ln_at ROA1 leverage2at tobQ firm_age big4'.split())
    fit(rows,d,'B components','Y6',['prof__CREDIBILITY','prof__TIMELINESS','prof__INTEGRITY'],now)
    export(rows,'replication',13)
    rows=[]
    d['size_high']=(d.LNTA>d.LNTA.median()).astype(int);d['roa_loss']=d.ROA1.lt(0).astype(int)
    d['z_low']=(d.altz<1.81).astype(float).where(d.altz.notna())
    d['repeat_nt']=d.prior_periods.gt(0).astype(int)
    s=m[m.complete].copy();s['post2010']=s.year.ge(2010).astype(int)
    for e,score,y,mods,ctrl in [(d,'legacy','Y6','prof__TRANSPARENCY prof__CONSISTENCY repeat_nt big4 size_high roa_loss z_low prof__NARRATIVE_COMPLEXITY',now),(s,'TS_PRIMARY','Y7','disclosure continuity complexity severity post2010',[])]:
        for k in mods.split():
            f=e[e.prior_periods>0].copy() if 'CONSISTENCY' in k else e.copy()
            f['interaction']=f[k]*f[score]
            fit(rows,f,'moderation '+k,y,[score]+([] if k in ctrl or k=='post2010' else [k])+['interaction'],ctrl)
        for a,b in e.groupby('ff12'):
            if len(b)>100:fit(rows,b,'industry '+str(a),y,[score],ctrl,fe=['year'])
    fit(rows,s,'standalone','Y7',['disclosure','complexity'])
    export(rows,'moderation',13)
    rows=[];rng=np.random.default_rng(1821)
    for e,score,y,c in [(d,'legacy','Y6',now),(s,'TS_PRIMARY','Y7',[])]:
        e=e.sort_values(['gvkey','year','notice_date'])
        by=e[~e.duplicated(['gvkey','year'],False)].set_index(['gvkey','year'])[score]
        for j in [1,-2]:
            key=pd.MultiIndex.from_arrays([e.gvkey,e.year+j])
            e['shifted']=by.reindex(key).values
            fit(rows,e,'exact year '+str(j),y,['shifted'],c)
        for k in ['Y1','Y5',y]:fit(rows,e,'reverse',score,[k],c)
        for group in [['year'],['year','ff12']]:
            e['permuted']=e.groupby(group)[score].transform(rng.permutation)
            fit(rows,e,'shuffle '+compact(group),y,['permuted'],c)
    export(rows,'placebos',13)
    for k in ['placebo_heterogeneity','10_robustness_pca','event_study_overall','event_study_by_tertile','event_study_regressions']:
        save(csv(A/'output/tables'/(k+'.csv')),'saved_'+k,14 if k.startswith('event') else 13)
def event(m):
    import openpyxl
    c=csv(D/'car_data.csv',dtype={'gvkey':str,'cusip8':str})
    assert not c.duplicated(['gvkey','year']).any()
    book=openpyxl.load_workbook(D/'car_merged.xlsx',read_only=True,data_only=True)
    data=book.active.iter_rows(max_row=len(c)+1,values_only=True)
    x=pd.DataFrame(data,columns=next(data));book.close()
    assert x.shape==c.shape
    car=[k for k in c if k.startswith('car_neg')]
    proof=[]
    for k in car:
        proof.append(dict(field=k,observed=c[k].count(),in_sheet=num(x[k]).count(),aligned_values=np.isclose(c[k],num(x[k]),equal_nan=True,atol=1e-10,rtol=1e-8).sum()))
    save(proof,'sheet_overlap',14)
    e=m[m.flag__archive].reset_index()[[KEY,'gvkey','year','notice_date','TS_PRIMARY','complete','C','I','T','cusip8','extra_pair_header']].rename(columns={'cusip8':'raw_cusip8'})
    e['professor_three']=m.loc[m.flag__archive,'prof__Trust_Score_EW'].values
    c=c.merge(e,on=['gvkey','year'],validate='1:1').set_index(KEY)
    assert len(c)==len(e)
    c['date_ok']=c.FILE_DATE.eq(c.notice_date)&c.date.eq(c.FILE_DATE)
    c['id_ok']=c.raw_cusip8.eq(c.cusip8)&c.cusip8.eq(c.cusip.str[:8])&c.permno.notna()
    c['duplicate_security']=c.duplicated(['permno','date'],False)&c.permno.notna()
    save([dict(field=k,n=c[k].count(),yes=c[k].sum() if c[k].dtype=='bool' else None) for k in ['date','permno','ret','date_ok','id_ok','duplicate_security',*car]],'car_coverage',14)
    stats=[];rows=[]
    for k in ['ROA1','tobQ','leverage2at']:c[k]=c[k].clip(*c[k].quantile([.01,.99]))
    for k in car:
        w=int(k.split('to')[1].split('_')[0])
        a=c.dropna(subset=[k])
        for name,b,score in [('supplied',a,'Trust_Score_EW'),('matched old',a[a.complete],'Trust_Score_EW'),('processed three',a[a.complete],'professor_three'),('matched new',a[a.complete],'TS_PRIMARY'),('date and security',a[a.complete&a.date_ok&a.id_ok&~a.duplicate_security],'TS_PRIMARY')]:
            if len(b)<20:continue
            for group,q in [('all',b),*b.groupby(pd.qcut(b[score],3,labels=['low','middle','high']),observed=True)]:
                val=q[k];res=sm.OLS(val,np.ones((len(val),1))).fit(cov_type='cluster',cov_kwds={'groups':q.gvkey},use_t=True)
                stats.append(dict(sample=name,benchmark=k[-1],window=w,group=group,n=len(q),firms=q.gvkey.nunique(),start=q.year.min(),end=q.year.max(),mean=val.mean(),se=res.bse.iloc[0],lower=res.conf_int().iloc[0,0],upper=res.conf_int().iloc[0,1]))
            if w in [1,2,5,10,30]:
                if name=='supplied':fit(rows,b,name,k,[score],'ROA1 tobQ leverage2at Cash2at capx2at LNTA big4 firm_age'.split(),['year'],cluster=False)
                else:fit(rows,b,name,k,[score],fe=['year'])
    save(stats,'car_windows',14);export(rows,'car_models',14)
    print(load('car_models').query("outcome=='car_neg1to1_v'")[['sample','n','estimate','se','p']])
if __name__=='__main__':
    m=matrix().set_index(KEY);econ(m);event(m)
