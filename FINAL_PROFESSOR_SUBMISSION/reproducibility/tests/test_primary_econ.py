"""Synthetic regression diagnostics for the exploratory complete-case models."""
import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits
from src.econometrics.primary import (
    TARGET, KEY, Registry, eligible, score, design, nested, feedback, fit, ame, _adjust)
from scipy.special import expit


def mock():
    rng=np.random.default_rng(794)
    n=240
    d=pd.DataFrame(dict(gvkey=np.arange(n)//4, notice_year=2002+np.arange(n)%4,
                        ff12=rng.choice(['X','Y','Z'],n),
                        C_raw=rng.random(n),T_raw=rng.random(n),I_raw=rng.random(n)))
    d[KEY]=[str(i) for i in range(n)]
    d[TARGET]=(rng.random(n)<.4+.2*d.T_raw).astype(float)
    d['provided_delay']=15+5*d[TARGET]
    d['log_days']=np.log1p(d.provided_delay)
    return score(d)


def test_primary_association_nested_and_cluster_checks():
    with threadpool_limits(limits=1):
        d=mock()
        reg=Registry()
        reg.core(d,False)
        a=_adjust(reg.estimates)
        pairs=nested(a)
        assert len(pairs)==5*12 and pairs.added_fit.min()>-1e-10
        assert pairs.groupby('spec').sample_sha256.nunique().eq(1).all()
        assert pairs.groupby('spec').added_component.value_counts().eq(4).all()
        assert pairs.p_holm.ge(pairs.p).all()
        assert max(r['max_se_discrepancy'] for r in reg.checks)<1e-6
        row=a.query("spec=='firm_FE' and model=='M1' and family=='composite'").iloc[0]
        dummy=pd.get_dummies(d[['gvkey','notice_year']].astype(str),drop_first=True,dtype=float)
        x=np.column_stack([np.ones(len(d)),dummy,d.M1])
        assert row.estimate==pytest.approx(np.linalg.lstsq(x,d[TARGET],rcond=None)[0][-1])
        assert row.firms==60 and row.n==240


def test_ame_cluster_delta_method_by_finite_difference():
    d=mock()
    x=design(d,False,extras=['M1'])
    m,v,df=fit(d[TARGET],x,d.gvkey,d.notice_year,'logit')
    result=ame(m,x,v,df,x.shape[1]-1)
    def average(b):
        p=expit(x@b)
        return (p*(1-p)).mean()*b[-1]
    b=m.params.to_numpy()
    g=np.array([(average(b+h)-average(b-h))/2e-6 for h in 1e-6*np.eye(len(b))])
    assert result['ame']==pytest.approx(average(b))
    assert result['ame_se']==pytest.approx(np.sqrt(g@v@g))


def test_diagnostic_rejects_quarterly_or_duplicate_event():
    d=pd.DataFrame({KEY:['a','b'],'FORM_FKEY':['NT 10-K','NT 10-Q']})
    with pytest.raises(ValueError,match='Annual'):
        eligible(d)
    with pytest.raises(ValueError,match='Ambiguous'):
        eligible(d.assign(source_record_id='same'))


def test_dynamic_arithmetic_audit_skips_gaps_and_ties():
    d=pd.DataFrame({KEY:list('abcde'),'gvkey':[1,1,1,1,1],
                    'T_raw':[1,.5,2/3,.5,.3],'T_n_all':[1,2,3,4,9],
                    'notice_date':['2002','2003','2004','2004','2005'],TARGET:[1,0,1,1,0]})
    out=feedback(d)
    assert out.eligible_consecutive_pairs.tolist()==[1,1]
    assert out.arithmetic_matches.tolist()==[1,1]
