import numpy as np
import pandas as pd
import pytest
from src.features.primary import RAW,history,fit_scores,SETS,language
from src.ml.primary import EDGES,ALG,features,BASE,calibration
from src.utils.core import KEY

def fixture():
    return pd.DataFrame([[0,0,1],[1,0,0],[0,1,0],[1,1,1],[.5,.25,.75]],columns=RAW)

def test_all_primary_formulas():
    d=fixture()
    s,_=fit_scores(d,d)
    for k,subset in SETS.items():
        if not subset:assert k not in s
        else:
            mean=d[[c+'_raw' for c in subset]].mean(axis=1)
            np.testing.assert_allclose(s[k],(mean-mean.min())/(mean.max()-mean.min()))
    assert s.TS_PRIMARY.equals(s.M1)
    assert len(ALG)==12 and len(set(ALG))==12

def test_comparison_lattice():
    assert len(set(EDGES))==12
    assert set(EDGES)=={('M'+a,'M'+b,c) for c,edges in zip('TCI',[['06','54','73','21'],['05','64','72','31'],['07','52','63','41']]) for a,b in edges}

def test_bounds_and_unknown():
    d=fixture()
    a,b=fit_scores(d,pd.DataFrame([[12,-1,2],[1,np.nan,0]],columns=RAW))
    assert b.M1[0]==pytest.approx(a.M1[1]+.5)
    assert pd.isna(b.M1[1]) and np.isfinite(b.M2[1])
    pd.testing.assert_frame_equal(a,fit_scores(d,d)[0])
    with pytest.raises(ValueError):fit_scores(d.assign(T_raw=1),d)

def test_history_visibility_and_duplicate_key():
    d=pd.DataFrame({KEY:['a','b','c','d'],'FORM_FKEY':'NT 10-K','gvkey':'001',
       'report_period':['2000-06-01','2001-06-01','2002-06-01','2003-06-01'],
       'notice_date':['2000-08-01','2001-08-01','2002-08-01','2003-08-01'],
       'provided_actual_date':['2000-08-10','2002-08-01','2003-09-01','2003-08-20'],
       'provisional_over_15':['0','1','1','1'],'provided_delay':['10','366','396','19']})
    d['outcome_available_date']=d.provided_actual_date
    t=history(d)
    assert t.T_missing.tolist()==[1,0,0,0] and t.T_n_all.tolist()==[0,1,1,2]
    assert t.T_all[3]==.5 and np.isnan(t.T_1[3]) and t.T_decay[3]<.5
    with pytest.raises(ValueError):history(d.assign(FORM_FKEY='NT 10-Q'))
    with pytest.raises(ValueError):history(pd.concat([d,d]))
    d.loc[1,'report_period']=d.report_period[0]
    assert history(d).T_missing[3]==1

def test_holdout_isolation():
    d=fixture()
    for k in BASE:d[k]=np.arange(len(d))
    x,_=features(d,d)
    t=d*20
    pd.testing.assert_frame_equal(x,features(d,t)[0])

def test_screen_constructs():
    d=pd.DataFrame(dict(narrative_status=['ok','ok','missing'],filing_expectation=1,filing_negation=[0,1,0],
          withdrawal=0,candidate_date_status='relative_only',outstanding_work=1,remediation_action=1,
          progress=1,causal_topic=0,accountability=1))
    v=language(d)
    assert v.C_raw[:2].tolist()==[1,0] and v.I_raw[0]==pytest.approx(2/3)
    assert v.iloc[-1].isna().all()
    assert np.isnan(calibration(np.array([0,1]),np.array([.5,.5]))[0])

