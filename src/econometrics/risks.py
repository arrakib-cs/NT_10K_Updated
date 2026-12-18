"""Adjudicated outcomes only. Day-zero risk sets and discrete competing transitions."""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.data.evidence import ACC, day, instant
from src.data.validated import VERIFIED, NY
from src.utils.core import AUDIT, TABLES, KEY, EVENTS, CONFIG, digest, save, strings, require

OUT = AUDIT/'risks'
TAB = TABLES/'risks'
ORIGINS = (2010, 2015, 2020)
WINDOWS = ((0,15),(7,15),(15,30))
EXITS = {'deregistration','liquidation','merger','other_reviewed'}


def check_clock(cut, value, known, actual, end, competing):
    """Day-level maturity only. No assumption of a midnight public announcement."""
    if competing or not cut or (not actual and (not end or end <= cut)):
        require(not value and not known, 'Unsupported outcome')
        return
    missed = not actual or actual > cut
    when = (day(cut)+timedelta(days=1)).isoformat() if missed else actual
    require(value == str(int(missed)) and known == when, 'Outcome date or classification disagrees')


def reviewed(panel):
    """Reconstruct all covered notices, including competing exits excluded from single-event KM."""
    require(panel.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(), 'Nonannual notice')
    for key in (KEY,'event_id'):
        require(panel[key].is_unique and panel[key].ne('').all(), 'Repeated or missing identifier')
    accessions = pd.concat([panel.notice_accession, panel.annual_accession])
    used = accessions.loc[accessions.ne('')]
    require(used.is_unique and used.str.fullmatch(ACC).all(), 'Reused or malformed accession')
    linked = panel.notice_accession.ne('')
    for k in ['verified_cik', 'notice_accepted_utc']:
        require(panel[k].ne('').eq(linked).all(), 'Incomplete identity')
    flags = ['observation_end','competing_event','competing_type','competing_date','duration_days',
             'right_censored','actual_filing_date','annual_accession','annual_accepted_utc','outcome_available_date',
             'commitment_date','commitment_available_date','commitment_breach','regulatory_breach','legal_available_date']
    require(panel.loc[~linked, flags].eq('').all().all(), 'Unlinked outcomes')
    seen = {}
    rows, clocks = [], []
    for r in panel.loc[linked].sort_values(['notice_date',KEY]).itertuples():
        start = day(r.notice_date)
        nt = instant(r.notice_accepted_utc)
        require(r.gvkey.strip() and r.verified_cik.isdigit() and int(r.verified_cik)>0
                and day(r.report_period)<=start<=day(r.identity_valid_to)
                and nt.astimezone(NY).date() <= start, 'Invalid notice identity or clock')
        actual, end = r.actual_filing_date, r.observation_end
        if actual:
            stamp = instant(r.annual_accepted_utc)
            require(r.confidence=='verified_original' and r.annual_accession and nt < stamp
                    and start <= day(actual) <= day(r.identity_valid_to) and stamp.astimezone(NY).date()<=day(actual)
                    and r.outcome_available_date==actual, 'Annual clock or identity conflict')
        else:
            require(r.confidence=='verified_open' and not (r.annual_accession or r.annual_accepted_utc
                    or r.outcome_available_date), 'Missing actual filing date')
        if r.commitment_date:
            require(r.blind_id and r.unconditional_target==r.explicit_commitment=='1' and
                    r.adjudicated_date==r.commitment_date and day(r.commitment_date)>=start,
                    'Unsupported promise')
        rival = r.competing_event=='1'
        check_clock(r.commitment_date,r.commitment_breach,r.commitment_available_date,actual,end,rival)
        check_clock(r.extended_deadline or r.effective_due,r.regulatory_breach,r.legal_available_date,actual,end,rival)
        error = (day(actual)-day(r.commitment_date)).days if actual and r.commitment_date else None
        clocks.append({KEY:r.source_record_id, 'notice_accepted_utc':r.notice_accepted_utc,
                       'annual_accepted_utc':r.annual_accepted_utc,'filing_available_day':r.outcome_available_date,
                       'commitment_status_day':r.commitment_available_date, 'legal_status_day':r.legal_available_date,
                       'forecast_error_days':error, 'forecast_error_available_day':actual if error is not None else ''})
        prior = seen.setdefault((r.gvkey,r.verified_cik), {})
        require(r.report_period not in prior, 'Duplicate verified issuer-period')
        repeat = int(any(earlier < start for earlier in prior.values()))
        prior[r.report_period] = start
        if not end:
            require(not any([r.right_censored,r.competing_event,r.competing_date,r.competing_type,r.duration_days])
                    and str(r.eligible_survival)=='0', 'No coverage')
            continue
        require(r.competing_event in ('0','1') and day(end)>=start and
                (actual or day(end)<=day(r.identity_valid_to)), 'Invalid follow-up')
        if rival:
            require(not actual and not r.right_censored and r.competing_date and r.competing_type in EXITS,
                    'Conflicting competing event')
            terminal, event = r.competing_date, 2
        else:
            require(not r.competing_date and r.competing_type=='none' and r.right_censored==str(int(not actual)),
                    'Invalid censoring')
            terminal, event = actual or end, int(bool(actual))
        duration = (day(terminal)-start).days
        require(0<=duration and terminal<=end and str(duration)==str(r.duration_days), 'Wrong event time')
        rows.append({KEY:r.source_record_id,'gvkey':r.gvkey,'notice_date':r.notice_date,'day':duration,
                     'event':event,'repeat':repeat,'competing_type':r.competing_type})
    return (pd.DataFrame(rows,columns=[KEY,'gvkey','notice_date','day','event','repeat','competing_type']),
            pd.DataFrame(clocks,columns=[KEY,'notice_accepted_utc','annual_accepted_utc','filing_available_day',
                        'commitment_status_day','legal_status_day','forecast_error_days','forecast_error_available_day']))


