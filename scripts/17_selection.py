"""Archive-only matched sample diagnostics. Never a verified trading-event study."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.stats import t
import statsmodels.api as sm
from statsmodels.stats.sandwich_covariance import cov_cluster_2groups
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.core import CONFIG, ROOT, TABLES, AUDIT, KEY, EVENTS, save, strings, require, digest

ARCH = ROOT/'data/reference/car_data.csv'
OUT = TABLES/'market_review'
WINDOWS = {f'car_neg{h}to{h}_{suffix}':h for suffix in ('v','e') for h in (1,5,30)}
SHORT = 'car_neg1to1_v'


def matched(source, archive):
    keys = ['gvkey','notice_date']
    require(source[KEY].is_unique and source.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(), 'Source drift')
    a = archive.rename(columns={'FILE_DATE':'notice_date','cusip8':'stored'})
    require(not a.duplicated(keys).any(), 'Archive collision')
    cols = keys+['stored','cusip','permno','date','delay_days',*WINDOWS]
    d = source.loc[~source.duplicated(keys, keep=False)].merge(a[cols], on=keys, how='left', validate='1:1',
                                                               indicator=True, suffixes=('_source',''))
    for key in WINDOWS:
        d[key] = pd.to_numeric(d[key].replace('',np.nan), errors='raise')
        require(np.isfinite(d[key].dropna()).all(),'Infinite return')
    match = d._merge.eq('both') & d.gvkey.ne('') & d.notice_date.ne('') & d.stored.eq(d.cusip8) & d.cusip8.ne('')
    match &= pd.to_numeric(d.delay_days).eq(pd.to_numeric(d.provided_delay))
    security = match & d.date.eq(d.notice_date) & d.permno.fillna('').ne('') & d.cusip.eq(d.stored)
    d['included'] = security & d[SHORT].notna()
    d['calendar_gap'] = (pd.to_datetime(d.provided_actual_date)-pd.to_datetime(d.notice_date)).dt.days
    d['archive_pair'] = match
    for col in ('notice_year','repeat_filer','word_count','filing_expectation','provided_delay'):
        d[col] = pd.to_numeric(d[col].replace('',np.nan))
    return d


def cluster_mean(d, name):
    y = d[name].to_numpy(dtype=float)
    row = dict(n=len(y), firms=d.gvkey.nunique(), dates=d.notice_date.nunique(), mean=y.mean() if len(y) else None,
               median=np.median(y) if len(y) else None, status='insufficient_clusters',
               se_firm=None, se_date=None, se_two_way=None, low=None, high=None, p=None)
    df = min(row['firms'], row['dates'])-1
    if df < 1:
        return row
    firm, stamp = [pd.factorize(d[col])[0] for col in ['gvkey','notice_date']]
    fit = sm.OLS(y, np.ones(len(y))).fit()
    both, left, right = cov_cluster_2groups(fit, firm, stamp, use_correction=True)
    def variance(labels):
        scores = np.bincount(labels, weights=y-y.mean())
        g = len(scores)
        return (scores@scores)*g/(g-1)/(len(y)**2)
    pair = pd.factorize(pd.MultiIndex.from_arrays([firm,stamp]))[0]
    check = variance(firm)+variance(stamp)-variance(pair)
    require(np.isclose(both[0,0],check,atol=1e-15,rtol=1e-9), 'Covariance mismatch')
    row.update(se_firm=np.sqrt(left[0,0]),se_date=np.sqrt(right[0,0]))
    if check <= 0 or np.ptp(y)==0:
        row.update(status='degenerate_covariance')
        return row
    se = np.sqrt(check)
    half = t.ppf(.975,df)*se
    row.update(status='archive_only',se_two_way=se,low=y.mean()-half,high=y.mean()+half,
               p=2*t.sf(abs(y.mean()/se),df))
    return row


def analyze(d):
    comparisons = []
    for var in ('notice_year','repeat_filer','word_count','filing_expectation','provided_delay'):
        x, y = [d.loc[d.included.eq(k),var].dropna() for k in (True,False)]
        pooled = np.sqrt((x.var()+y.var())/2)
        comparisons.append(dict(variable=var, linked_n=len(x), other_n=len(y), linked_mean=x.mean(),
                           other_mean=y.mean(), standardized_difference=(x.mean()-y.mean())/pooled if pooled>0 else None))
    sample = d[d.included]
    common = sample[list(WINDOWS)].notna().all(axis=1)
    rows = []
    for field, width in WINDOWS.items():
        available = sample[field].notna()
        for label,mask in [('available',available),('common', common),
                           ('report_later',available & sample.calendar_gap.gt(width))]:
            section = sample.loc[mask]
            rows.append(dict(window=field, scope=label, near_report=int(section.calendar_gap.between(0,width).sum()),
                             invalid_timing=int((section.calendar_gap.isna() | section.calendar_gap.lt(0)).sum()),
                             **cluster_mean(section,field)))
    table = pd.DataFrame(rows)
    p = pd.to_numeric(table.p)
    table['holm'] = np.where(p.notna(),multipletests(p.fillna(1.),method='holm')[1],np.nan)
    return pd.DataFrame(comparisons), table


def run():
    summary = AUDIT/'market_review/summary.json'
    save(dict(status='INCOMPLETE'), summary)
    lineage = json.loads((AUDIT/'10_validated.json').read_text(encoding='utf-8-sig'))
    require(digest(ARCH)==CONFIG['inputs']['data/reference/car_data.csv'] and
            digest(EVENTS)==lineage['source_sha256'],'Archive or candidate hash disagreement')
    source = strings(EVENTS)
    archive = strings(ARCH)
    d = matched(source,archive)
    selection, means = analyze(d)
    annual = d.groupby('notice_year').included.agg(total='size',linked='sum',share='mean').reset_index()
    tables = dict(selection=selection,means=means,annual=annual)
    for key,table in tables.items():
        save(table, OUT/(key+'.csv'))
    result = dict(status='ARCHIVE_ONLY', candidates=len(source), archive_rows=len(archive),
                  ambiguous=len(source)-len(d), unique_source=len(d), paired=int(d.archive_pair.sum()),
                  linked=int(d.included.sum()), common=int(d.loc[d.included,list(WINDOWS)].notna().all(axis=1).sum()),
                  hypotheses=len(means), inferred=int(means.status.eq('archive_only').sum()),
                  source_sha256=digest(EVENTS), archive_sha256=digest(ARCH),code_sha256=digest(Path(__file__)),
                  table_sha256={name:digest(OUT/(name+'.csv')) for name in tables},
                  limitations='Supplied dates only. Unverified CARs, exposure timing, coverage and security histories.')
    save(result,summary)
    print(result)


if __name__=='__main__':
    run()
