"""Synthetic, hand-checkable fixtures only. No research observations."""
import numpy as np
import pandas as pd
import pytest

from src.ml.design import MATURE, WHEN, Y, fit, partition
from src.ml.explain import trajectory_permutations
from src.ml.scoring import bootstrap_scores, cluster_weights, evaluate, intervals


def test_exact_cutoff_and_validation_maturity():
    notices = ["2009-01-01", "2009-02-01", "2009-03-01", "2010-01-01", "2010-02-01",
               "2011-03-01", "2012-01-01"]
    known = ["2009-01-02", "2009-03-02", "2010-01-01", "2010-02-01", "2010-02-02",
             "2013-01-01", "2012-02-01"]
    df = pd.DataFrame({WHEN: pd.to_datetime(notices), MATURE: pd.to_datetime(known),
                       Y: [0, 1, 1, 0, 1, 0, 1]})
    train, valid, role = partition(df, 2010, stop_year=2012, mature_before=2013)
    assert train.index.tolist() == [0, 1]
    assert valid.index.tolist() == [3, 4]
    assert role[2] == "pending_at_origin" and role[5] == "pending_at_selection"
    assert role[6] == "outside_window"


def test_train_only_imputation_and_scaling():
    train = pd.DataFrame({"x": [1., 2., 3., np.nan], Y: [0, 0, 1, 1]})
    model = fit(train, "L1", {"C": 1.}, ["x"], 5)
    transformed = model[:-1].transform(pd.DataFrame({"x": [1e6, np.nan]}))
    assert model[-1].penalty == "l1"
    assert model["impute"].statistics_[0] == 2.
    assert transformed[0, 0] > 1e5 and transformed[1, 0] == 0.


def test_clustered_ties_and_metrics_match_explicit_resamples():
    y = np.array([0, 1, 1, 0, 0, 1])
    p = np.array([.8, .8, .5, .2, .2, .4])
    firms = np.array(["a", "b", "c", "d", "a", "b"])
    weights = cluster_weights(firms, 50, 53)
    assert np.array_equal(weights[:, 0], weights[:, 4])
    scores = bootstrap_scores(y, p, weights)
    for row in scores.index[:8]:
        idx = np.repeat(np.arange(6), weights[row])
        ref = evaluate(y[idx], p[idx])
        for metric in scores:
            assert scores.at[row, metric] == pytest.approx(ref[metric])
    m = evaluate(y, p)
    assert (m["tn"], m["fp"], m["fn"], m["tp"]) == (2, 1, 1, 2)
    _, deltas = intervals({"a": scores, "b": scores}, {"a": m, "b": m}, [("a", "b")])
    assert (deltas[["estimate", "low", "high"]] == 0).all().all()
    with pytest.raises(ValueError):
        evaluate(y, [-1.] * len(y))


def test_permutation_preserves_firm_trajectories_and_calendar_year():
    df = pd.DataFrame({"gvkey": ["a", "b", "a", "b", "c"],
                       WHEN: pd.to_datetime(["2000", "2000", "2001", "2001", "2002"])})
    ix, n = trajectory_permutations(df, 12, 7)
    assert n == 4
    assert (ix[:, 4] == 4).all() and (ix[:, :2] + 2 == ix[:, 2:4]).all()
    assert (np.sort(ix, axis=1) == np.arange(5)).all()