def incidence(d, draws=999, seed=104729):
    """Aalen-Johansen cause-specific cumulative incidence and pointwise firm resampling."""
    require(len(d) and d.day.ge(0).all() and d.event.isin([0,1,2]).all(), 'Invalid observed risk sets')
    t, idx = np.unique(d.day, return_inverse=True)
    firm, names = pd.factorize(d.gvkey)
    kind = d.event.to_numpy()
    def counts(weights):
        return np.array([np.bincount(idx, weights=weights*(kind==k), minlength=len(t)) for k in (0,1,2)])
    def estimate(w):
        censor, filed, other = counts(w)
        n = (censor+filed+other)[::-1].cumsum()[::-1]
        f, c = filed/np.maximum(1,n), other/np.maximum(1,n)
        s = (1-(filed+other)/np.maximum(1,n)).cumprod()
        before = np.r_[1.,s[:-1]]
        return n, np.array([(before*f).cumsum(),(before*c).cumsum(),s])
    w = np.ones(len(d))
    censor, filed, other = counts(w).astype(int)
    n, point = estimate(w)
    require(np.allclose(point.sum(axis=0),1.,rtol=0,atol=1e-12), 'Missing probability mass')
    # Independent cross-check via survival against censoring, events removed before day-end censors.
    g0 = np.r_[1., (1-censor/np.maximum(1,n-filed-other)).cumprod()[:-1]]
    for k, x in enumerate((filed,other)):
        require(np.allclose((x/g0).cumsum()/len(d),point[k],rtol=0,atol=1e-11), 'Incidence check failed')
    result = pd.DataFrame(dict(day=t, at_risk=n.astype(int), filed=filed, competing=other, censored=censor,
                               filing_cif=point[0], competing_cif=point[1], unresolved=point[2]))
    if draws and len(names)>1:
        rng = np.random.default_rng(seed)
        sims = np.full((draws,2,len(t)),np.nan)
        for b in range(draws):
            freq = np.bincount(rng.integers(len(names),size=len(names)),minlength=len(names))
            risk, est = estimate(freq[firm])
            sims[b][:,risk>0] = est[:2,risk>0]
        result['draws_with_support'] = np.isfinite(sims[:,0]).sum(axis=0)
        for i,label in enumerate(['filing','competing']):
            result[label+'_lo'],result[label+'_hi'] = np.quantile(sims[:,i,:],[.025,.975],axis=0)
    return result


