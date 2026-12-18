"""No vendor observations or texts in this suite."""
import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from src.ml.benchmarks import FULL
from src.ml.design import WHEN, MATURE, Y
from src.ml.extension import (CFG, GRID, choose, combined, dense_design, latent_design,
                              max_similarity, run_fold, template, window)
from src.ml.extension_audit import (NAMES, cluster_test, correct, evaluate_period,
                                    stratified)
from src.utils.core import KEY


def fixture():
    rng = np.random.default_rng(100)
    days = pd.date_range("2000-01-01", "2024-12-01", freq="MS")
    df = pd.DataFrame(rng.integers(0, 2, size=(len(days), len(FULL))), columns=FULL)
    df[KEY] = np.arange(len(df)).astype(str)
    df["gvkey"] = (df.index % 31).astype(str)
    df[WHEN] = days
    df[MATURE] = days + pd.Timedelta(days=28)
    df[Y] = rng.integers(0, 2, size=len(df))
    df["text"] = ["review issue and audit is incomplete " + chr(97+i%26)*3 + " " + chr(97+i//26)*3
                  for i in range(len(df))]
    df["shingles"] = df.text.map(template)
    df["at_boundary"] = False
    df.loc[2, "at_boundary"] = True
    return df


def test_template_jaccard_and_empty():
    texts = ["Costs in 2020 rose.", "short"]
    query = ["COSTS in 2019 rose", "costs in 2001 rose again", "short", ""]
    got = max_similarity(list(map(template, texts)), list(map(template, query)))
    np.testing.assert_allclose(got, [1., 2/3, 1., 0.])


def test_embargo_and_overlap_rules():
    frame = fixture()
    frame.loc[1, MATURE] = pd.Timestamp(2020, 1, 1) - pd.Timedelta(days=CFG["embargo_days"])
    frame.at[240, "shingles"] = frame.at[0, "shingles"]
    train, test, roles = window(frame, 2020, 2025)
    assert 1 not in train.index and 2 not in train.index
    assert roles.loc[2, "role"] == "boundary"
    assert test.loc[240, "similarity"] == 1 and not test.loc[240, "novel"]
    assert not set(train[KEY]).intersection(test[KEY])
    with pytest.raises(ValueError):
        window(frame, 2020, 2027)


def test_dense_preprocessing_does_not_move_on_later_outlier():
    frame = fixture()
    train, test = frame.iloc[:150], frame.iloc[150:].copy()
    x, z = dense_design(train, test)
    test.loc[170, "word_count"] = 1e9
    a, b = dense_design(train, test)
    np.testing.assert_allclose(x, a)
    np.testing.assert_allclose(z[:19], b[:19])
    assert b[20].max() < 10


def test_vocab_and_topics_isolated():
    train = fixture().text.iloc[:150]
    first = latent_design(train, pd.Series(["outrageous sentence"]))
    second = latent_design(train, pd.Series(["new words"]*30))
    assert first[-1] == second[-1]
    assert first[0][1].nnz == 0


def test_inference_matches_equal_size_cluster_mean_test():
    changes = np.array([1., 3., 5., 9.])
    result = cluster_test(changes, np.array(["a", "a", "b", "b"]))
    assert result["se"] == pytest.approx(2.5)
    assert result["df"] == 1
    out = correct(pd.DataFrame({"p":[.01, .1, np.nan]}))
    assert out.p_holm[0] == pytest.approx(.03)
    assert out.p_holm[1] == pytest.approx(.2)
    assert pd.isna(out.p_holm[2])


def test_synthetic_chronology_stacking_and_evaluation():
    df = fixture()
    with threadpool_limits(limits=1):
        folds = [run_fold(df, a, b) for a, b in [(2007,2010),(2010,2013),(2013,2016)]]
        selection, trials = choose(folds[:-1], 2013)
        assert len(trials) == sum(map(len, GRID.values())) * 2
        outer = run_fold(df, 2016, 2020, selection)
        scores, _ = combined(folds, outer, selection)
        assert scores[KEY].equals(outer.test[KEY])
        # Permuting evaluation outcomes must leave every held-out probability unchanged.
        outer.test[Y] = 1 - outer.test[Y]
        revised, _ = combined(folds, outer, selection)
        np.testing.assert_allclose(scores[NAMES], revised[NAMES])
        tables = evaluate_period(scores, 25)
        assert tables["metrics"].shape[0] == len(NAMES)
        extra = df.assign(ff12="7", at="62", provided_delay="11").set_index(KEY)
        errors = stratified(scores, extra, df[KEY].iloc[:100])
        assert errors.loc[errors.group.eq("year")].n.sum() == len(scores) * len(NAMES)
        with pytest.raises(ValueError):
            evaluate_period(pd.concat([scores, scores]), 2)
