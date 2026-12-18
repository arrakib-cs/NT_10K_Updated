"""Keep mechanical date scenarios separate from verified legal decisions."""
from datetime import date, timedelta
import re
import pandas as pd
from src.utils.core import require


def roll(date, closures):
    require(pd.notna(date) and hasattr(date,'weekday'), 'Missing calendar day')
    while date.weekday() > 4 or date in closures:
        date += timedelta(days=1)
    return date


def annual_deadlines(period, category, closures, *, eligible, relief_due=None):
    """Ordinary domestic annual case only. Caller must supply authenticated status,
    complete closure dates, Rule 12b-25 representations and any reviewed relief."""
    require(type(period) is date and (relief_due is None or type(relief_due) is date),'Expected calendar dates')
    require(closures is not None and all(type(v) is date for v in closures),'Invalid closure date')
    require(category in {'regular','accelerated','large'}, 'Unverified category')
    require(closures is not None and type(eligible) is bool, 'Calendar or eligibility missing')
    days = 90
    if category != 'regular' and period.isoformat() >= '2003-12-15':
        days = 75
    if category == 'large' and period.isoformat() >= '2006-12-15':
        days = 60
    statutory = roll(period+timedelta(days=days), closures)
    due = roll(relief_due, closures) if relief_due is not None else statutory
    require(relief_due is None or relief_due >= statutory,'Relief precedes due date')
    require(due >= statutory, 'Invalid relief override')
    nt_by = roll(due+timedelta(days=1), closures)
    extended = roll(due+timedelta(days=15),closures) if eligible else None
    return statutory, due, nt_by, extended


def verified_resolution(notice, actual, due, extended, end, promise=None):
    """Use only adjudicated, observed coverage. Unknown outcomes stay missing."""
    require(all(pd.notna(v) for v in (notice,due,end)) and
            all(v is None or pd.notna(v) for v in (actual,extended,promise)), 'Missing resolution date')
    require(extended is None or extended >= due, 'Extension earlier than deadline')
    require(promise is None or promise >= notice, 'Promise before notice')
    require(end is not None and end >= notice, 'Invalid observation window')
    require(actual is None or notice <= actual <= end, 'Actual outside observed window')
    last = actual if actual is not None else end

    def breach(cut):
        if cut is None or (actual is None and end <= cut):
            return None
        return last > cut

    return dict(duration=(last-notice).days, right_censored=actual is None,
                statutory_delay=None if actual is None else (actual-due).days,
                regulatory_breach=breach(extended if extended is not None else due),
                commitment_breach=breach(promise), outcome_available_date=actual)


def verified_link(row, identifiers, filings):
    """Use only adjudicated dated mappings and independent submissions data."""
    links = identifiers.loc[(identifiers.gvkey == row.gvkey) & identifiers.verified.eq(True)
                            & (identifiers.start <= row.notice_date) & (identifiers.end >= row.notice_date)]
    if len(links) != 1 or not re.fullmatch('[0-9]{1,10}',str(links.iloc[0].cik)) or int(links.iloc[0].cik)==0:
        return 'missing_or_ambiguous_link', None
    if pd.isna(row.report_period) or row.report_period>row.notice_date:
        return 'conflict',None
    pool = filings.loc[(filings.cik.astype(str).str.zfill(10) == str(links.iloc[0].cik).zfill(10)) & (filings.period == row.report_period)]
    nt = pool.loc[pool.form.eq('NT 10-K') & pool.filed.eq(row.notice_date)]
    annual = pool.loc[pool.form.isin(['10-K','10KSB','10-K405','10KSB40'])]
    if len(nt) != 1 or len(annual) != 1:
        return 'missing_or_multiple_filings', None
    n, a = nt.iloc[0], annual.iloc[0]
    if (not all(isinstance(s,str) and s.strip() for s in (n.accession,a.accession)) or
        not a.filed <= links.iloc[0].end or pool.form.eq('NT 10-K').sum()!=1 or
        pool.form.isin(['10-KT','10KT405','10-KT405']).any()):
        return 'conflict',None
    if 'accepted_raw' in pool and any(pd.notna(x) and x!='' for x in [n.accepted_raw,a.accepted_raw]):
        from src.data.evidence import instant
        try:
            if instant(a.accepted_raw)<=instant(n.accepted_raw):
                return 'conflict',None
        except ValueError:
            return 'conflict',None
    if not (n.accession and a.accession and n.accession != a.accession and a.filed >= n.filed
            and a.form == row.AC_FORM_FKEY and a.filed == row.provided_actual_date):
        return 'conflict', None
    return 'matched_candidate', (n.accession,a.accession)


def asof_financial(events, vintages):
    """Strictly prior release, using contemporaneous vintages only."""
    events=events.assign(notice_date=pd.to_datetime(events.notice_date).dt.as_unit('ns'))
    vintages=vintages.assign(published_at=pd.to_datetime(vintages.published_at).dt.as_unit('ns'),
                             period_end=pd.to_datetime(vintages.period_end).dt.as_unit('ns'))
    require(vintages[['gvkey','published_at']].notna().all().all()
            and not vintages.duplicated(['gvkey','published_at']).any(), 'Ambiguous publication')
    require((vintages.period_end <= vintages.published_at).all(),'Future financial period')
    return pd.merge_asof(events.sort_values('notice_date'),vintages.sort_values('published_at'),
                         by='gvkey',left_on='notice_date',right_on='published_at',
                         allow_exact_matches=False,direction='backward')


def history(frame):
    """No full-sample duplicate flags. Rebuild the visible period set at each notice."""
    records=[]
    for _, firm in frame.sort_values(['notice_date','source_record_id']).groupby('gvkey',sort=False):
        seen={}
        for row in firm.itertuples():
            prev=[[r for r in items if r.notice_date < row.notice_date] for p,items in seen.items()
                  if p!=row.report_period and items[0].notice_date < row.notice_date]
            known=[v[0] for v in prev if len(v)==1 and v[0].outcome_available_date < row.notice_date
                   and pd.notna(v[0].provisional_over_15)
                   and sum(r.provided_actual_date == v[0].provided_actual_date for group in prev for r in group)==1]
            known.sort(key=lambda r:(r.outcome_available_date,r.notice_date,r.source_record_id))
            promises=[v[0] for v in prev if len(v)==1 and pd.notna(v[0].commitment_breach)
                      and v[0].commitment_available_date < row.notice_date]
            legal=[v[0] for v in prev if len(v)==1 and pd.notna(v[0].regulatory_breach)
                   and v[0].legal_available_date < row.notice_date]
            n=len(known)
            records.append(dict(source_record_id=row.source_record_id,prior_nt_count=len(prev),
              repeat_filer=int(bool(prev)),history_days=(row.notice_date-min(v[0].notice_date for v in prev)).days if prev else 0,
              prior_observed_count=n,prior_mean_delay=sum(r.provided_delay for r in known)/n if n else None,
              prior_last_delay=known[-1].provided_delay if n else None,
              prior_proxy_over15_share=sum(r.provisional_over_15 for r in known)/n if n else None,
              prior_verified_breaches=sum(int(r.regulatory_breach) for r in legal) if legal else None,
              prior_commitments_observed=len(promises),
              prior_commitment_reliability=1-sum(int(r.commitment_breach) for r in promises)/len(promises) if promises else None))
            if pd.notna(row.report_period) and row.report_period<=row.notice_date:
                seen.setdefault(row.report_period,[]).append(row)
    return pd.DataFrame(records)
