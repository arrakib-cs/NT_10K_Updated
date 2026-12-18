import numpy as np
import pandas as pd

from src.data.inventory import DATES, YEARS
from src.data.timing import history
from src.utils.core import (ROOT, AUDIT, KEY, CONFIG, INTERIM, TABLES, checked_join, require, save, strings)

FIN = ('at sale firm_age sprate rd2at ebitdp2at tobQ leverage2at leverage2at2 Cash2at MKCAP M2B capx2at '
       'altz ROA1 ROA2 ROE LntobQ LNMKCAP LNTA LNSALES lag_firm_age lag_sprate lag_at lag_lnta lag_ebitdp2at '
       'lag_tobq lag_ROA1 lag_ROA2 lag_ROE lag_leverage2at lag_leverage2at2 lag_Cash2at lag_capx2at lag_altz '
       'CURR_PRICE_CLOSE CURR_TSO CURR_TSO_MC PRIORQU_TSO_MARKCAP big4').split()
BLANKS = ('verified_cik notice_accession annual_accession statutory_deadline extended_deadline actual_filing_date '
          'statutory_delay regulatory_breach commitment_date commitment_breach observation_end right_censored '
          'commitment_available_date legal_available_date').split()


def finance(d):
    stats=[]
    money=d[FIN].apply(pd.to_numeric,errors='coerce')
    for c,x in money.items():
        q=x.quantile([.01,.25,.5,.75,.99])
        stats.append([c,int(x.count()),int(x.isna().sum()),int((x.isna() & d[c].ne('')).sum()),
                      int(x.lt(0).sum()),int(x.eq(0).sum()),x.min(),*q,x.max(),x.mean(),x.std(),
                      int(((x<q[.01])|(x>q[.99])).sum()), 'no verified release time'])
    save(pd.DataFrame(stats,columns='field valid missing invalid negative zero min p01 p25 median p75 p99 max mean sd outside_1_99 availability'.split()),
         TABLES/'05_financial.csv')
    pairs={'LNTA':'at','LNSALES':'sale','LNMKCAP':'MKCAP','LntobQ':'tobQ','lag_lnta':'lag_at'}
    rows=[]
    for y,x in pairs.items():
        for func,cut in [(np.log,0),(np.log1p,-1)]:
            calc=func(money[x].where(money[x]>cut))
            valid=calc.notna() & money[y].notna()
            rows.append([y,x,func.__name__,valid.sum(),np.isclose(money[y],calc,atol=1e-6,rtol=1e-7).sum(),
                         int((money[x]<=cut).sum())])
    save(pd.DataFrame(rows,columns='reported input transform comparable close outside_domain'.split()),AUDIT/'05_formula_checks.csv')
    save(d.groupby(['ff12','big4'],dropna=False).agg(notices=(KEY,'size'),unique_sic=('SIC_CODE_FKEY','nunique'),
         auditors=('CURR_AUD_FKEY','nunique')).reset_index(),AUDIT/'05_industry_auditor.csv')
    save(d.groupby(['SIC_CODE_FKEY','ff12']).size().rename('n').reset_index(),AUDIT/'05_sic_industry.csv')
    save(d.groupby(['AUD_AT_FILE_DATE','big4']).size().rename('n').reset_index(),AUDIT/'05_auditor_codes.csv')
    extremes=pd.DataFrame({KEY:d[KEY],'nonpositive_assets':money['at'].le(0),
        'missing_equity_ratio':money.ROE.isna(),'asset_lt_one_source_unit':money['at'].lt(1)})
    for c in ['ROA1','ROA2','ROE','tobQ','altz','leverage2at','leverage2at2']:
        x=money[c]
        extremes[c+'_tail']=(x<x.quantile(.01))|(x>x.quantile(.99))
    save(extremes,AUDIT/'05_denominator_review.csv')


