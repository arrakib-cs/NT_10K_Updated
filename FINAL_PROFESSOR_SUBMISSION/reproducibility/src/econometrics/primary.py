"""Historical associations only. No object here is a forecasting transformation."""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import f
from statsmodels.stats.multitest import multipletests
from threadpoolctl import threadpool_limits

from src.econometrics.models import contrast, fit, TARGET
from src.utils.core import KEY, CONFIG, require, save


LAGS = ['lag_lnta','lag_ROA1','lag_leverage2at','lag_Cash2at','lag_altz','lag_tobq']
SETS = ('','CTI','CI','TI','CT','C','T','I')
HISTORY = ['T_1','T_3','T_5','T_all','T_decay']
MAIN = dict(LPM=TARGET, days='provided_delay', log_days='log_days', logit=TARGET, firm_FE=TARGET)
RAW = ['C_raw','T_raw','I_raw']


def sample_hash(d):
    return hashlib.sha256('\n'.join(sorted(d[KEY].astype(str))).encode()).hexdigest()


def eligible(panel):
    require(panel.index.is_unique and panel[KEY].is_unique and panel[KEY].notna().all(),
            'Ambiguous record keys')
    annual=panel.FORM_FKEY.astype('string').str.strip().str.upper().eq('NT 10-K')
    require(annual.fillna(False).all(),'Annual candidates required')
    cols=[KEY,'gvkey','notice_year','ff12','provided_delay',TARGET,'prior_last_delay',
          'repeat_filer','provisional_resolution_days','eligible_prediction','notice_date',
          'provisional_cutoff','T_n_all','word_count','prior_observed_count',*LAGS,*RAW,*HISTORY]
    d=panel.loc[pd.to_numeric(panel.eligible_econometrics).eq(1),cols].copy()
    for c in d.columns.difference([KEY,'gvkey','ff12','notice_date','provisional_cutoff']):
        d[c]=pd.to_numeric(d[c],errors='coerce').replace([np.inf,-np.inf],np.nan)
    require(d.provided_delay.ge(0).all() and d[TARGET].eq(d.provided_delay.gt(15)).all(),
            'Supplied nonnegative delay and >15 screen disagree')
    require(d.gvkey.notna().all() and d.gvkey.astype(str).str.strip().ne('').all()
            and d.notice_year.notna().all(), 'Incomplete group keys')
    d['log_days']=np.log1p(d.provided_delay)
    d['over30']=d.provided_delay.gt(30).astype(float)
    d['over60']=d.provided_delay.gt(60).astype(float)
    d['past_screen']=d.prior_last_delay.gt(15).astype(float).where(d.prior_last_delay.notna())
    d['log_words']=np.log1p(d.word_count)
    d['ff12']=d.ff12.fillna('').replace('','Unknown')
    return d


def score(d):
    from src.features.primary import fit_scores
    scores,_=fit_scores(d,d)
    require(scores.index.equals(d.index),'Score order changed')
    keys=['C','T','I','M1','M2','M3','M4','M5','M6','M7','M1_domain','M1_pca','M1_rank']
    require(np.isfinite(scores[keys]).all().all(),'Score undefined on complete sample')
    return d.join(scores[keys],validate='one_to_one')


def design(d,finance,within=False,extras=()):
    fe=['notice_year'] if within else ['notice_year','ff12']
    x=pd.get_dummies(d[fe].astype(str),drop_first=True,dtype=float)
    if not within:
        x.insert(0,'intercept',1.)
    if finance:
        # The lag prefix is unverified. Use ranks only for ex post conditioning.
        x=x.join(d[LAGS].rank(pct=True).add_prefix('pct_'))
    return x.join(d[list(extras)].astype(float))


def joint(m,v,df,R):
    coef=R@m.params.to_numpy()
    small=R@v@R.T
    require(np.linalg.matrix_rank(small)==len(R),'Singular cluster test')
    stat=float(coef@np.linalg.solve(small,coef)/len(R))
    return dict(wald_f=stat,df_num=len(R),df_den=df,p=f.sf(stat,len(R),df))


