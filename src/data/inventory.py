import csv
import json
import pandas as pd
from src.utils.core import AUDIT, INTERIM, KEY, RAW, require, save, strings, verify_inputs

DATES = {'notice_date':'FILE_DATE', 'report_period':'PE_DATE_NUM', 'provided_deadline':'StatDeadline',
         'provided_actual_date':'AC_FILE_DATE', 'financial_period':'datadate',
         'accel_period':'ACCEL_FILER_PE_NUM', 'latest_filing':'MR_FILE_DATE','latest_notice':'MR_NT_FILE_DATE'}
YEARS = {'notice_year':'notice_date','report_period_year':'report_period',
         'actual_year':'provided_actual_date','financial_period_year':'financial_period'}


def candidates(raw):
    annual = raw.FORM_FKEY.str.strip().str.upper().eq('NT 10-K')
    nt = raw.loc[annual].copy()
    nt.insert(0, KEY, nt.index + 1)
    require(len(nt) and nt[['nt_filed','nt_10k','nt_10q']].eq(['1','1','0']).all().all(),
            'Form flags conflict or no NT 10-K candidates')
    return nt


def dates(nt):
    for name, col in DATES.items():
        fmt = '%m/%d/%Y' if name in ('notice_date','accel_period','latest_filing','latest_notice') else '%d-%b-%y'
        nt[name] = pd.to_datetime(nt[col], format=fmt, errors='coerce')
    for name, date in YEARS.items():
        nt[name] = nt[date].dt.year.astype('Int64')
    nt['provided_delay'] = pd.to_numeric(nt.DelayDays, errors='coerce')
    return nt


def run():
    hashes = verify_inputs()
    with RAW.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.reader(stream)
        columns = next(rows)
        require(len(columns) == len(set(columns)) == 95, 'Unexpected or duplicate raw header')
        require(all(len(row) == len(columns) for row in rows), 'Ragged records')
    raw = strings(RAW)
    nt = dates(candidates(raw))
    pair = ['gvkey','report_period']
    flags = {
        'date_parse_issue': nt[list(DATES)[:5]].isna().any(axis=1),
        'missing_narrative': nt.NARRATIVE_TEXT.str.strip().eq(''),
        'duplicate_period_candidate': nt.duplicated(pair, keep=False),
        'duplicate_all_raw': nt.duplicated(columns, keep=False),
        'nonstandard_underlying_form': nt.AC_FORM_FKEY.str.strip().ne('10-K'),
        'financial_period_after_notice': nt.financial_period.gt(nt.notice_date),
        'negative_provided_delay': nt.provided_delay.lt(0),
        'provided_delay_over_365': nt.provided_delay.gt(365),
        'provided_delay_mismatch': nt.provided_delay.ne((nt.provided_actual_date-nt.provided_deadline).dt.days),
        'accel_after_notice':nt.accel_period.gt(nt.notice_date),
        'actual_before_notice':nt.provided_actual_date.lt(nt.notice_date),
        'period_after_notice':nt.report_period.gt(nt.notice_date),
        'invalid_firm':~nt.gvkey.str.fullmatch(r'[0-9]+'),
    }
    nt = nt.assign(**flags)
    inventory = INTERIM/'01_nt10k_inventory.csv'
    save(nt, inventory)
    # Independent CSV parser checks logical records including embedded newlines and literal NA values.
    returned = strings(inventory)
    with RAW.open(encoding='utf-8-sig',newline='') as stream:
        original = csv.DictReader(stream)
        expected = ((i,r) for i,r in enumerate(original,1) if r['FORM_FKEY'].strip().upper()=='NT 10-K')
        for (i, r), out in zip(expected, returned[[KEY]+columns].itertuples(index=False,name=None), strict=True):
            require(out == (str(i),*r.values()), f'Raw record {i} changed')
    require(verify_inputs() == hashes, 'Input changed during run')
    save(hashes,AUDIT/'01_input_sha256.json')
    for frame, name in [(raw, 'raw'), (nt[columns], 'annual')]:
        rows=[]
        for c in columns:
            s = frame[c].str.strip()
            rows.append((c,len(s),s.eq('').sum(),s.isin(['.','NA','N/A','NULL']).sum(),s.nunique(),
                         s.str.len().max(),pd.to_numeric(s,errors='coerce').notna().sum()))
        save(pd.DataFrame(rows, columns=['variable','rows','blank','possible_sentinel','distinct','max_chars','numeric_parsable']),
             AUDIT/f'01_{name}_variable_missing.csv')
    for field, s in [('notice',raw.FORM_FKEY),('underlying',nt.AC_FORM_FKEY)]:
        save(s.str.strip().str.upper().value_counts().rename_axis('form').reset_index(name='n'),
             AUDIT/f'01_{field}_forms.csv')
    report=[]
    for c, source in DATES.items():
        bad=nt[c].isna()
        blank=nt[source].str.strip().eq('')
        report.append((source,c,blank.sum(),(bad&~blank).sum(),nt[c].min(),nt[c].max()))
    save(pd.DataFrame(report,columns=['source','field','blank','invalid','first','last']),AUDIT/'01_dates.csv')
    review=[KEY,'gvkey','NAME','notice_date','report_period','AC_FORM_FKEY','provided_delay',*flags]
    save(nt.loc[nt[list(flags)].any(axis=1),review],AUDIT/'01_review_queue.csv')
    save(nt.loc[nt.duplicate_period_candidate,review].sort_values(pair),AUDIT/'01_duplicates.csv')
    summary = dict(source_sha256=hashes['data/raw/merged_in_.csv'],raw_rows=len(raw),raw_columns=len(columns),
        notice_forms=raw.FORM_FKEY.str.strip().str.upper().value_counts().to_dict(),nt10k_rows=len(nt),
        unique_gvkey=nt.gvkey.nunique(),notice_years=[int(nt.notice_year.min()),int(nt.notice_year.max())],
        delay_days_range=[float(nt.provided_delay.min()),float(nt.provided_delay.max())],
        underlying_forms=nt.AC_FORM_FKEY.value_counts().to_dict(),
        duplicate_period_extra_rows=int(nt.duplicated(pair).sum()),flags={k:int(v.sum()) for k,v in flags.items()},
        roundtrip_fields=len(columns),removed_annual_candidates=0)
    save(summary,AUDIT/'01_inventory_summary.json')
    print(json.dumps(summary,indent=2))