def check_links(d):
    cross=strings(ROOT/'data/reference/gvkey_cik_crosswalk.csv')
    totals=d.groupby('gvkey').agg(candidate_n=(KEY,'size'),first=('notice_date','min'),last=('notice_date','max')).reset_index()
    audit=cross.merge(totals,on='gvkey',how='outer',indicator=True,validate='one_to_one')
    audit['count_agrees']=audit.candidate_n.eq(pd.to_numeric(audit.nt10k_count,errors='coerce'))
    for col,k in [('first_nt_date','first'),('last_nt_date','last')]:
        audit[k+'_agrees']=pd.to_datetime(audit[col],errors='coerce',format='mixed').eq(audit[k])
    audit['cik_syntax']=audit.SEC_CIK.str.fullmatch(r'\d{1,10}',na=False)
    audit['linked']=False
    save(audit,AUDIT/'03_crosswalk_validation.csv')
    save(dict(firms=len(audit),key_match=int(audit._merge.eq('both').sum()),cik_populated=int(audit.SEC_CIK.fillna('').ne('').sum()),
              count_agrees=int(audit.count_agrees.sum()),verified=0),AUDIT/'03_crosswalk_summary.json')


def outcomes(d):
    d=d.copy()
    form=d.AC_FORM_FKEY.str.strip().str.upper()
    d['annual_class']=np.select([form.eq('10-K'),form.isin(CONFIG['regular_forms']),form.str.endswith('/A'),
                                  form.eq('10-KT')],['ordinary','historical','amendment','transition'],'unknown')
    d['provisional_resolution_days']=(d.provided_actual_date-d.notice_date).dt.days
    d['nominal_gap_days']=(d.provided_deadline-d.report_period).dt.days
    d['provisional_cutoff']=d.provided_deadline+pd.Timedelta(days=CONFIG['proxy_days'])
    d['supplied_weekend']=d.provided_deadline.dt.weekday.ge(5)
    d['nominal_mismatch']=d.nominal_gap_days.ne(pd.to_numeric(d.DeadlineDays,errors='coerce'))
    d['shared_actual_date']=d.duplicated(['gvkey','provided_actual_date'],keep=False)
    d['provisional_over_15']=d.provided_delay.gt(CONFIG['proxy_days']).astype('Int64').where(
        d.provided_delay.ge(0)&d.provisional_resolution_days.ge(0)&d.report_period.le(d.notice_date)
        & ~d.provided_delay_mismatch & form.isin(CONFIG['regular_forms']))
    d['outcome_available_date']=d.provided_actual_date.where(d.provisional_over_15.notna())
    # Unknown fields are deliberately separate from vendor candidates.
    for c in BLANKS:
        d[c]=pd.NaT if c.endswith('_date') else pd.NA
    return d


def ledger(d):
    rules={'missing_firm_or_period':d.gvkey.eq('')|d.report_period.isna(),'ambiguous_period':d.duplicate_period_candidate,
           'shared_actual_filing_date':d.shared_actual_date,'form_requires_review':~d.annual_class.isin(['ordinary','historical']),
           'invalid_chronology':d.period_after_notice|d.actual_before_notice|d[list(DATES)[:4]].isna().any(axis=1),
           'negative_delay':d.negative_provided_delay,'delay_conflict':d.provided_delay_mismatch,
           'missing_proxy':d.provisional_over_15.isna()}
    prediction={'same_day_or_earlier_resolution':d.provisional_resolution_days.le(0),
                'cutoff_passed':d.notice_date.gt(d.provisional_cutoff)}
    paths={'econometrics':rules,'prediction':{**rules,**prediction},
           'survival':{'no_verified_followup':d.observation_end.isna()},
           'market':{'no_verified_security_and_daily_panel':pd.Series(True,index=d.index)},
           'strict_prediction':{'no_verified_financial_vintages_or_legal_label':d.regulatory_breach.isna()}}
    counts=[]
    reasons=pd.DataFrame({KEY:d[KEY]})
    for name, exclusions in paths.items():
        ok=pd.Series(True,index=d.index)
        labels=pd.Series('',index=d.index)
        for reason, mask in exclusions.items():
            counts.append([name,reason,int(ok.sum()),int((ok&mask).sum()),int((ok&~mask).sum())])
            ok &= ~mask
            labels.loc[mask] += reason+'|'
        d['eligible_'+name]=ok.astype(int)
        reasons[name]=labels.str.rstrip('|').replace('','eligible')
    save(reasons,AUDIT/'10_exclusions.csv')
    save(pd.DataFrame(counts,columns=['sample','rule','entering','excluded_here','remaining']),TABLES/'10_attrition.csv')
    return d


