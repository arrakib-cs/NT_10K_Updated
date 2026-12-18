"""Only invented cohorts for verifying algorithms. Never mixed into study outputs."""
import numpy as np
import pandas as pd
import pytest

from src.econometrics.risks import (reviewed, training_history, incidence, temporal, person_days, score_bounds)


def panel():
    rows = []
    for i, (event, delay) in enumerate([(1,0),(1,1),(2,1),(0,1),(1,3),(0,4)]):
        stamp = f'2019-04-0{delay+1}'
        filed = event==1
        exit_ = event==2
        rows.append(dict(source_record_id=str(i+1), event_id=f'e{i}', gvkey=f'g{i}', verified_cik=str(i+1),
            FORM_FKEY='NT 10-K', notice_date='2019-04-01', report_period='2018-12-31',
            notice_accession=f'9999999999-19-00000{i}', notice_accepted_utc='2019-04-01T15:00:00Z',
            actual_filing_date=stamp if filed else '', annual_accession=f'9999999999-19-00001{i}' if filed else '',
            annual_accepted_utc=stamp+'T17:30:00Z' if filed else '', outcome_available_date=stamp if filed else '',
            confidence='verified_original' if filed else 'verified_open', identity_valid_to='2019-05-01',
            observation_end=stamp, right_censored='' if exit_ else str(int(not filed)),
            competing_event=str(int(exit_)), competing_type='merger' if exit_ else 'none',
            competing_date=stamp if exit_ else '', duration_days=str(delay), eligible_survival='0',
            blind_id='', unconditional_target='', explicit_commitment='', commitment_date='', adjudicated_date='',
            commitment_breach='', commitment_available_date='', effective_due='', extended_deadline='',
            regulatory_breach='', legal_available_date=''))
    return pd.DataFrame(rows)


def test_ties_competing_censoring_and_reproducibility():
    c, _ = reviewed(panel())
    risk = incidence(c,draws=60)
    assert risk.at_risk.tolist() == [6,5,2,1]
    np.testing.assert_allclose(risk.filing_cif,[1/6,2/6,7/12,7/12])
    np.testing.assert_allclose(risk.competing_cif,[0,1/6,1/6,1/6])
    np.testing.assert_allclose(risk.unresolved,[5/6,.5,.25,.25])
    assert pd.isna(risk.filing_hi.iloc[-1])
    pd.testing.assert_frame_equal(risk,incidence(c,draws=60))


def test_no_followup_does_not_become_censoring():
    p = panel().iloc[:1].assign(competing_event='',competing_type='',duration_days='',right_censored='',
                               observation_end='')
    cohort, clocks = reviewed(p)
    assert cohort.empty and clocks.iloc[0].annual_accepted_utc.endswith('17:30:00Z')


@pytest.mark.parametrize('idx,field,value',[
    (0,'annual_accepted_utc','2019-04-01T12:00:00Z'),
    (0,'annual_accession',''),
    (0,'confidence','verified_open'),
    (1,'FORM_FKEY','NT 10-Q'),
    (1,'notice_accession','9999999999-19-000000'),
    (2,'competing_date','2019-04-03'),
    (2,'right_censored','1'),
    (2,'actual_filing_date','2019-04-02'),
    (3,'identity_valid_to','2019-04-01'),
    (3,'duration_days','2'),
    (3,'observation_end',''),
    (4,'regulatory_breach','1'),
    (4,'commitment_date','2019-04-03'),
])
def test_invalid_history(idx,field,value):
    p = panel()
    p.loc[idx,field] = value
    with pytest.raises(ValueError):
        reviewed(p)


def test_filing_clock_and_commitment_error_are_distinct():
    p = panel().iloc[[4]].assign(blind_id='x',unconditional_target='1',explicit_commitment='1',
            commitment_date='2019-04-02',adjudicated_date='2019-04-02',commitment_breach='1',
            commitment_available_date='2019-04-03')
    _, clocks = reviewed(p)
    assert clocks.iloc[0].forecast_error_days==2
    assert clocks.iloc[0].forecast_error_available_day=='2019-04-04'
    assert clocks.iloc[0].commitment_status_day=='2019-04-03'
    with pytest.raises(ValueError, match='classification'):
        reviewed(p.assign(commitment_available_date='2019-04-02'))


def test_temporal_freeze_and_landmark_eligibility():
    c, _ = reviewed(panel())
    past = c.assign(notice_date='2019-12-30')
    later = c.assign(notice_date='2020-01-01',source_record_id=lambda d: 'new'+d.source_record_id)
    train, truncated = training_history(pd.concat([past,later]),2020)
    assert len(train)==6 and truncated==2
    assert train.day.tolist()==[0,1,1,1,1,1] and train.event.tolist()==[1,1,2,0,0,0]
    x,y = person_days(train,1)
    assert x.shape==(11,2) and np.bincount(y).tolist()==[8,2,1]
    future = pd.concat([c,later])
    scores, members = temporal(future,origins=[2020],windows=[(0,3),(2,3)])
    assert scores.at_risk.tolist()==[6,2]
    assert scores.censored_early.tolist()==[1,0]
    assert scores.predicted.between(0,1).all() and (scores.brier_low<=scores.brier_high).all()
    assert members.loc[members.role.eq('test'),'source_record_id'].str.startswith('new').all()
    future.loc[future.notice_date.eq('2020-01-01'),'event']=0
    revised, _ = temporal(future,origins=[2020],windows=[(0,3),(2,3)])
    np.testing.assert_allclose(revised.predicted,scores.predicted)


def test_unknown_labels_are_bounded():
    rows = pd.DataFrame(dict(event=[0,0,1,2],day=[1,2,2,2]))
    out = score_bounds(rows,np.array([.8,.1,.7,.2]),2)
    assert out['rate_low']==.25 and out['rate_high']==.5
    assert out['brier_low']==pytest.approx((.04+.01+.09+.04)/4)
    assert out['brier_high']==pytest.approx((.64+.01+.09+.04)/4)