def ame(m,x,v,df,i):
    p=m.fittedvalues.to_numpy()
    w=p*(1-p)
    derivative=float(w.mean()*m.params.iloc[i])
    g=m.params.iloc[i]*((w*(1-2*p))@x.to_numpy())/len(x)
    g[i]+=w.mean()
    out=contrast(m.params,v,df,g,derivative)
    return {'ame':derivative,**{'ame_'+k:out[k] for k in ['se','lower','upper','p']}}


def recheck(m,x,y,firm,v,within,logit):
    """Recover binary GLM scores or linear normal equations and CR1 meat directly."""
    a=x.to_numpy()
    yy=y.to_numpy()
    groups,g=pd.factorize(firm)
    n,k=a.shape
    absorb=len(g) if within else 0
    if within:
        def center(z):
            means=np.zeros((len(g),z.shape[1]))
            np.add.at(means,groups,z)
            return z-(means/np.bincount(groups)[:,None])[groups]
        a=center(a)
        yy=center(yy[:,None]).ravel()
    mu=m.fittedvalues.to_numpy()
    err=yy-mu
    w=mu*(1-mu) if logit else np.ones(n)
    scores=np.zeros((len(g),k))
    np.add.at(scores,groups,a*err[:,None])
    bread=np.linalg.inv(a.T@(a*w[:,None]))
    influence=scores@bread
    alt=influence.T@influence*(len(g)/(len(g)-1))*((n-1)/(n-k-absorb))
    step=float(abs(bread@scores.sum(axis=0)).max())
    difference=float(abs(np.sqrt(np.diag(alt))-np.sqrt(np.diag(v))).max())
    require(step<1e-6 and np.allclose(alt,v,atol=1e-7,rtol=1e-5),'Regression audit mismatch')
    return step,difference


def _adjust(rows,column='p'):
    table=pd.DataFrame(rows)
    mask=table[column].notna()
    if mask.any():
        table.loc[mask,column+'_holm']=multipletests(table.loc[mask,column],method='holm')[1]
    return table


