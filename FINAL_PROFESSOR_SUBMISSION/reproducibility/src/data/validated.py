"""Reviewed evidence overlay. The frozen proxy cohort and original fields never change."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from src.data.calendar_review import conditional
from src.data.evidence import bundle, day, instant
from src.data.timing import verified_resolution
from src.utils.core import ROOT, EVENTS, INTERIM, AUDIT, KEY, save, strings, require, checked_join, digest

VERIFIED=ROOT/'data/processed/10_validated.csv'
NY=ZoneInfo('America/New_York')


def maturity(cut,actual,end):
    """Close of covered day in New York. Actual filing time is used when observed."""
    if actual and actual<=cut:
        return actual.isoformat()
    if actual or (end and end>cut):
        return (cut+timedelta(days=1)).isoformat()
    return ''


def overlay(d,links,financial,human,review):
    require(d[KEY].is_unique and d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'Annual cases only')
    keep=[KEY,'event_id','gvkey','FORM_FKEY','notice_date','report_period','repeat_filer']
    base=checked_join(checked_join(d[keep],links),financial)
    require(set(human[KEY])<=set(base[KEY]) and human[KEY].is_unique,'Unknown human case')
    # Human labels are retrospective validation fields. Retain the adjudicated target separately.
    base=base.merge(human.rename(columns={'commitment_date':'adjudicated_date'}),on=KEY,
                    how='left',validate='1:1').fillna('')
    tables={}
    for name in ('deadlines','observation','commitments'):
        require(set(review[name][KEY])<=set(base[KEY]),name+' has unknown key')
        tables[name]={r.source_record_id:r for r in review[name].itertuples()}
    values=[]
    for r in base.itertuples():
        k=r.source_record_id
        rule,obs,promise=(tables[x].get(k) for x in ('deadlines','observation','commitments'))
        info=dict(statutory_deadline='',effective_due='',extended_deadline='',statutory_delay='',
            regulatory_breach='',legal_available_date='',commitment_date='',commitment_breach='',
            commitment_available_date='',observation_end='',right_censored='',competing_event='',
            competing_date='',competing_type='',duration_days='',eligible_survival=0,eligible_verified_outcome=0,
            outcome_available_date='',eligible_strict_prediction=0)
        values.append(info)
        for record in [rule,obs,promise]:
            if record:
                require(r.verified_cik and r.notice_accession and record.notice_accession==r.notice_accession,
                        f'Unverified or mismatched notice {k}')
        notice=day(r.notice_date)
        actual=day(r.actual_filing_date) if r.actual_filing_date else None
        if actual:
            require(r.annual_accession and r.notice_accession and actual>=notice and
                    instant(r.annual_accepted_utc)>instant(r.notice_accepted_utc),'Invalid verified resolution')
            info['outcome_available_date']=r.actual_filing_date
        end=None
        competing=False
        if obs:
            end=day(obs.observed_through)
            require(obs.complete_since_notice=='1' and notice<=end<datetime.now(NY).date()
                    and (actual or end<=day(r.identity_valid_to)) and (not actual or actual<=end),
                    'Unsupported follow-up window')
            require(obs.competing_type in {'none','deregistration','liquidation','merger','other_reviewed'},
                    'Unknown exit reason')
            competing=obs.competing_type!='none'
            if competing:
                require(not actual and notice<=day(obs.competing_date)<=end,'Contradictory competing event')
                horizon=day(obs.competing_date)
            else:
                require(not obs.competing_date,'Unexpected competing date')
                horizon=actual or end
            info.update(observation_end=obs.observed_through,competing_event=int(competing),
                competing_type=obs.competing_type,competing_date=obs.competing_date,
                right_censored='' if competing else int(not actual),duration_days=(horizon-notice).days,
                eligible_survival=int(not competing))
        if rule:
            statutory,due,extended=conditional(rule,r)
            info.update(statutory_deadline=statutory.isoformat(),effective_due=due.isoformat(),
                extended_deadline=extended.isoformat() if extended else '')
            if actual:
                info['statutory_delay']=(actual-statutory).days
            if not competing and (actual or end):
                result=verified_resolution(notice,actual,due,extended,end or actual)
                if result['regulatory_breach'] is not None:
                    info.update(eligible_verified_outcome=1,regulatory_breach=int(result['regulatory_breach']),
                                legal_available_date=maturity(extended or due,actual,end))
        if promise:
            require(r.blind_id and promise.blind_id==r.blind_id and promise.commitment_date==r.adjudicated_date
                    and str(r.unconditional_target)=='1' and str(r.explicit_commitment)=='1',
                    'Independent coding does not support this undertaking')
            target=day(promise.commitment_date)
            stamp=instant(promise.disclosed_at)
            require(target>=notice and stamp==instant(r.notice_accepted_utc) and
                    promise.revision_status=='original_no_revision','Revisions or qualifications require separate review')
            info['commitment_date']=target.isoformat()
            if not competing and (actual or end):
                known=maturity(target,actual,end)
                if known:
                    info.update(commitment_breach=int(actual is None or actual>target),
                                commitment_available_date=known)
    panel=pd.concat([base,pd.DataFrame(values)],axis=1)
    # Do not estimate survivor curves among a selected subset when competing exits exist.
    if panel.competing_event.eq(1).any():
        panel['eligible_survival']=0
    return attach_history(panel)


def attach_history(panel):
    """Prior adjudicated evidence only. Do not transfer history across issuer changes."""
    panel['prior_verified_commitments']=0
    panel['prior_verified_breaches']=pd.NA
    panel['prior_commitment_reliability']=pd.NA
    seen=panel.loc[panel.verified_cik.ne('')].sort_values(['notice_date',KEY])
    for _,group in seen.groupby(['gvkey','verified_cik']):
        for i,r in group.iterrows():
            earlier=group[(group.notice_date<r.notice_date)&(group.report_period!=r.report_period)]
            valid=earlier.loc[earlier.commitment_available_date.ne('') & earlier.commitment_available_date.lt(r.notice_date)]
            legal=earlier.loc[earlier.legal_available_date.ne('') & earlier.legal_available_date.lt(r.notice_date)]
            if len(valid):
                panel.loc[i,'prior_verified_commitments']=len(valid)
                panel.loc[i,'prior_commitment_reliability']=1-pd.to_numeric(valid.commitment_breach).mean()
            if len(legal):
                panel.loc[i,'prior_verified_breaches']=int(pd.to_numeric(legal.regulatory_breach).sum())
    return panel


def run():
    frozen=digest(EVENTS)
    links=strings(INTERIM/'03_linkage.csv')
    financial=strings(INTERIM/'05_vintages.csv')
    human=strings(AUDIT/'pilot/human.csv')
    panel=overlay(strings(EVENTS),links,financial,human,bundle())
    require(digest(EVENTS)==frozen,'Source cohort changed')
    save(panel,VERIFIED)
    summary=dict(rows=len(panel),columns=len(panel.columns),source_sha256=frozen,panel_sha256=digest(VERIFIED),
        fields={k:int(panel[k].ne('').sum()) for k in ['notice_accession','annual_accession','statutory_deadline',
            'extended_deadline','regulatory_breach','observation_end','competing_type','commitment_date','commitment_breach','blind_id']},
        competing=int(panel.competing_event.eq(1).sum()),survival=int(panel.eligible_survival.sum()),
        strict_forecasting='blocked pending verified risk baseline, selection and cohort review')
    save(summary,AUDIT/'10_validated.json')
    print(summary)
