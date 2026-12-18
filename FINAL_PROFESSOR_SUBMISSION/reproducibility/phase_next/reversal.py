"""Descriptive decomposition of the repeated-firm panel. No causal or instrument claims."""
import pandas as pd
import numpy as np
from statsmodels.stats.multitest import multipletests
from src.econometrics.primary import eligible,design,fit,contrast,score,LAGS,TARGET,sample_hash
from src.features.primary import RAW
from src.utils.core import save,require,KEY,AUDIT

def split_cov(x,y,firm):
    x,y=pd.Series(np.asarray(x)),pd.Series(np.asarray(y))
    g=np.asarray(firm)
    x=x-x.mean();y=y-y.mean()
    xb=x.groupby(g).transform('mean');yb=y.groupby(g).transform('mean')
    rows=[]
    for k,a,b in [('pooled',x,y),('within',x-xb,y-yb),('between',xb,yb)]:
        rows.append(dict(part=k,xx=a@a,xy=a@b,share=(a@a)/(x@x),slope=(a@b)/(a@a),contribution=(a@b)/(x@x)))
    require(abs(rows[0]['slope']-rows[1]['contribution']-rows[2]['contribution'])<1e-9,'covariance identity')
    return rows

def residual(x,a):
    return a-x@np.linalg.lstsq(x,a,rcond=None)[0]

def run(panel,out):
    d=score(eligible(panel).dropna(subset=RAW+LAGS))
    r=d[d.duplicated('gvkey',keep=False)].copy().sort_values(['gvkey','notice_date',KEY])
    require(sample_hash(r)==pd.read_csv(AUDIT/'primary/econ_sensitivity.csv').query("spec=='pooled_repeated_M1'").iloc[0].sample_sha256,'different repeated rows')
    g=r.gvkey;y=r[TARGET]
    rows=[];parts=[];domain=[]
    def estimate(kind,X,Y,G,yr,terms,within=False):
        # Drop only redundant nuisance columns after differencing, never a focal regressor.
        from scipy.linalg import qr
        nuisance=X.drop(columns=terms)
        a=nuisance-nuisance.groupby(G).transform('mean') if within else nuisance
        q,b,p=qr(a.values,mode='economic',pivoting=True)
        rank=int((np.abs(np.diag(b))>1e-8).sum())
        X=X[list(nuisance.columns[p[:rank]])+terms]
        model,V,df=fit(Y,X,G,yr,'within' if within else 'OLS')
        for k in terms:
            w=(X.columns==k).astype(float)
            rows.append(dict(design=kind,term=k,n=len(Y),firms=G.nunique(),**contrast(model.params,V,df,w)))
    for within in [False,True]:
        X=design(r,True,within)
        kind='firm_year' if within else 'pooled'
        for terms in [['M1'],['M2'],['T'],['C','T','I']]:
            estimate(kind,X.join(r[terms]),y,g,r.notice_year,terms,within)
        if within:continue
        for name in ['M1','M2','T','C','I']:
            rx,ry=residual(X.values,r[[name,TARGET]].values).T
            parts.extend(dict(term=name,**v) for v in split_cov(rx,ry,g))
    # Same coefficient as FE when within and between terms for every control have separate slopes.
    X=design(r,True,True).join(r.M1)
    means=X.groupby(g).transform('mean')
    hybrid=(X-means).add_prefix('within_').join(means.add_prefix('mean_'))
    hybrid.insert(0,'const',1.)
    estimate('hybrid',hybrid,y,g,r.notice_year,['within_M1','mean_M1'])
    # Linear projection identity for the component contributions to each M1 coefficient.
    A=np.column_stack([np.ones(len(r)),r[['C','T','I']].values])
    coeff=np.linalg.lstsq(A,r.M1.values,rcond=None)[0]
    require(np.allclose(A@coeff,r.M1),'nonlinear support')
    for within in [False,True]:
        Z=design(r,True,within)
        V=r[[TARGET,'M1','C','T','I']]
        if within:
            Z=Z-Z.groupby(g).transform('mean')
            V=V-V.groupby(g).transform('mean')
        yy,xx,*facets=residual(Z.values,V.values).T
        for tag,v,w in zip('CTI',facets,coeff[1:]):
            domain.append(dict(design='firm_year' if within else 'pooled',component=tag,
                  loading=w,covariance_contribution=w*(v@yy)/(xx@xx)))
        require(abs(sum(t['covariance_contribution'] for t in domain[-3:])-xx@yy/(xx@xx))<1e-8,'projection drift')
    # Predetermined first T, held fixed. The T contribution is absorbed by firm effects.
    r['first_T']=r.groupby(g)['T'].transform('first')
    r['frozen_T_index']=r.M1+coeff[2]*(r.first_T-r['T'])
    for within in [False,True]:
        estimate('frozen_T_'+str(within),design(r,True,within).join(r.frozen_T_index),y,g,r.notice_year,['frozen_T_index'],within)
    dates=panel.set_index(KEY).outcome_available_date
    prev=r.groupby(g).shift(1)
    past=(prev.notice_date<r.notice_date)&prev[KEY].map(dates).fillna('').lt(r.notice_date)&prev[KEY].map(dates).fillna('').ne('')
    sub=r.loc[past].copy()
    sub['lag_y']=prev.loc[past,TARGET]
    sub['lag_T']=prev.loc[past,'T']
    sub['delayed_T_index']=sub.M1+coeff[2]*(sub.lag_T-sub['T'])
    sub['gap_years']=(pd.to_datetime(sub.notice_date)-pd.to_datetime(prev.loc[past,'notice_date'])).dt.days/365.25
    for terms in [['M1'],['delayed_T_index'],['M2','lag_T'],['M1','lag_y'],['M2','lag_T','lag_y']]:
        estimate('transition_'+'_'.join(terms),design(sub,True).join(sub[['gap_years',*terms]]),sub[TARGET],
             sub.gvkey,sub.notice_year,terms)
    # Backward first differences and a lagged-history sensitivity on three successive observed notices.
    both=past & past.groupby(g).shift(fill_value=False)
    aug=r.join(sub['delayed_T_index'])
    dx=design(r,True,True).join(aug[['M1','M2','T','delayed_T_index']]).groupby(g).diff()
    dy=y.groupby(g).diff()
    for t in ['M1','M2','T','delayed_T_index']:
        ctl=dx.drop(columns=['M1','M2','T','delayed_T_index']).loc[both].copy()
        ctl.insert(0,'intercept',1.)
        estimate('first_difference',ctl.join(dx[t]),dy[both],g[both],r.notice_year[both],[t])
    # T update coupling. Regress change in history on previous observed miss, controlling for starting T and exposure.
    sub['update']=sub['T']-sub.lag_T
    sub['inverse_count']=1/sub.T_n_all
    estimate('next_T_update',design(sub,True).join(sub[['lag_T','inverse_count','lag_y']]),sub['update'],sub.gvkey,sub.notice_year,['lag_y'])
    table=pd.DataFrame(rows)
    table['holm']=multipletests(table.p,method='holm')[1]
    save(table,out/'reversal_models.csv')
    save(pd.DataFrame(parts),out/'covariance_split.csv')
    save(pd.DataFrame(domain),out/'score_contributions.csv')
    return table

