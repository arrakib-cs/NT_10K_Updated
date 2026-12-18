"""Independent exploratory design diagnostics, never forecast features."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.econometrics.models import fit, contrast, BASE, TARGET
from src.utils.core import EVENTS, KEY, AUDIT, TABLES, save, digest, require

def diagnostic(d: pd.DataFrame, outcome: str, terms: list[str], name: str) -> dict:
    """Partial fit of the expectation cue, controlling for the same strata as phase 12."""
    fe=pd.get_dummies(d[['notice_year','ff12']].astype(str),dtype=float,drop_first=True)
    x=sm.add_constant(pd.concat([d[terms].astype(float),fe],axis=1),has_constant='add')
    y=d[outcome].astype(float)
    m,V,df=fit(y,x,d.gvkey,d.notice_year,'OLS')
    w=(x.columns=='filing_expectation').astype(float)
    reduced=x.drop(columns='filing_expectation')
    short=sm.OLS(y,reduced).fit()
    cue=sm.OLS(x.filing_expectation,reduced).fit()
    require(short.ssr>0 and cue.rsquared<1,'No residual variation')
    return dict(spec=name,outcome=outcome,n=len(x),firms=d.gvkey.nunique(),df=df,
                control_set=' + '.join(terms[1:]),r2=m.rsquared,partial_r2=1-m.ssr/short.ssr,
                incremental_r2=m.rsquared-short.rsquared,vif_cue=1/(1-cue.rsquared),
                **contrast(m.params,V,df,w))

def run():
    a=pd.read_csv(EVENTS,dtype={KEY:str,'gvkey':str},low_memory=False)
    require(a.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all() and a[KEY].is_unique,'Invalid candidates')
    a['log_words']=np.log1p(a.word_count)
    a['squared_log_words']=a.log_words**2
    d=a[a.eligible_econometrics.eq(1)].dropna(subset=BASE+[TARGET]).copy()
    previous=d.loc[d.prior_last_delay.notna() & d.prior_observed_count.gt(0)].copy()
    require(previous.repeat_filer.eq(1).all(),'Ambiguous first notice')
    previous['past_screen']=previous.prior_last_delay.gt(15).astype(int)
    terms=[t for t in BASE if t!='repeat_filer']+['prior_observed_count']
    results=[]
    ids=[]
    for data,y,cols,spec in [
            (d,TARGET,BASE,'reference'),
            (d,TARGET,BASE+['squared_log_words','reason_control','reason_operational','reason_external','reason_legal','reason_transaction'],'additional_problem_cues'),
            (previous,TARGET,terms,'prior_available'),
            (previous,TARGET,terms+['past_screen'],'control_previous'),
            (previous,'past_screen',terms,'past_outcome_placebo')]:
        results.append(diagnostic(data,y,cols,spec))
        ids.append(data[[KEY]].assign(spec=spec))
    r=pd.DataFrame(results)
    require(np.isfinite(r.p).all(),'Undefined diagnostic')
    r['holm_diagnostics']=multipletests(r.p,method='holm')[1]
    ref=pd.read_csv(TABLES/'12_estimates.csv').query("spec=='linear_probability' and term=='filing_expectation'").iloc[0]
    require(abs(ref.estimate-r.estimate.iloc[0])<1e-10 and ref.n==r.n.iloc[0],'Reference mismatch')
    save(r,TABLES/'independent/design_diagnostics.csv')
    save(pd.concat(ids),AUDIT/'independent/design_ids.csv')
    save(dict(status='EXPLORATORY_ONLY',family=len(r),n=len(d),prior_n=len(previous),dataset_sha256=digest(EVENTS)),
         AUDIT/'independent/design.json')
    print(r.to_string(index=False))

if __name__=='__main__':
    run()
