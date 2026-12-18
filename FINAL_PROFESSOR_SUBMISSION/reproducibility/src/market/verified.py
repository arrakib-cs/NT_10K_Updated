"""Exploratory announcement CARs from attested evidence only."""
from bisect import bisect_right
import json
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from src.data.evidence import BASE, bundle, day, instant
from src.data.validated import VERIFIED
from src.market.study import daily_car
from src.utils.core import AUDIT, EVENTS, KEY, digest, require, save, strings

OUT = AUDIT / 'market_verified'
NY = ZoneInfo('America/New_York')
INPUTS = ('securities', 'market_events', 'sessions', 'returns', 'factors')
FACTORS = ['mkt_rf', 'smb', 'hml']
FIELDS = [KEY, 'notice_accession', 'security_id', 'session', 'start', 'end',
          'security_overlap', 'annual_overlap', 'annual_status_unknown', 'status',
          'missing_returns', 'missing_factors', 'car_market', 'car_ff3']


def calendar(sessions):
    s = sessions.sort_values('session')
    require(s.session.is_unique, 'Repeated session')
    days, closes = [], []
    for row in s.itertuples():
        a, b, current = instant(row.open_utc), instant(row.close_utc), day(row.session)
        require(a < b and current.weekday() < 5 and
                a.astimezone(NY).date() == current == b.astimezone(NY).date(),
                'Invalid session clock')
        if days:
            # The reviewed exchange calendar supplies holidays and special closures.
            # Longer outages need separate examination before using these windows.
            require((current - day(days[-1])).days <= 4 or
                    (days[-1], row.session) in {('2001-09-10', '2001-09-17'), ('2012-10-26', '2012-10-31')},
                    'Unresolved session gap')
        days.append(row.session)
        closes.append(b)
    return days, closes


def histories(links):
    for field in ['security_id', 'cik', 'gvkey']:
        for _, g in links.sort_values('valid_from').groupby(field):
            require(all(a < b for a, b in zip(g.valid_to, g.valid_from.iloc[1:])),
                    'Overlapping security history')
    return {k: list(g.itertuples()) for k, g in links.groupby('security_id')}


def daily_data(tables, days):
    returns = tables['returns'].rename(columns={'total_return': 'ret'}).copy()
    factors = tables['factors'].copy()
    require(not returns.duplicated(['security_id', 'session']).any() and factors.session.is_unique,
            'Duplicate daily observation')
    for frame, columns in [(returns, ['ret']), (factors, ['market', 'rf', *FACTORS])]:
        require(frame.session.isin(days).all(), 'Daily data outside session calendar')
        for col in columns:
            frame[col] = pd.to_numeric(frame[col], errors='raise')
            require(np.isfinite(frame[col]).all(), 'Nonfinite daily observation')
    require(returns.ret.ge(-1).all() and factors.market.ge(-1).all() and factors.rf.gt(-1).all(),
            'Invalid simple return')
    require(np.allclose(factors.market - factors.rf, factors.mkt_rf, rtol=0, atol=0.00015),
            'Inconsistent market excess return')
    return {k: g.set_index('session').ret for k, g in returns.groupby('security_id')}, factors.set_index('session')


