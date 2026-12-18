"""Exploratory complete-case models. No label is a legal determination."""
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import t
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.sandwich_covariance import cov_cluster, cov_cluster_2groups
from threadpoolctl import threadpool_limits
from src.utils.core import CONFIG, KEY, AUDIT, EVENTS, TABLES, require, save

BASE = ['filing_expectation','reason_accounting','reason_audit','log_words','repeat_filer']
TARGET = 'provisional_over_15'


def stars(p):
    return '***' if p<.01 else '**' if p<.05 else '*' if p<.1 else ''


def fit(y, x, firm, year, model):
    """Within estimator partials out firm means from y AND all X including year indicators."""
    n=len(y)
    absorbed=0
    if model=='within':
        x=x-x.groupby(firm).transform('mean')
        y=y-y.groupby(firm).transform('mean')
        absorbed=firm.nunique()
    require(np.linalg.matrix_rank(x)==x.shape[1], 'Rank deficient design')
    if model in ('logit','PPML'):
        family=sm.families.Binomial() if model=='logit' else sm.families.Poisson()
        m=sm.GLM(y,x,family=family).fit(maxiter=150)
        require(m.converged, 'GLM did not converge')
    else:
        m=sm.OLS(y,x).fit()
    groups=pd.factorize(firm)[0]
    if model=='two_way':
        V=cov_cluster_2groups(m,groups,pd.factorize(year)[0])[0]
        df=min(firm.nunique(),year.nunique())-1
    else:
        V=cov_cluster(m,groups)
        if absorbed:
            V *= (n-x.shape[1])/(n-x.shape[1]-absorbed)
        df=firm.nunique()-1
    require(df>0,'Too few clusters')
    return m,V,df


def contrast(beta,V,df,weights,estimate=None):
    est=float(weights@beta) if estimate is None else float(estimate)
    variance=float(weights@V@weights)
    if variance<=0:
        return dict(estimate=est,se=np.nan,lower=np.nan,upper=np.nan,p=np.nan,stars='',note='nonpositive cluster variance')
    se=np.sqrt(variance)
    p=2*t.sf(abs(est/se),df)
    margin=t.ppf(.975,df)*se
    return dict(estimate=est,se=se,lower=est-margin,upper=est+margin,p=p,stars=stars(p),note='')


def firm_sign_test(y,x,firm):
    """Restricted wild score check. One random sign per firm's full contribution."""
    reduced=x.drop(columns='filing_expectation')
    xt=sm.OLS(x.filing_expectation,reduced).fit().resid
    yt=sm.OLS(y,reduced).fit().resid
    scores=(xt*yt).groupby(firm).sum().to_numpy()
    rng=np.random.default_rng(CONFIG['seed'])
    B=1999
    sims=rng.choice([-1.,1.],(B,len(scores)))@scores
    return dict(observed_score=float(scores.sum()),replicates=B,seed=CONFIG['seed'],
                p_two_sided=float((1+(abs(sims)>=abs(scores.sum())).sum())/(B+1)),
                groups=len(scores),assumption='independent symmetric firm scores conditional on controls and notice year')