class Registry:
    def __init__(self):
        self.estimates=[]
        self.joints=[]
        self.sensitivity=[]
        self.checks=[]
        self.components=[]
        self.control_terms=[]

    def batch(self,d,finance,spec,y_col,models,category='core',extras=()):
        within=spec=='firm_FE'
        if within:
            d=d.loc[d.duplicated('gvkey',keep=False)].copy()
        X=design(d,finance,within,extras)
        y=d[y_col].astype(float)
        method='within' if within else ('logit' if spec=='logit' else 'OLS')
        fe='firm+year' if within else 'industry+year'
        info=dict(scope='exploratory_proxy',spec=spec,outcome=y_col,category=category,
                  controls='supplied_lags' if finance else 'calendar_industry',
                  extra_controls=' + '.join(extras),fe=fe,cluster='gvkey',n=len(y),
                  firms=d.gvkey.nunique(),years=d.notice_year.nunique(),sample_sha256=sample_hash(d),
                  fit_measure='McFadden' if method=='logit' else ('within_R2' if within else 'R2'))
        m0,v0,df=fit(y,X,d.gvkey,d.notice_year,method)
        def fit_value(m):
            return 1-m.llf/m0.llnull if method=='logit' else m.rsquared
        base=fit_value(m0)
        for family,model,terms in models:
            x=X.join(d[terms].astype(float))
            m,v,df=fit(y,x,d.gvkey,d.notice_year,method) if terms else (m0,v0,df)
            details=dict(**info,family=family,model=model,fit=fit_value(m),baseline_fit=base,
                         incremental_fit=fit_value(m)-base,df=df,terms='+'.join(terms))
            step,se_diff=recheck(m,x,y,d.gvkey,v,within,method=='logit')
            self.checks.append(dict(**details,max_update=step,max_se_discrepancy=se_diff))
            eye=np.eye(x.shape[1])
            if terms:
                R=eye[-len(terms):]
                self.joints.append(dict(**details,test='all_terms_zero',**joint(m,v,df,R)))
                if family=='separate' and len(terms)>1:
                    self.joints.append(dict(**details,test='equal_slopes',**joint(m,v,df,R[1:]-R[0])))
                if category=='heterogeneity':
                    self.joints.append(dict(**details,test='equal_group_slopes',**joint(m,v,df,R[1:])))
            dest=self.estimates if category=='core' else self.sensitivity
            if not terms:
                dest.append(dict(**details,term='baseline'))
            for c in (terms+[k for k in x.columns if k.startswith('pct_')] if category=='core' else terms):
                i=x.columns.get_loc(c)
                result=contrast(m.params,v,df,eye[i])
                scale=d[c].quantile(.75)-d[c].quantile(.25) if c in terms else x[c].quantile(.75)-x[c].quantile(.25)
                marginal=ame(m,x,v,df,i) if method=='logit' else {}
                row=dict(**details,term=c,**result,**marginal,iqr=scale,
                         iqr_change=scale*marginal.get('ame',result['estimate']))
                if c not in terms:
                    self.control_terms.append(row)
                else:
                    dest.append(row)

    def core(self,d,finance):
        models=[(family,'M'+str(i),list(subset) if family=='separate' else
                (['M'+str(i)] if i else []))
                for family in ['composite','separate'] for i,subset in enumerate(SETS)]
        for spec,y_col in MAIN.items():
            self.batch(d,finance,spec,y_col,models)
        for c in ['C','T','I','M1']:
            peers=[p for p in 'CTI' if c!='M1' and p!=c]
            x=design(d,finance,extras=peers)
            fitted=x.to_numpy()@np.linalg.lstsq(x,d[c],rcond=None)[0]
            residual=d[c]-fitted
            deviations=d[c]-d.groupby('gvkey')[c].transform('mean')
            ranges=d.groupby('gvkey')[c].agg(['min','max','size'])
            self.components.append(dict(term=c,controls='supplied_lags' if finance else 'calendar_industry',
                n=len(d),firms=len(ranges),repeat_clusters=int(ranges['size'].gt(1).sum()),
                varying_firms=int((ranges['max']-ranges['min']).gt(1e-10).sum()),
                within_ss_share=deviations.var()/d[c].var(),vif=d[c].var()/residual.var()))

    def sensitivity_grid(self,d,full):
        def check(category,spec,sample=d,variables=('M1',),outcome=TARGET,extras=(),finance=True):
            self.batch(sample,finance,spec,outcome,[('sensitivity',spec,list(variables))],category,extras)

        # Refit every window on the intersection, never substitute for missing histories.
        narrow=d.dropna(subset=HISTORY)
        for k in HISTORY:
            q=narrow.drop(columns=['C','T','I','M1','M2','M3','M4','M5','M6','M7',
                                   'M1_domain','M1_rank','M1_pca']).assign(T_raw=narrow[k])
            check('windows',k,score(q))
        for k in ['M1','M1_domain','M1_pca','M1_rank']:
            check('weighting',k,variables=[k])
        for k in 'CI':
            a=(d.C+d.I+d['T']+d[k])/4
            check('weighting','double_'+k,d.assign(alternative=(a-a.min())/(a.max()-a.min())),
                  variables=['alternative'])
        check('nonlinear','quadratic',d.assign(M1_sq=d.M1**2),['M1','M1_sq'])
        for name,y in [('severe_30','over30'),('severe_60','over60'),
                       ('post_notice_days','provisional_resolution_days')]:
            check('outcomes',name,outcome=y)
        check('outcomes','exclude_extremes',d.loc[d.provided_delay.le(365)])
        check('outcomes','exclude_crises',d.loc[~d.notice_year.isin(CONFIG['crisis_years'])])
        check('outcomes','future_cutoff',d.loc[d.eligible_prediction.eq(1)&
              (pd.to_datetime(d.notice_date)<pd.to_datetime(d.provisional_cutoff))])
        # Match the exact observations used by firm FE, including their pooled ranks.
        repeated=d.loc[d.duplicated('gvkey',keep=False)]
        for label in ['M1','M2','M6']:
            check('selection','pooled_repeated_'+label,repeated,[label])
        check('selection','no_finance_same_cases',finance=False)
        check('selection','length_and_history',extras=['log_words','prior_observed_count'])
        past=d.dropna(subset=['past_screen'])
        check('falsification','previous_delay_text_only',past,['M2'],'past_screen')
        check('falsification','today_text_given_previous',past,['M2'],extras=['past_screen'])
        def interactions(z,name,variable,group,main=()):
            flags=pd.get_dummies(group,dtype=float,drop_first=True,prefix='slope')
            mods=flags.mul(z[variable],axis=0)
            check('heterogeneity',name,z.join(mods),[variable,*mods.columns],extras=main)

        interactions(d,'industry','M1',d.ff12)
        interactions(d,'time','M1',pd.cut(d.notice_year,[1999,2009,2019,2024],labels=['00_09','10_19','20_24']))
        with_risk=d.assign(lower_Z=(d.lag_altz<d.lag_altz.median()).astype(float))
        interactions(with_risk,'distress','M1',with_risk.lower_Z,['lower_Z'])
        # M2 uses no history. Estimate it also for first observed filers without assigning T.
        repeat=full.dropna(subset=['C_raw','I_raw',*LAGS]).copy()
        ci=repeat[['C_raw','I_raw']]
        a=((ci-ci.min())/(ci.max()-ci.min())).mean(axis=1)
        repeat['M2']=(a-a.min())/(a.max()-a.min())
        interactions(repeat,'repeat_text_only','M2',repeat.repeat_filer,['repeat_filer'])


