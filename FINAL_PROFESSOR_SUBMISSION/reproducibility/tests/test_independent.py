from itertools import combinations
import numpy as np
import pandas as pd
import pytest
from scipy.special import expit
from scipy.sparse import csr_matrix
from src.econometrics.independent import label_bounds, metrics, holm, report, probability_change


def test_binary_error_bounds_by_enumeration():
    w=np.array([-.03,.2,-.1,.08])
    y=np.array([0,1,1,0])
    lo,hi=label_bounds(w,y)
    values=[]
    for k in range(len(y)+1):
        for indices in combinations(range(len(y)),k):
            trial=y.copy()
            trial[list(indices)] ^= 1
            values.append(w@trial)
        assert lo[k]==pytest.approx(min(values)) and hi[k]==pytest.approx(max(values))


def test_rank_ties_and_precision():
    scores=metrics(np.array([1,0,1,0]),np.array([.8,.8,.7,.2]))
    assert scores["roc_auc"]==pytest.approx(.625)
    assert scores["average_precision"]==pytest.approx((.5+2/3)/2)
    assert scores["tp"]==2 and scores["fp"]==1
    np.testing.assert_allclose(holm(pd.Series([.025,.01,np.nan,.03])),[.05,.03,np.nan,.05])


def test_explicit_firm_effects_and_probability_difference():
    d=pd.DataFrame(dict(gvkey=["a","a","b","b","c","c"],notice_year=[1,2]*3,
                        x=[0,1,0,1,0,1],y=[1,3,10,14,50,53]))
    fit=report(d,["x"],["gvkey"],"within","y",["x"])[0]
    assert fit["estimate"]==pytest.approx(3.)
    assert fit["se"]==pytest.approx(np.sqrt(2/9*1.5*5/2))
    x=csr_matrix([[1.,1.],[0.,1.]])
    assert probability_change(x,np.array([1.,.5]))==pytest.approx(expit(1.5)-expit(.5))