def training_history(cohort, year):
    """Administrative cutoff at the last fully elapsed calendar day before origin."""
    cutoff = pd.Timestamp(year=year,month=1,day=1)
    train = cohort.loc[cohort.notice_date.lt(str(cutoff.date()))].copy()
    allowed = (cutoff-pd.to_datetime(train.notice_date)).dt.days-1
    future = train.day.gt(allowed)
    train.loc[future,'event'] = 0
    train.loc[future,'day'] = allowed[future]
    train.loc[future,'competing_type'] = 'none'
    return train, int(future.sum())


def person_days(train, horizon):
    last = np.minimum(train.day.to_numpy(),horizon)
    indices = np.repeat(np.arange(len(train)),last+1)
    time = np.arange(len(indices))-np.repeat((last+1).cumsum()-last-1,last+1)
    rows = train.iloc[indices]
    # Censored notices contribute an observed event-free day through their last day.
    status = np.where(time==rows.day.to_numpy(), rows.event.to_numpy(),0)
    x = np.column_stack([np.log1p(time), rows['repeat'].to_numpy()])
    return x, status


def transition(model, repeat, first, last):
    age = np.arange(first,last+1)
    x = np.column_stack([np.log1p(age),np.repeat(repeat,len(age))])
    probs = model.predict_proba(x)
    hold, filed = [probs[:,list(model.classes_).index(k)] for k in (0,1)]
    return float(np.dot(np.r_[1.,hold.cumprod()[:-1]],filed))


def score_bounds(rows, predicted, horizon):
    """Filing-incidence Brier and frequency bounds over every missing binary label."""
    require(len(rows)==len(predicted)>0 and np.all((predicted>=0)&(predicted<=1)), 'Prediction mismatch')
    known = rows.event.ne(0) | rows.day.ge(horizon)
    target = (rows.event.eq(1)&rows.day.le(horizon)).astype(int).to_numpy()
    observed = (target-predicted)**2
    choices = np.vstack([predicted**2,(1-predicted)**2])
    return dict(censored_early=int((~known).sum()), predicted=float(np.mean(predicted)),
                rate_low=target.mean(), rate_high=(target.sum()+(~known).sum())/len(rows),
                brier_low=np.where(known,observed,choices.min(axis=0)).mean(),
                brier_high=np.where(known,observed,choices.max(axis=0)).mean())


def temporal(cohort, origins=ORIGINS, windows=WINDOWS):
    results, private = [], []
    for year in origins:
        train, truncated = training_history(cohort,year)
        test = cohort[cohort.notice_date.ge(f'{year}-01-01') & cohort.notice_date.lt(f'{year+5}-01-01')]
        for start,stop in windows:
            risk = test[test.day.ge(start)]
            item = dict(origin=year, first_day=start, last_day=stop, train=len(train), truncated=truncated,
                        test=len(test), at_risk=len(risk), firms=risk.gvkey.nunique(), status='INSUFFICIENT_SUPPORT')
            results.append(item)
            if train.empty or risk.empty or train.day.max()<stop:
                continue
            x,y = person_days(train,stop)
            item.update(person_days=len(y), training_filings=int((y==1).sum()), training_competing=int((y==2).sum()))
            if not {0,1} <= set(y) or not set(risk['repeat'])<=set(train['repeat']):
                continue
            fit = LogisticRegression(C=1.,max_iter=2000).fit(x,y)
            require(fit.n_iter_.max()<2000, 'Transition model failed to converge')
            estimates = {i:transition(fit,i,start,stop) for i in risk['repeat'].unique()}
            prob = risk['repeat'].map(estimates).to_numpy()
            item.update(status='EXPLORATORY_ONLY', **score_bounds(risk,prob,stop))
            for group,frame in [('train',train),('test',risk)]:
                private.extend({KEY:k,'origin':year,'first_day':start,'last_day':stop,'role':group,
                                'p_filing':p} for k,p in zip(frame[KEY],prob if group=='test' else [None]*len(frame)))
    return pd.DataFrame(results), pd.DataFrame(private,columns=[KEY,'origin','first_day','last_day','role','p_filing'])


