"""Artificial sessions and returns for software tests only."""
import json
import numpy as np
import pandas as pd
import pytest

from src.market import verified as market


def sample():
    dates = pd.bdate_range('2018-01-01', periods=260).strftime('%Y-%m-%d')
    t = 253
    opening = [d+'T09:30:00'+offset for d, offset in zip(dates,
        pd.bdate_range('2018-01-01', periods=260, tz='America/New_York').strftime('%z'))]
    sessions = pd.DataFrame(dict(session=dates, open_utc=pd.to_datetime(opening, utc=True).map(lambda x: x.isoformat()),
                                 close_utc=dates+'T21:00:00Z'))
    factors = pd.DataFrame(np.random.default_rng(5).normal(0, .005, (260, 3)), columns=market.FACTORS)
    factors = factors.assign(session=dates, market=factors.mkt_rf, rf=0.)
    returns = pd.DataFrame(dict(session=dates, security_id='S', total_return=factors.market.copy()))
    returns.loc[t+1, 'total_return'] += .02
    panel = pd.DataFrame([dict(source_record_id='1', notice_accession='A', verified_cik='C',
        confidence='verified_original', gvkey='G', notice_date=dates[t-1], identity_valid_to=dates[-1],
        notice_accepted_utc=dates[t-1]+'T20:59:00Z', annual_accession='B',
        annual_accepted_utc=dates[t+1]+'T18:00:00Z')])
    events = pd.DataFrame([dict(source_record_id='1', notice_accession='A', security_id='S',
        public_at=dates[t-1]+'T21:00:00Z', session=dates[t])])
    securities = pd.DataFrame([dict(security_id='S', gvkey='G', cik='C', valid_from=dates[0], valid_to=dates[-1])])
    return panel, dict(market_events=events, securities=securities, returns=returns, factors=factors,
                       sessions=sessions)


def test_next_session_and_known_annual_overlap():
    p, d = sample()
    row = market.calculate(p, d).iloc[0]
    assert row.annual_overlap and not row.security_overlap
    assert row.car_market == pytest.approx(.02) and row.car_ff3 == pytest.approx(.02)
    d['market_events']['public_at'] = p.notice_accepted_utc
    with pytest.raises(ValueError, match='session'):
        market.calculate(p, d)


def test_overlapping_windows():
    p, d = sample()
    dates = d['sessions'].session
    p = pd.concat([p, p.assign(source_record_id='2', notice_accession='X', notice_date=dates[255],
                               notice_accepted_utc=dates[255]+'T10:00:00Z', annual_accession='',
                               annual_accepted_utc='', confidence='verified_open')])
    m = d['market_events']
    d['market_events'] = pd.concat([m, m.assign(source_record_id='2', notice_accession='X',
                                   session=dates[255], public_at=dates[255]+'T13:00:00Z')])
    rows = market.calculate(p, d)
    assert rows.security_overlap.all() and rows.annual_status_unknown.tolist() == [False, True]


@pytest.mark.parametrize('table', ['returns', 'factors'])
def test_missing_daily_row_is_not_zero(table):
    p, d = sample()
    d[table] = d[table].drop(index=50)
    row = market.calculate(p, d).iloc[0]
    assert row.status == 'incomplete_daily_panel' and pd.isna(row.car_market) and pd.isna(row.car_ff3)
    assert row['missing_'+table] == 1


@pytest.mark.parametrize('table', ['sessions', 'securities', 'market_events', 'returns', 'factors'])
def test_no_ambiguous_join(table):
    p, d = sample()
    d[table] = pd.concat([d[table], d[table].iloc[:1]])
    with pytest.raises(ValueError):
        market.calculate(p, d)


@pytest.mark.parametrize('table,column,value', [
    ('market_events', 'public_at', '2000-01-01T12:00:00Z'),
    ('market_events', 'notice_accession', 'wrong'),
    ('securities', 'valid_to', '2018-02-01'),
    ('securities', 'cik', 'D'),
    ('returns', 'total_return', -1.2),
    ('factors', 'rf', 0.9),
])
def test_contradictions(table, column, value):
    p, d = sample()
    d[table].loc[0, column] = value
    with pytest.raises(ValueError):
        market.calculate(p, d)


def test_partial_history():
    p, d = sample()
    d['securities']['valid_from'] = d['sessions'].session[50]
    assert market.calculate(p, d).iloc[0].status == 'insufficient_security_history'


def test_no_inputs_and_bad_fingerprint(tmp_path, monkeypatch):
    for name, path in [('OUT', tmp_path / 'results'), ('AUDIT', tmp_path),
                       ('VERIFIED', tmp_path / 'panel.csv')]:
        monkeypatch.setattr(market, name, path)
    monkeypatch.setattr(market, 'bundle', lambda: {k: pd.DataFrame() for k in market.INPUTS})
    market.run()
    summary = market.OUT / 'summary.json'
    assert json.loads(summary.read_text())['status'] == 'BLOCKED_DATA_REQUIRED'
    market.VERIFIED.write_text('changed')
    (tmp_path / '10_validated.json').write_text('{"panel_sha256":"bad"}')
    with pytest.raises(ValueError, match='fingerprint'):
        market.run()
    assert json.loads(summary.read_text())['status'] == 'BLOCKED_INVALID_EVIDENCE'
