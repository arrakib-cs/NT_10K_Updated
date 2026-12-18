"""Notice-date snapshots. Annual filings support history only, never expand the analytical panel."""
import math
from datetime import date,timedelta
from collections import defaultdict
import numpy as np
import pandas as pd
from src.utils.core import AUDIT,KEY,save,require
from src.features.primary import anniversary
REG={'10-K','10-K405','10KSB','10KSB40'}
WINDOWS=['1','3','5','decay','all']
def stamp(row):
    return max(row.filed,row.accepted_raw[:10]) if row.filed and row.accepted_raw else ''

def snapshot(r,events,reviewed=None):
    """Strict earlier calendar dates plus earlier fiscal years. No after-origin deduplication."""
    now=r.filed
    visible=defaultdict(lambda:[[],[]])
    out=dict(cik=r.cik,accession=r.accession)
    usable=bool(now and r.period and r.period<now and r.accepted_raw)
    unknown=0
    cutoff=min(now,r.accepted_raw[:10]) if usable else ''
    for f in events:
        seen=stamp(f)
        if not (seen and seen<cutoff):continue
        if f.form not in REG|{'NT 10-K'}:continue
        if not f.period or f.period>f.filed:
            unknown+=1
            continue
        if f.period<r.period:visible[f.period][int(f.form=='NT 10-K')].append(f)
    periods=sorted(visible)
    years=[(date.fromisoformat(b)-date.fromisoformat(a)).days for a,b in zip(periods,periods[1:])]
    if periods:years.append((date.fromisoformat(r.period)-date.fromisoformat(periods[-1])).days)
    out.update(origin_usable=usable,ambiguous_period_evidence=unknown,observed_periods=len(periods),
        period_gap=any(x>400 for x in years),first_observed=usable and not periods,
        complete_coverage=False,prior_reviewed_timely=0,prior_reviewed_breach=0,prior_reviewed_other=0)
    counts=dict(no_notice=0,with_notice=0,unresolved=0,ambiguous=0)
    history=[]
    for period in periods:
        annual,nt=visible[period]
        if len(annual)>1 or len(nt)>1:
            counts['ambiguous']+=1;continue
        if not annual:
            counts['unresolved']+=1;continue
        filing=annual[0]
        if nt and stamp(nt[0])>stamp(filing):
            counts['ambiguous']+=1;continue
        counts['with_notice' if nt else 'no_notice']+=1
        # No classification from the absence of a matched NT.
        approved=(reviewed or {}).get((r.cik,filing.accession,period))
        legal=None
        if approved and approved['available'] and stamp(filing)<=approved['available']<cutoff:
            flag=approved['classification']
            require(flag in {'timely','breach','other'},'Unexpected historical class')
            out['prior_reviewed_'+flag]+=1
            if flag in {'timely','breach'}:legal=int(flag=='timely')
        history.append((date.fromisoformat(stamp(filing)),int(not nt),legal))
    out.update(counts)
    out['unclassified_originals']=len(history)-sum(out['prior_reviewed_'+k] for k in ('timely','breach','other'))
    nowdate=date.fromisoformat(cutoff) if cutoff else None
    for w in WINDOWS:
        rows=[t for t in history if not w.isdigit() or t[0]>=anniversary(nowdate,int(w))]
        weights=[2**(-(nowdate-x[0]).days/1095) if w=='decay' else 1 for x in rows]
        out['filed_n_'+w]=len(rows)
        out['no_nt_share_'+w]=sum(t[1]*a for t,a in zip(rows,weights))/sum(weights) if rows else None
        known=[(t[2],a) for t,a in zip(rows,weights) if t[2] is not None]
        out['reviewed_share_'+w]=sum(x*a for x,a in known)/sum(a for x,a in known) if known else None
    return out

def run(panel,out,private):
    d=pd.read_csv(AUDIT/'sec/filings.csv',dtype=str,keep_default_na=False)
    d=d[d.filed.lt('2025-01-01')&d.form.isin(REG|{'NT 10-K'})]
    require(not d.duplicated(['cik','accession']).any(),'duplicate filing')
    claims=pd.read_csv(AUDIT/'verification/sec_candidates.csv',dtype=str,keep_default_na=False)
    require(claims.form.eq('NT 10-K').all() and claims.filed.lt('2025-01-01').all(),'universe change')
    pool=defaultdict(list)
    for r in d.itertuples():pool[r.cik].append(r)
    require(not claims.verified_original.eq('True').any(),'Reconcile newly reviewed legal histories before release')
    result=pd.DataFrame([snapshot(r,pool[r.cik]) for r in claims.itertuples()])
    result=result.merge(claims[['cik','accession','notice_year','history_complete','metadata_pair','review_status']],validate='1:1')
    save(result,private/'sec_history.csv')
    bridge=pd.read_csv(AUDIT/'verification/source_review.csv',dtype=str,keep_default_na=False)
    links=bridge[bridge.source_lead.eq('True')][[KEY,'candidate_cik','nt']].rename(columns={'candidate_cik':'cik','nt':'accession'})
    linked=links.merge(result,how='left',validate='1:1',indicator=True)
    require(linked._merge.eq('both').all(),'unmatched lead')
    keyed=panel[[KEY]].merge(linked.drop(columns='_merge'),how='left',on=KEY,validate='1:1')
    require(len(keyed)==7460 and keyed[KEY].equals(panel[KEY]),'source alignment')
    profiles=[]
    for name,g in [('all_SEC',result),('supplied_leads',linked)]:
        for w in WINDOWS:
            h=g['no_nt_share_'+w]
            profiles.append(dict(universe=name,window=w,origins=len(g),covered=h.count(),missing=h.isna().sum(),
                mean_observed_no_notice=h.mean(),median_observed_no_notice=h.median(),
                reviewed_coverage=g['reviewed_share_'+w].count(),reviewed_mean=g['reviewed_share_'+w].mean()))
    save(pd.DataFrame(profiles),out/'annual_windows.csv')
    counts=['first_observed','period_gap','unresolved','ambiguous','no_notice','with_notice',
        'prior_reviewed_timely','prior_reviewed_breach','unclassified_originals']
    save(pd.DataFrame([dict(field=k,origins_positive=int((result[k]>0).sum()),sum_over_snapshots=int(result[k].sum())) for k in counts]),out/'annual_support.csv')
    save(d.groupby('form').agg(records=('cik','size'),issuers=('cik','nunique'),first=('filed','min'),last=('filed','max')).reset_index(),out/'filing_history_sources.csv')
    return keyed


def compare(panel,links,out):
    hist=panel[[KEY]+['T_'+w for w in WINDOWS]].merge(links,on=KEY,validate='1:1')
    rows=[]
    for family,field in [('matched_proxy_T','T_'),('SEC_no_notice_share_leads','no_nt_share_')]:
        d=hist[[field+w for w in WINDOWS]].apply(pd.to_numeric)
        ok=d.notna().all(axis=1)
        for w in WINDOWS:
            x=d[field+w]
            rows.append(dict(measure=family,window=w,available=x.count(),available_mean=x.mean(),balanced_n=int(ok.sum()),
                balanced_mean=x[ok].mean(),balanced_sd=x[ok].std(),mean_absolute_change_from_all=(x[ok]-d.loc[ok,field+'all']).abs().mean()))
    save(pd.DataFrame(rows),out/'balanced_history.csv')