def run():
    status = OUT/'summary.json'
    save(dict(status='INCOMPLETE'),status)
    evidence = json.loads((AUDIT/'10_validated.json').read_text(encoding='utf-8-sig'))
    require(digest(VERIFIED)==evidence['panel_sha256'] and digest(EVENTS)==evidence['source_sha256'],
            'Validated cohort hash mismatch')
    panel = strings(VERIFIED)
    require(len(panel)==evidence['rows'], 'Candidate count changed')
    cohort, clocks = reviewed(panel)
    require(int(cohort.event.eq(2).sum())==evidence['competing'], 'Competing count mismatch')
    errors = pd.to_numeric(clocks.forecast_error_days,errors='raise').dropna()
    report = dict(status='BLOCKED_DATA_REQUIRED', candidates=len(panel), linked=len(clocks), covered=len(cohort),
                  missing_followup=int(panel.observation_end.eq('').sum()), firms=cohort.gvkey.nunique(),
                  filings=int(cohort.event.eq(1).sum()), competing=int(cohort.event.eq(2).sum()),
                  censored=int(cohort.event.eq(0).sum()), verified_annual_clocks=int(clocks.annual_accepted_utc.ne('').sum()),
                  legal_outcomes=int(clocks.legal_status_day.ne('').sum()),
                  commitment_outcomes=int(clocks.commitment_status_day.ne('').sum()), forecast_errors=len(errors),
                  temporal_fits=0, strict_forecasting=False, seed=CONFIG['seed'], code_sha256=digest(Path(__file__)),
                  panel_sha256=evidence['panel_sha256'], source_sha256=evidence['source_sha256'], outputs={})
    def emit(frame,path):
        save(frame,path)
        report['outputs'][path.relative_to(AUDIT.parent).as_posix()] = digest(path)
    emit(clocks,OUT/'clocks.csv')
    if len(errors):
        emit(pd.DataFrame([dict(n=len(errors),mean_signed=errors.mean(),mean_absolute=errors.abs().mean(),
                                median_signed=errors.median(),rmse=np.sqrt(np.mean(errors**2)))]),
             TAB/'commitment_errors.csv')
    if cohort.empty:
        report['reason'] = 'No verified observations with continuous follow-up and classified exits.'
    elif len(cohort) != len(clocks):
        report['reason'] = 'Some linked notices lack follow-up. Complete coverage before risk estimation.'
    else:
        require((panel.eligible_survival=='1').sum()==(0 if report['competing'] else len(cohort)),
                'Single-event eligibility gate disagreement')
        curves = incidence(cohort,seed=CONFIG['seed'])
        emit(curves,TAB/'incidence.csv')
        emit(cohort.groupby('competing_type').size().rename('n').reset_index(),TAB/'exit_counts.csv')
        scores, predictions = temporal(cohort)
        emit(scores,TAB/'temporal.csv')
        emit(predictions,OUT/'membership.csv')
        report.update(status='EXPLORATORY_ONLY', temporal_fits=int(scores.status.eq('EXPLORATORY_ONLY').sum()),
                      bootstrap_draws=999 if report['firms']>1 else 0,
                      selection='Coverage among reviewed notices only, pending full population ascertainment')
    save(report,status)
    print(report)