def run():
    d=strings(INTERIM/'01_nt10k_inventory.csv')
    original=list(d)
    for c in DATES:
        d[c]=pd.to_datetime(d[c],format='%Y-%m-%d')
    for c in d.columns[d.columns.get_loc('date_parse_issue'):]:
        require(d[c].isin(['True','False']).all(),c)
        d[c]=d[c].eq('True')
    d.provided_delay=pd.to_numeric(d.provided_delay)
    d['event_id']='candidate-'+d[KEY]
    d['financial_fiscal_year']=pd.to_numeric(d.fyear,errors='coerce').astype('Int64')
    years=['year','cyear','fyear',*YEARS]
    save(pd.DataFrame([[x,y,int((d[x]==d[y]).sum()),len(d)] for x in years for y in years],
        columns=['a','b','same','n']),AUDIT/'02_year_alignment.csv')
    pairs=d.loc[d.duplicate_period_candidate].groupby(['gvkey','report_period'])
    review=[]
    for (firm,pe),g in pairs:
        changed=[c for c in original[1:96] if g[c].nunique(dropna=False)>1]
        case='distinct_dates' if 'FILE_DATE' in changed else ('text_conflict' if 'NARRATIVE_TEXT' in changed else 'same_notice_fields')
        review.append([firm,pe,'|'.join(g[KEY]),case,'|'.join(changed)])
    save(pd.DataFrame(review,columns=['gvkey','period','record_ids','pattern','differing_fields']),AUDIT/'02_period_investigation.csv')
    check_links(d)
    d=outcomes(d)
    save(d.groupby(['annual_class','AC_FORM_FKEY','TEN_K_TRANS_REPORT']).agg(
        n=(KEY,'size'),negative=('negative_provided_delay','sum'),extreme=('provided_delay_over_365','sum'),
        earliest=('report_period','min'),latest=('report_period','max')).reset_index(),AUDIT/'03_forms.csv')
    save(d.groupby(['notice_year','DeadlineDays','IS_ACCEL_FILER','ACCEL_FILER_LARGE']).agg(
        n=(KEY,'size'),future_status=('accel_after_notice','sum'),weekend=('supplied_weekend','sum'),
        inconsistent_gap=('nominal_mismatch','sum')).reset_index(),AUDIT/'04_deadline_audit.csv')
    queue=d.negative_provided_delay|d.provided_delay_over_365|d.nominal_mismatch|d.shared_actual_date|d.period_after_notice
    save(d.loc[queue,[KEY,'gvkey','notice_date','report_period','provided_deadline','provided_actual_date','provided_delay',
         'provisional_resolution_days','DeadlineDays','annual_class','supplied_weekend','shared_actual_date','nominal_mismatch']],
         AUDIT/'04_delay_investigation.csv')
    finance(d)
    d=checked_join(d,history(d))
    d=ledger(d)
    save(d[[KEY]+[c for c in d if c not in original]],INTERIM/'06_timing.csv')
    counts={k:int(d[k].sum()) for k in d if k.startswith('eligible_') or k in
            ['nominal_mismatch','supplied_weekend','shared_actual_date','repeat_filer']}
    counts['known_prior_outcomes']=int(d.prior_observed_count.gt(0).sum())
    save(counts,AUDIT/'06_eligibility.json')
    print(counts)
