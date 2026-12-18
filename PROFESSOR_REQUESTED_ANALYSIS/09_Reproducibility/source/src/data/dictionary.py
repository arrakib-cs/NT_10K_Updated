"""Build the variable register from the same source columns used at freeze."""
from src.data.diagnostics import BLANKS, FIN
from src.data.inventory import DATES, YEARS
from src.utils.core import DOCS, EVENTS, RAW, KEY, require, strings, save
import pandas as pd

LABELS = """FILE_DATE|Notice filing day (M/D/YYYY)
NAME|Issuer name as supplied
SIC_CODE_FKEY|Industry code as supplied
FISCAL_YE|Issuer fiscal month/day code
CURR_AUD_FKEY|Current auditor key
CURR_AUD_NAME|Current auditor name
CUR_AUDITOR_PCAOB|PCAOB identifier
PREV_AUD_FKEY|Prior auditor key
PREV_AUD_NAME|Prior auditor name
MR_FILE_DATE|Most recent filing date in vendor snapshot
MR_NT_FILE_DATE|Most recent NT in snapshot
IS_ACCEL_FILER|Accelerated filer indicator at unspecified effective time
ACCEL_FILER_PE_NUM|Period for accelerated-filer status
ACCEL_FILER_FORM_FKEY|Form for status reference
ACCEL_FILER_LARGE|Large accelerated flag
ACCEL_FILER_SMALL|Small filer flag
CO_IS_TERM_DEREG|Termination or deregistration flag
CURR_PRICE_CLOSE|Snapshot closing price
CURR_TSO|Snapshot shares outstanding
CURR_TSO_MC|Snapshot capitalization
CUSIP_NUMBER|Supplied issue code, leading zeros uncertain
PE_DATE_NUM|Notified reporting period end
TEN_K_TRANS_REPORT|Transition flag in notices
PART2_A_CHECK|Part II(a) checkbox coding
PART2_B_CHECK|Part II(b) checkbox coding, insufficient to verify eligibility
PART2_C_CHECK|Part II(c) checkbox coding
NARRATIVE_TEXT|Unmodified narrative
PART4_3_CHECK|Part IV item 3 coding
AUD_AT_FILE_DATE|Auditor code at filing per vendor
FORM_FKEY|Notice form (selection key)
AC_FORM_FKEY|Proposed associated annual report form
AC_FILE_DATE|Proposed annual filing date
AC_FILE_SIZE|Associated file size
NT_REAS_KEYS|Vendor reason identifiers
NT_REAS_TITLES|Vendor reason labels
NT_REAS_DESCRIP|Vendor reason descriptions
PRIORQU_TSO_MARKCAP|Prior-quarter capitalization
year|Original merge year coincides with notice year, financial calendar year and cyear
DeadlineDays|Supplied deadline interval in calendar days
StatDeadline|Unverified supplied due date
DelayDays|AC_FILE_DATE less StatDeadline in days
big4|Vendor large-auditor indicator
delay_dum|Legacy delay indicator, coding unverified
nt_filed|Notice indicator
delay_count|Legacy delay count, lookback unknown
nt_count|Legacy notice count, coverage unknown
cusip8|Short security identifier
cusip8_delay|Delay-file security identifier
nt_10q|Quarterly notice indicator
nt_10k|Annual notice indicator
ff12|Supplied 12-industry label
delay_bin|Legacy delay group
bin_n|Legacy bin code
gvkey|Supplied company key
datadate|Financial reporting period end
cusip|Financial security identifier
exchg|Exchange code
fyear|Financial fiscal year
at|Assets
sale|Sales
firm_age|Firm age per database
sprate|Credit rating field
rd2at|R&D to assets
ebitdp2at|Earnings measure to assets, numerator undocumented
tobQ|Tobin Q proxy, reported assets plus market less book equity over assets
leverage2at|Reported debt over assets
leverage2at2|Alternative leverage to assets
Cash2at|Cash and short term investments over assets
MKCAP|Equity market value
M2B|Market-to-book ratio
capx2at|Capital expenditure over assets
altz|Altman distress proxy, version unknown
ROA1|Reported net income over assets
ROA2|Alternative profitability to assets
ROE|Return on equity, book denominator unavailable
LntobQ|log1p(tobQ)
LNMKCAP|log1p(MKCAP)
LNTA|log1p(at)
LNSALES|log1p(sale)
cyear|Calendar year on financial merge
cusip8_comp|Financial short security identifier"""
DERIVED = """source_record_id|1-based logical source record excluding header
event_id|candidate- plus source_record_id, unique within source hash only
provided_delay|Numeric DelayDays
date_parse_issue|At least one invalid core date among first five in 01_dates
missing_narrative|Blank after stripping whitespace
duplicate_period_candidate|Repeated gvkey and parsed report_period, all members
duplicate_all_raw|All original values identical to another row
nonstandard_underlying_form|Stripped AC_FORM_FKEY differs from 10-K
financial_period_after_notice|financial_period > notice_date
negative_provided_delay|provided_delay < 0
provided_delay_over_365|provided_delay > 365
provided_delay_mismatch|provided_delay differs from supplied date subtraction
accel_after_notice|accel_period > notice_date
actual_before_notice|provided_actual_date < notice_date
period_after_notice|report_period > notice_date
invalid_firm|gvkey contains nondigits or is empty
financial_fiscal_year|Numeric fyear
annual_class|Underlying form class per config regular_forms, amendments and transition distinct
provisional_resolution_days|provided_actual_date minus notice_date
nominal_gap_days|provided_deadline minus report_period
provisional_cutoff|provided_deadline plus 15 calendar days without holiday adjustment
supplied_weekend|Supplied deadline is Saturday or Sunday
nominal_mismatch|nominal_gap_days differs from DeadlineDays
shared_actual_date|Repeated firm and proposed filing day
provisional_over_15|1 if provided_delay > 15, only for coherent nonnegative regular-form scenarios
outcome_available_date|Proposed filing day for nonmissing proxy, conservative maturity time
prior_nt_count|Distinct other periods observed for this firm strictly before NT
repeat_filer|prior_nt_count greater than zero
history_days|Days since first observed other-period NT or zero if none
prior_observed_count|Prior singleton periods with matured usable proxy and unambiguous filing day
prior_mean_delay|Mean provided_delay in prior_observed_count set
prior_last_delay|Latest matured delay by filing, notice, source order
prior_proxy_over15_share|Fraction exceeding 15 in matured prior set
prior_verified_breaches|Count of verified prior breaches with known outcomes
prior_commitments_observed|Prior adjudicated promises with observable fulfillment outcome
prior_commitment_reliability|Fraction of such promises kept, undefined for empty set"""


