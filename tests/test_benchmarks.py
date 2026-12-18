"""Chronological leakage and utility checks using synthetic records."""
import numpy as np
import pandas as pd
import pytest

from src.ml.benchmarks import (aligned_forecasts, calibration_diagnostics, numeric_matrix,
                               periods, text_matrix, utility)
from src.ml.design import WHEN, Y, MATURE
from src.utils.core import KEY


def test_inner_selection_and_calibration_disjoint():
    dates = pd.date_range("2004-01-01", "2024-12-31", freq="QS")
    frame = pd.DataFrame({KEY:np.arange(len(dates)),WHEN:dates,MATURE:dates+pd.Timedelta(days=95),
                          Y:np.arange(len(dates))%2})
    folds,(base,cal),(train,test),roles = periods(frame,2020,2025)
    assert len(folds) >= 2 and roles.outer.eq("pending_at_origin").any()
    assert base[MATURE].max()<cal[WHEN].min() and train[MATURE].max()<test[WHEN].min()
    for fit, valid in folds.values():
        assert fit[MATURE].max()<valid[WHEN].min()
        assert valid[MATURE].max()<cal[WHEN].min()
        assert not set(valid[KEY]) & set(cal[KEY])


def test_unknown_words_cannot_enter_vocabulary():
    x,z,v = text_matrix(["audit delay"]*4+["audit report"]*3,["newword"]*5+[""])
    assert "newword" not in v.vocabulary_ and z.nnz == 0
    assert x.shape[0]==7 and z.shape[0]==6


@pytest.mark.parametrize("gam",[True,False])
def test_out_of_range_predictions_do_not_move_training_basis(gam):
    x = pd.DataFrame({"word_count":[0,1,2,20,40,np.nan],"repeat_filer":[0,1,1,0,0,1]})
    probe = pd.DataFrame({"word_count":[3,4],"repeat_filer":[0,1]})
    other = pd.concat([probe,pd.DataFrame({"word_count":[1e9],"repeat_filer":[0]})])
    a,b = numeric_matrix(x,probe,list(x),gam)
    c,d = numeric_matrix(x,other,list(x),gam)
    np.testing.assert_allclose(a,c)
    np.testing.assert_allclose(b,d[:2])
    assert a.shape[1] > 2 if gam else a.shape[1]==2


def test_review_gain_uses_cost_odds_and_joint_weights():
    y,p = np.array([1,0,0,1]), np.array([.4,.6,.1,.75])
    weights = np.array([[1,1,1,1],[2,2,0,0]])
    score = utility(y,p,.4,weights)
    assert score["net_benefit"] == pytest.approx((2-2/3)/4)
    assert score["vs_all"] == pytest.approx((2/3)/4)
    assert score["review_rate"] == .75
    assert score["vs_all_low"] == pytest.approx(.025/6)
    with pytest.raises(ValueError):
        utility(y,p,1.,weights)


def test_constant_calibration_has_no_identifiable_slope():
    diag, bins = calibration_diagnostics(np.array([0,1]),np.array([.3,.3]))
    assert np.isnan(diag["calibration_slope"])
    assert diag["ece"] == pytest.approx(.2)
    assert bins.n.sum() == 2


def test_forecasts_must_align_on_more_than_sample_size():
    f = pd.DataFrame({KEY:["1","2"],"gvkey":["a","b"],WHEN:["x","y"],MATURE:["y","z"],
                      Y:[1,0],"Prior_Constant":[.4,.4]})
    old = f.assign(test=[.7,.2]).iloc[::-1]
    assert aligned_forecasts(f,old).test.tolist() == [.7,.2]
    with pytest.raises(ValueError):
        aligned_forecasts(f,old.assign(gvkey=["a","b"]))
    with pytest.raises(ValueError):
        aligned_forecasts(f,old.assign(Prior_Constant=.3))