def feedback(d):
    # Arithmetic audit. No later T value is a regressor or an input to scoring.
    x=d.sort_values(['gvkey','notice_date',KEY])
    nxt=x.groupby('gvkey')[['T_raw','T_n_all','notice_date']].shift(-1)
    keep=(nxt.notice_date>x.notice_date)&nxt.T_n_all.eq(x.T_n_all+1)
    next_total=nxt.T_raw*nxt.T_n_all
    reconstructed=1-(next_total-x.T_raw*x.T_n_all)
    match=(reconstructed-x[TARGET]).abs().lt(1e-9)
    records=[]
    for value in [0,1]:
        mask=keep&x[TARGET].eq(value)
        records.append(dict(current_screen=value,eligible_consecutive_pairs=int(mask.sum()),
            firms=x.loc[mask,'gvkey'].nunique(),arithmetic_matches=int((mask&match).sum()),
            mean_change_in_T=(nxt.T_raw-x.T_raw).loc[mask].mean()))
    return pd.DataFrame(records)


def nested(estimates):
    rows=[]
    for _,g in estimates[estimates.family.eq('separate')].groupby(['controls','spec']):
        for i,left in enumerate(SETS):
            for j,right in enumerate(SETS):
                if set(left)<set(right) and len(right)==len(left)+1:
                    extra,=set(right)-set(left)
                    add=g.loc[g.model.eq('M'+str(j))&g.term.eq(extra)].iloc[0]
                    base=g.loc[g.model.eq('M'+str(i))].iloc[0]
                    require(add.sample_sha256==base.sample_sha256,'Unpaired observations')
                    rows.append(dict(add,restricted_model=base.model,added_component=extra,
                                     added_fit=add.fit-base.fit))
    return pd.DataFrame(rows)


def run(panel,out:Path):
    eligible_panel=eligible(panel)
    common=eligible_panel.dropna(subset=RAW)
    r=Registry()
    with threadpool_limits(limits=1):
        d=score(common.dropna(subset=LAGS))
        r.core(d,True)
        r.core(score(common),False)
        r.sensitivity_grid(d,eligible_panel)
    estimates=_adjust(r.estimates)
    require(estimates.groupby(['controls','spec']).sample_sha256.nunique().eq(1).all(),
            'Configuration sample drift')
    require(estimates.groupby(['controls','family','spec']).model.nunique().eq(8).all(),
            'Incomplete ablation design')
    require(estimates.incremental_fit.min()>-1e-8,'Non-nested fit')
    mask=estimates.ame_p.notna()
    estimates.loc[mask,'ame_p_holm']=multipletests(estimates.loc[mask,'ame_p'],method='holm')[1]
    for k,t in [('estimates',estimates),('sensitivity',_adjust(r.sensitivity)),
                ('joint',_adjust(r.joints)),('controls',_adjust(r.control_terms)),
                ('diagnostics',pd.DataFrame(r.components)),('feedback',feedback(d)),('nested',nested(estimates)),('checks',pd.DataFrame(r.checks))]:
        save(t,out/('econ_'+k+'.csv'))
    print('Exploratory association panels',len(eligible_panel),len(common),len(d),
          'CR1 checks',len(r.checks))
