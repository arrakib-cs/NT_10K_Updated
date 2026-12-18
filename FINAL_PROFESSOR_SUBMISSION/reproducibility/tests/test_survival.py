"""Synthetic notice cohorts only."""
import numpy as np
import pandas as pd
import pytest

from src.econometrics.survival import risk_cohort, kaplan_meier, clustered_intervals, repeat_cox


def fake_events():
    return pd.DataFrame([
        dict(FORM_FKEY="NT 10-K", gvkey=f"F{i}", event_id=f"E{i}", eligible_survival="1",
             verified_cik=str(1000+i), notice_accession=f"test-n{i}", repeat_filer=str(i % 2),
             notice_date="2024-04-01", observation_end=f"2024-04-0{day+1}" if censor else "2024-04-10",
             actual_filing_date="" if censor else f"2024-04-0{day+1}",
             right_censored=str(censor), annual_accession="" if censor else f"test-a{i}")
        for i, (day, censor) in enumerate([(0,0), (1,0), (1,1), (3,0), (4,1)])])


def test_verified_followup_only():
    events = fake_events()
    events["eligible_survival"] = "0"
    events["observation_end"] = ""
    events["provided_actual_date"] = "2024-04-01"
    assert risk_cohort(events).empty


@pytest.mark.parametrize(("col", "value"), [
    ("eligible_survival",""), ("notice_date", "2024-04-04"), ("observation_end", "2024-03-31"),
    ("actual_filing_date",""), ("actual_filing_date","2024-04-11"), ("right_censored","1"),
    ("notice_accession","test-n1"), ("annual_accession","test-a1"), ("verified_cik","not-verified"),
    ("FORM_FKEY","NT 10-Q"), ("event_id","E1"), ("competing_event","1")])
def test_invalid_eligible_data_stop(col, value):
    events = fake_events()
    events.loc[0,col] = value
    with pytest.raises(ValueError):
        risk_cohort(events)


def test_same_day_and_tied_censoring():
    cohort = risk_cohort(fake_events())
    risk = kaplan_meier(cohort)
    assert list(risk.day) == [0,1,3,4]
    assert list(risk.at_risk) == [5,4,2,1]
    assert list(risk.filings) == [1,1,1,0]
    assert list(risk.censored) == [0,1,0,1]
    assert np.allclose(risk.unresolved, [.8,.6,.3,.3])
    bands = clustered_intervals(cohort, risk, 7, draws=80)
    assert bands.iloc[0].bootstrap_supported == 80
    assert np.isnan(bands.iloc[-1].low_95)
    pd.testing.assert_frame_equal(bands,clustered_intervals(cohort, risk, 7, draws=80))


def test_all_censored_no_inferred_events():
    cohort = risk_cohort(fake_events().iloc[[2,4]])
    assert kaplan_meier(cohort).unresolved.eq(1).all()
    with pytest.raises(ValueError, match="distinct"):
        repeat_cox(cohort)


def test_cox_equally_timed_groups_and_early_censoring():
    # Same two risk profiles at each observed time, with groups swapped, imply HR=1.
    d = pd.DataFrame({"day":[0]+list(range(1,13))*2, "event":[0]+([1,1,0,1]*3)*2,
                      "gvkey":[f"f{i}" for i in range(25)], "event_id":range(25),
                      "repeat_filer":[1]+[0]*12+[1]*12})
    fit, residuals = repeat_cox(d)
    assert fit.loc[0,"hazard_ratio"] == pytest.approx(1)
    assert fit.loc[0,"hr_low_95"] < 1 < fit.loc[0,"hr_high_95"]
    assert fit.loc[0,"before_first_filing"] == 1
    assert len(residuals)==18