def register():
    lookup=dict(line.split('|') for line in LABELS.splitlines())
    spec=dict(line.split('|') for line in DERIVED.splitlines())
    nlp=strings(DOCS/'nlp_dictionary.csv').set_index('variable')
    raw=list(pd.read_csv(RAW,nrows=0))
    fields=list(pd.read_csv(EVENTS,nrows=0))
    rows=[]
    for c in fields:
        if c in nlp.index:
            rows.append(dict(variable=c,**nlp.loc[c].to_dict(),role='text diagnostic' if c in
                ['repeated_text_retrospective','narrative_sha256','candidate_filing_date','candidate_date_status']
                else 'provisional narrative'))
            continue
        source='01/02 diagnostics'
        available='retrospective'
        status='derived diagnostic'
        role='audit'
        typ='boolean'
        unit='indicator'
        if c in raw:
            src=c.removeprefix('lag_')
            lab=next((v for k,v in lookup.items() if k.lower()==src.lower()),None)
            require(lab is not None,c)
            definition=('Supplied lag (timing unverified) of '+lab if c.startswith('lag_') else lab)
            typ='raw string'
            source='merged_in_.csv'
            role='original'
            status='value preserved, semantics unverified'
            available='unverified' if c not in ['FILE_DATE','FORM_FKEY','NARRATIVE_TEXT'] else 'NT filing day'
            unit='source scale unknown' if c in FIN else 'source string or code'
            if c in ['year','cyear','fyear']: unit='year'
            if c in ['DelayDays','DeadlineDays']: unit='days'
            if c in DATES.values() or c=='StatDeadline': unit='date'
            formula='identity'
        else:
            if c in DATES:
                source=DATES[c]
                typ=unit='date'
                definition='Parse '+source+' according to 01_dates'
            elif c in YEARS or c=='financial_fiscal_year':
                source=YEARS.get(c,'fyear')
                typ,unit='integer','year'
                definition='Year of '+source
            elif c in BLANKS:
                typ=unit='date' if 'date' in c or 'deadline' in c or 'end' in c else 'identifier' if 'accession' in c or c=='verified_cik' else 'days' if c=='statutory_delay' else 'indicator'
                status='blocked, all missing'
                source='requires independent event adjudication'
                role='verified field reserved'
                definition=c.replace('_',' ')+' (unpopulated)'
            elif c.startswith('eligible_'):
                definition='Pass all '+c[9:]+' gates in output/tables/10_attrition.csv'
                role='sample'
            else:
                definition=spec[c]
                if c in [KEY,'event_id','annual_class']: typ=unit='code'
                if c in ['provisional_cutoff','outcome_available_date']: typ=unit='date'
                if c in ['provided_delay','provisional_resolution_days','nominal_gap_days','history_days','prior_mean_delay','prior_last_delay']:
                    typ,unit='number','days'
                if c.startswith('prior_') or c in ['repeat_filer','history_days']:
                    available='strictly before notice, supplied date proxy'
                    status='partial observed history'
                    role='historical feature'
                    if 'count' in c or c in ['prior_commitments_observed','prior_verified_breaches']: typ,unit='integer','events'
                    if 'share' in c or 'reliability' in c: typ,unit='float','fraction'
                if c in ['provisional_over_15','provided_delay','provisional_resolution_days','outcome_available_date']:
                    role='provisional outcome'
                    available='supplied matched filing date'
                    status='match unverified'
            formula=definition
        rows.append(dict(variable=c,source=source,definition=definition,type=typ,formula=formula,units=unit,
                         availability=available,validation=status,role=role))
    out=pd.DataFrame(rows)
    require(out.variable.tolist()==fields and out.variable.is_unique,'Incomplete dictionary')
    save(out,DOCS/'DATA_DICTIONARY.csv')