def estimates(d):
    d=d.loc[d.eligible_econometrics.eq(1)].copy()
    d['log_words']=np.log1p(d.word_count)
    d['expect_x_repeat']=d.filing_expectation*d.repeat_filer
    d['over30']=d.provided_delay.gt(30).astype(int)
    d['log_delay']=np.log1p(d.provided_delay)
    d['missing_text']=d.narrative_status.ne('ok').astype(int)
    d['weekend_adjusted_proxy']=(pd.to_datetime(d.provided_actual_date)>
        ((pd.to_datetime(d.provided_deadline)+pd.offsets.BDay(0))+pd.Timedelta(days=15)+pd.offsets.BDay(0))).astype(int)
    specs=[]
    def spec(label,model='OLS',outcome=TARGET,terms=BASE,mask=None):
        specs.append((label,model,outcome,terms,d if mask is None else d.loc[mask]))
    spec('linear_probability')
    spec('logistic','logit')
    spec('firm_year','within',terms=BASE)
    spec('firm_calendar','two_way')
    spec('repeat_slopes',terms=BASE+['expect_x_repeat'])
    spec('days','OLS','provided_delay')
    spec('log_days','OLS','log_delay')
    spec('count_mean','PPML','provided_delay')
    spec('resolution_mean','PPML','provisional_resolution_days')
    spec('over_30',outcome='over30')
    spec('weekend_only',outcome='weekend_adjusted_proxy')
    spec('within_year_delay',mask=d.provided_delay.le(365))
    spec('ordinary_only',mask=d.annual_class.eq('ordinary'))
    spec('historical_only',mask=d.annual_class.eq('historical'))
    spec('exclude_crises',mask=~d.notice_year.isin(CONFIG['crisis_years']))
    for name,mask in [('pre_acceleration',d.report_period<'2003-12-15'),
                      ('phase_in',d.report_period.between('2003-12-15','2006-12-14')),
                      ('later_period',d.report_period>='2006-12-15')]:
        spec(name,mask=mask)
    spec('alternative_text',terms=BASE+['filing_negation','filing_conditional','reason_control','long_word_share'])
    spec('history',terms=BASE+['prior_nt_count','prior_observed_count'])
    spec('no_industry')
    spec('missing_indicator',terms=BASE+['missing_text'])
    spec('forecast_eligible',mask=d.eligible_prediction.eq(1))
    rows=[]
    ids=[]
    for label,model,outcome,terms,sub in specs:
        sub=sub.copy()
        if label=='missing_indicator':
            # Code a joint missing-text stratum; no financial/outcome imputation.
            sub.loc[sub.missing_text.eq(1),BASE[:-1]]=0
        frame=sub.dropna(subset=[outcome,*terms,'notice_year','gvkey'])
        if model=='within':
            frame=frame[frame.duplicated('gvkey',keep=False)]
        ids.append(frame[[KEY]].assign(spec=label))
        industry=model!='within' and label!='no_industry'
        fe=['notice_year']+(['ff12'] if industry else [])
        x=pd.concat([frame[terms],pd.get_dummies(frame[fe].astype(str),drop_first=True,dtype=float)],axis=1)
        if model!='within':
            x=sm.add_constant(x,has_constant='add')
        y=frame[outcome]
        m,V,df=fit(y,x,frame.gvkey,frame.notice_year,model)
        details=dict(spec=label,model=model,outcome=outcome,n=len(frame),excluded_from_base=len(d)-len(frame),
                     restriction_losses=len(d)-len(sub),missing_or_singletons=len(sub)-len(frame),
                     firms=frame.gvkey.nunique(),years=frame.notice_year.nunique(),df=df,
                     fixed_effects='+'.join(fe)+('+gvkey' if model=='within' else ''),
                     clustered='gvkey+notice_year' if model=='two_way' else 'gvkey',
                     design=' + '.join(terms),reference='t')
        unit=pd.DataFrame(np.eye(len(x.columns)),index=x.columns)
        for term in terms:
            rows.append(dict(**details,term=term,**contrast(m.params,V,df,unit.loc[term].values)))
        if label=='repeat_slopes':
            w=(unit.loc['filing_expectation']+unit.loc['expect_x_repeat']).values
            rows.append(dict(**details,term='expectation_repeat_total',**contrast(m.params,V,df,w)))
        if label=='logistic':
            hi=x.assign(filing_expectation=1).values
            lo=x.assign(filing_expectation=0).values
            a,b=expit(hi@m.params.values),expit(lo@m.params.values)
            gradient=((a*(1-a))@hi-(b*(1-b))@lo)/len(x)
            rows.append(dict(**details,term='average_probability_contrast',
                        **contrast(m.params,V,df,gradient,np.mean(a-b))))
        if label=='linear_probability':
            save(firm_sign_test(y,x,frame.gvkey),TABLES/'12_firm_sign_test.json')
    out=pd.DataFrame(rows)
    good=out.p.notna()
    out.loc[good,'p_holm']=multipletests(out.loc[good,'p'],method='holm')[1]
    return out,pd.concat(ids)


def run():
    frame=pd.read_csv(EVENTS,low_memory=False,dtype={'gvkey':str})
    with threadpool_limits(limits=1):
        est,ids=estimates(frame)
    save(est,TABLES/'12_estimates.csv')
    save(ids,AUDIT/'12_estimation_ids.csv')
    print(est[est.term.eq('filing_expectation')][['spec','n','estimate','se','p','p_holm']].to_string(index=False))
