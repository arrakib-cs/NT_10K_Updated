"""Only synthetic data enter tests of the obsolete historical code."""
import numpy as np
import pandas as pd
import pytest

from src.data.archive import legacy_score, minmax, old_selection
from src.data.historical_models import fit


def test_forensic_sample_is_annual_and_keeps_row_ledger():
    raw = pd.DataFrame({
        "FORM_FKEY":[" NT 10-k ", "NT 10-K", "NT 10-Q", "NT 10-K", "NT 10-K"],
        "nt_filed":[1]*5,"nt_10k":[1,1,0,1,1], "gvkey":[5]*5, "year":[2001]*5,
        "FILE_DATE":["5/1/2001","3/3/2001","1/1/2001","2/1/2001","3/3/2001"],
        "PE_DATE_NUM":["31-Jan-01","31-Dec-00","30-Sep-00","31-Dec-00","31-Dec-00"],
        "NARRATIVE_TEXT":["one","two","three",None,"five"],
    })
    original = raw.copy()
    keep, ledger = old_selection(raw)
    assert keep.source_record_id.tolist() == [2]
    assert ledger.source_record_id.tolist() == [1,2,4,5]
    assert ledger.historical_status.tolist() == ["collapsed_firm_year","retained","missing_text","collapsed_firm_year"]
    assert ledger.same_period_as_kept.tolist() == [False,True,True,True]
    pd.testing.assert_frame_equal(raw, original)


def test_archived_score_final_rescaling_with_tied_component():
    raw = pd.DataFrame({"CREDIBILITY":[.1,.2,.5], "TIMELINESS":[1,1,1], "INTEGRITY":[.2,.8,.6]})
    # Component sum before final scaling is .5, 1.75, 2 + 1/6.
    np.testing.assert_allclose(legacy_score(raw), [0, .75, 1])
    np.testing.assert_allclose(minmax(pd.Series([1.,1.])), [.5,.5])


def test_legacy_full_rank_clustered_ols_matches_known_effect():
    rng = np.random.default_rng(900)
    data = pd.DataFrame({"gvkey":np.repeat(np.arange(24),4), "year":np.tile([1,2,3,4],24),
                         "ff12":np.repeat(np.arange(24)%2,4), "x":rng.normal(size=96)})
    data["y"] = 7.5 + 3.2*data.x - 1.1*data.year + .3*data.ff12
    data.loc[4, "x"] = np.nan
    fitted = fit(data, "y", ["x"], [])
    assert fitted.nobs == 95
    assert fitted.params.x == pytest.approx(3.2)
    assert fitted.cov_type == "cluster"