def calculate(panel, tables):
    """Return one diagnostic per reviewed notice. Never use supplied vendor resolution dates."""
    days, closes = calendar(tables['sessions'])
    links = histories(tables['securities'])
    returns, factors = daily_data(tables, days)
    events = tables['market_events']
    require(panel[KEY].is_unique and events[KEY].is_unique and events.notice_accession.is_unique
            and set(events[KEY]) <= set(panel[KEY]), 'Duplicate or unknown event')
    indexed = panel.set_index(KEY)
    annual = {}
    for v in panel.loc[panel.annual_accession.ne('')].itertuples():
        annual.setdefault((v.gvkey, v.verified_cik), set()).add(bisect_right(closes, instant(v.annual_accepted_utc)))
    positions, results = {}, []
    for e in events.itertuples():
        v = indexed.loc[e.source_record_id]
        require(v.verified_cik and v.notice_accession and e.notice_accession == v.notice_accession
                and v.confidence in ('verified_original', 'verified_open'), 'Unverified notice')
        public = instant(e.public_at)
        require(public >= instant(v.notice_accepted_utc), 'Dissemination predates acceptance')
        t = bisect_right(closes, public)
        require(0 < t < len(days) and days[t] == e.session, 'Unconfirmed event session')
        start = min(v.notice_date, public.astimezone(NY).date().isoformat())
        require(e.session <= v.identity_valid_to, 'Expired notice identity')
        match = [m for m in links.get(e.security_id, []) if m.gvkey == v.gvkey and m.cik == v.verified_cik
                 and m.valid_from <= start and max(e.session, v.notice_date) <= m.valid_to]
        require(len(match) == 1, 'Unverified security on event date')
        positions.setdefault(e.security_id, []).append(t)
        info = dict(source_record_id=e.source_record_id, notice_accession=e.notice_accession,
                    security_id=e.security_id, session=e.session, start=-1, end=1,
                    annual_overlap=any(abs(t-j) <= 1 for j in annual.get((v.gvkey, v.verified_cik), set())
                                       if 0 < j < len(days)),
                    annual_status_unknown=not bool(v.annual_accession), status='incomplete_calendar')
        results.append((info, t))
        if t < 250 or t + 1 >= len(days):
            continue
        if (match[0].valid_from > days[t-250] or min(match[0].valid_to, v.identity_valid_to) < days[t+1]):
            info.update(status='insufficient_security_history')
            continue
        dates = days[t-250:t-29] + days[t-1:t+2]
        p = factors.reindex(dates).copy()
        p['ret'] = returns.get(e.security_id, pd.Series(dtype=float)).reindex(dates)
        p['t'] = list(range(-250, -29)) + [-1, 0, 1]
        info.update(missing_returns=int(p.ret.isna().sum()), missing_factors=int(p.market.isna().sum()))
        if info['missing_returns'] or info['missing_factors']:
            info.update(status='incomplete_daily_panel')
            continue
        design = np.column_stack([np.ones(221), p.iloc[:221][FACTORS]])
        if np.linalg.matrix_rank(design) != 4:
            info.update(status='factor_rank')
            continue
        a, b = daily_car(p, -1, 1), daily_car(p, -1, 1, FACTORS)
        require(np.isfinite([a, b]).all(), 'Nonfinite CAR')
        info.update(car_market=a, car_ff3=b, status='exploratory')
    for info, t in results:
        info['security_overlap'] = sum(abs(t-j) <= 2 for j in positions[info['security_id']]) > 1
    return pd.DataFrame([r for r, _ in results], columns=FIELDS)


def run():
    path = OUT / 'summary.json'
    output = OUT / 'notice_windows.csv'
    save(pd.DataFrame(columns=FIELDS), output)
    summary = dict(status='BLOCKED_DATA_REQUIRED', calculated=0, scope='Exploratory notice windows only')
    save(summary, path)
    try:
        tables = bundle()
        summary['rows'] = {k: len(tables[k]) for k in INPUTS}
        missing = [k for k in INPUTS if tables[k].empty]
        audit = AUDIT / '10_validated.json'
        if not (VERIFIED.exists() and audit.exists()):
            missing.append('10_validated')
        else:
            meta = json.loads(audit.read_text(encoding='utf-8-sig'))
            require(meta['panel_sha256'] == digest(VERIFIED) and meta['source_sha256'] == digest(EVENTS),
                    'Validated cohort fingerprint mismatch')
            summary.update(panel_sha256=meta['panel_sha256'], candidates=meta['rows'])
        summary['missing'] = missing
        if not missing:
            summary['manifest_sha256'] = digest(BASE / 'manifest.json')
            panel = strings(VERIFIED)
            result = calculate(panel, tables)
            save(result, output)
            summary.update(calculated=int(result.status.eq('exploratory').sum()),
                           coverage=result.status.value_counts().to_dict(),
                           flags={c: int(result[c].sum()) for c in FIELDS[6:9]},
                           no_market_event=len(panel)-len(result))
            if summary['calculated']:
                summary['status'] = 'EXPLORATORY_ONLY'
    except Exception as error:
        summary.update(status='BLOCKED_INVALID_EVIDENCE', error=str(error))
        raise
    finally:
        summary['output_sha256'] = digest(output)
        save(summary, path)
    print(summary)
