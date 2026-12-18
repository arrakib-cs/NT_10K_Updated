"""Reconcile denominators before rendering the exploratory research brief."""
from pathlib import Path
import json
import base64
import sys
import numpy as np
import pandas as pd
from scipy.stats import t
from statsmodels.stats.multitest import multipletests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.utils.core import (AUDIT,DOCS,EVENTS,FIGURES,KEY,REPORTS,ROOT,TABLES,require,digest,strings,save)
from src.econometrics.models import stars

def read(file):
    return json.loads(file.read_text(encoding='utf-8'))


def csv(name):
    return pd.read_csv(TABLES/(name+'.csv'))


def display(frame):
    return '<div class="scroll">'+frame.to_html(index=False,border=0,na_rep='—',
        float_format=lambda v:f'{v:.4g}',justify='left')+'</div>'


def verify(d,reg,ml):
    require(ml['dataset_sha256']==digest(EVENTS)==read(AUDIT/'10_freeze.json')['sha256'],'Mixed freezes')
    require(list(strings(DOCS/'DATA_DICTIONARY.csv').variable)==list(d),'Dictionary drift')
    require(d[KEY].is_unique and d.event_id.is_unique and d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'Incorrect population')
    require(csv('11_annual').notices.sum()==csv('11_delay').notices.sum()==len(d),'Count discrepancy')
    n=csv('10_attrition').groupby('sample').remaining.last()
    for name,v in n.items():
        require(v==d['eligible_'+name].sum(),name)
    require(ml['train']+ml['pending']+ml['test']==n.prediction,'Unaccounted forecast records')
    membership=csv('ml/membership')
    predictions=csv('ml/predictions')
    require(predictions[KEY].is_unique and len(predictions)==ml['test'] and
            set(membership.loc[membership.main.eq('evaluate'),KEY])==set(predictions[KEY]),'Holdout mismatch')
    registry=strings(DOCS/'MODEL_REGISTRY.csv')
    require(registry.dataset_sha256.eq(digest(EVENTS)).all() and
            all((ROOT/p).exists() for p in registry.model_file),'Model version mismatch')
    require((pd.to_datetime(registry.last_mature)<pd.to_datetime(registry.first_test)).all(),'Immature training label')
    counts=pd.read_csv(AUDIT/'12_estimation_ids.csv').groupby('spec')[KEY].nunique()
    require(reg.n.eq(reg.spec.map(counts)).all(),'Estimate membership mismatch')
    x=reg.loc[reg.se.notna()]
    p=2*t.sf(abs(x.estimate/x.se),x.df)
    margin=t.ppf(.975,x.df)*x.se
    for actual,expected in [(x.p,p),(x.lower,x.estimate-margin),(x.upper,x.estimate+margin),
                            (x.p_holm,multipletests(p,method='holm')[1])]:
        np.testing.assert_allclose(actual,expected,atol=1e-10,rtol=1e-7)
    require(x.stars.fillna('').eq(x.p.map(stars)).all(),'Incorrect stars')
    require(csv('17_selection').rows.sum()==len(d),'Market coverage loss')
    require(d.loc[d.eligible_prediction.eq(1),'outcome_available_date'].gt(
            d.loc[d.eligible_prediction.eq(1),'notice_date']).all(),'Pre-known outcome')
    proof=read(AUDIT/'10_validated.json')
    verified=ROOT/'data/processed/10_validated.csv'
    panel=strings(verified)
    require(proof['source_sha256']==digest(EVENTS) and proof['panel_sha256']==digest(verified),
            'Mixed evidence freezes')
    require(panel[KEY].tolist()==d[KEY].astype(str).tolist() and len(panel)==proof['rows'],
            'Lost, duplicated or reordered annual evidence')
    require(panel.eligible_strict_prediction.eq('0').all(),'Unapproved prediction cohort')
    for col,count in proof['fields'].items():
        require(panel[col].ne('').sum()==count,'Incorrect evidence denominator for '+col)
    reviewed=read(AUDIT/'linkage/summary.json')
    require(reviewed['verified']==proof['fields']['notice_accession'] and
            reviewed['originals']==proof['fields']['annual_accession'] and
            read(AUDIT/'pilot/summary.json')['validated_n']==proof['fields']['blind_id'],
            'Cross-stage evidence totals disagree')
    financial=read(AUDIT/'financial/summary.json')
    require(financial['events_sha256']==digest(EVENTS) and
            financial['linkage_sha256']==digest(ROOT/'data/interim/03_linkage.csv') and
            financial['matched_events']==panel.pit_status.eq('matched').sum(),'Financial lineage conflict')
    for name,n_valid in financial['feature_coverage'].items():
        require(panel[name].ne('').sum()==n_valid,'Lost financial coverage '+name)
    market=read(AUDIT/'market_verified/summary.json')
    require(market['panel_sha256']==proof['panel_sha256'] and
            market['output_sha256']==digest(AUDIT/'market_verified/notice_windows.csv'),'Market lineage conflict')
    queue=strings(AUDIT/'deadlines/priority_cases.csv')
    target=d.provided_delay.lt(0)|d.provided_delay.gt(365)|d.supplied_weekend.eq(True)
    require(queue[KEY].is_unique and set(queue[KEY])==set(d.loc[target,KEY].astype(str)) and
            len(queue)==read(AUDIT/'deadlines/summary.json')['unique_priority'],'Deadline review incomplete')
    checks=dict(evidence_rows=len(panel),priority_records=len(queue),regression_rows=len(x),specifications=len(counts),prediction_models=len(registry),
                held_out=len(predictions),dictionary_fields=len(d.columns),samples=n.to_dict(),gates='passed')
    save(checks,AUDIT/'19_checks.json')


def documents(d,a,ml,market,nlp,attrition):
    form=csv('11_annual')
    peak=form.loc[form.notices.idxmax()]
    dup=pd.read_csv(AUDIT/'02_period_investigation.csv').pattern.value_counts()
    hist=read(ROOT/'output/historical/summary.json')
    bridge=hist.get('disposition',{})
    coverage=read(AUDIT/'10_validated.json')['fields']
    dates=read(AUDIT/'deadlines/summary.json')
    pilot=read(AUDIT/'pilot/summary.json')
    finance=read(AUDIT/'financial/summary.json')
    summary=f"""# Sample construction

The locked input has {a['raw_rows']:,} records and {a['raw_columns']} original fields. Normalizing FORM_FKEY by trimming and uppercasing gives {len(d):,} NT 10-K candidates and {a['notice_forms'].get('NT 10-Q',0):,} quarterly notices outside the analysis. The annual extract spans {int(d.notice_year.min())}–{int(d.notice_year.max())} and {d.gvkey.nunique():,} supplied firms. The peak is {int(peak.notices)} candidates in {int(peak.notice_year)}. The source is a selected merged sample without an independent population denominator.

Source IDs are one-based logical CSV record numbers, scoped to raw SHA-256 {a['source_sha256']}. Event IDs add a candidate prefix. No accessions are inferred. The 06 timing and 07 text tables must each cover exactly the same IDs once. After both joins, the frozen CSV must reproduce every original annual value.

The historical selection replay gave {bridge}. See output/historical/historical_disposition.csv. It is isolated from the new sample. The repeated firm-period groups break down as {dup.to_dict()}. Same notice fields compare filing day and narrative, not every original field. All members stay in the freeze. Distinct days may be revisions and common annual filing dates may be co-filings. Neither can be resolved from the supplied fields.

## Separate reviewed evidence

data/processed/10_validated.csv has the same ordered candidate keys. Reviewed notices number {coverage['notice_accession']:,}, original annual reports {coverage['annual_accession']:,} and evaluable regulatory outcomes {coverage['regulatory_breach']:,}. Additional index notices appear only in output/audit/linkage/unmatched_universe.csv pending scope and identity review. They never change this cohort. See [reviewed inputs](VALIDATED_INPUTS.md).

## Sequential, mutually exclusive losses within each sample

{attrition.to_markdown(index=False)}

The exclusion ledger stores overlapping reasons by record in output/audit/10_exclusions.csv. In this freeze, only the two exploratory samples have positive eligibility. Annual form groups and amendments appear in output/audit/03_forms.csv. Timing checks retain same-day filings for retrospective associations, while prediction requires a future filing day and an unexpired proxy cutoff. This conditions the comparison on eventually matched filings and downstream data quality. It is not a prospective risk set.

The base regression uses {int(csv('12_estimates').iloc[0].n):,} complete cases. See output/audit/12_estimation_ids.csv and output/tables/12_estimates.csv for every sensitivity. For the final forecast origin, {ml['train']:,} records train, {ml['pending']:,} labels remain immature and {ml['test']:,} notices are held out. output/tables/ml/membership.csv identifies each role.

The archived CAR file has {market['archive_n']:,} rows. The one-day-each-side window has {market['archived_one']:,} nonmissing values. Only {market['selection'].get('archived_car',0):,} map to an unambiguous firm and date with consistent short ID and delay. These are coverage diagnostics only.
"""
    (DOCS/'SAMPLE_CONSTRUCTION.md').write_text(summary,encoding='utf8')
    neg=d[d.provided_delay.lt(0)]
    extreme=d[d.provided_delay.gt(365)]
    missing=f"""# Missing evidence and data quality

|Area|Observed in this run|Needed before promotion|
|---|---|---|
|Linkage|{read(AUDIT/'03_crosswalk_summary.json')['cik_populated']} populated CIKs in original crosswalk and {coverage['notice_accession']} independently reviewed notice accessions|Dated entity crosswalk and submissions, complete universe including unresolved issuers and deregistrations|
|Dates|{d.supplied_weekend.sum():,} weekend due dates and {d.accel_after_notice.sum():,} later status periods|Issuer status for the relevant period, filing calendar, rule eligibility, disaster relief and initial annual filing|
|Financials|{d.financial_period_after_notice.sum():,} period ends after notice. No release timestamp in the source.|Public-release vintages, denominator and unit definitions, book equity, auditor histories and valid sector map|
|Text|{nlp['extraction'].get('missing',0)} missing, {nlp['date_status'].get('unverified_date',0)} unverified date candidates|Separate coders, exhibits, original statements and revisions|
|Follow-up|{d.observation_end.isna().sum():,} unknown observation ends in provisional freeze. {coverage['observation_end']} reviewed separately|Verified intake and exit dates, competing events and censoring reasons|
|Returns|{market['populated_daily_return']:,} nonblank event-row returns. Review daily coverage separately.|Licensed daily returns including delistings, verified security histories, timestamps, calendar, reference indexes and factors|

Of {len(neg)} negative recorded delays, {neg.accel_after_notice.sum()} have later status periods and {neg.provisional_resolution_days.ge(0).sum()} resolve on or after notice by the supplied dates. There are {len(extreme)} delays above 365 days. The range is {d.provided_delay.min():g} to {d.provided_delay.max():g} days. A zero or clipped value would change the estimand. The supplied dates require independent verification.

See output/audit/01_raw_variable_missing.csv and 01_annual_variable_missing.csv for original blanks and possible sentinels. Numeric conversion occurs only in declared analysis fields. output/tables/11_missing.csv includes deliberately reserved unverified fields. output/tables/05_financial.csv and output/audit/05_denominator_review.csv distinguish missing, zero, tails and negative values. A reported ratio alone does not identify its denominator or prove negative book equity.

## Separate review queues

The [priority ledger](../output/audit/deadlines/priority_cases.csv) contains {dates['unique_priority']:,} unique cases with {dates['negative_weekend']} negative and {dates['tail_weekend']} long delays also flagged for weekends. {dates['negative_under_all_schedules']} remain negative and {dates['extreme_under_all_schedules']} stay above one year under every ordinary schedule. Rolling nominal due dates and the conditional extension changes {dates['weekend_label_changes']} weekend labels in a hypothetical comparison. Verified schedules number {coverage['statutory_deadline']}. These diagnostics do not alter the proxy.

The pilot assigns {pilot['pilot_n']} cases and reserves {pilot['validation_reserved_n']:,} records for independent sampling. {pilot['validated_n']} validation cases have been adjudicated. The financial stage reports {finance.get('matched_events',0)} events with matches. The market stage reports {read(AUDIT/'market_verified/summary.json')['status']}. See the [intake contracts](VALIDATED_INPUTS.md), [financial inventory](FINANCIAL_INVENTORY.csv), [coding protocol](HUMAN_VALIDATION_PROTOCOL.md) and [SEC plan](SEC_APPROVAL_PLAN.md). Keep all record-level material private.
"""
    (DOCS/'MISSING_DATA_REPORT.md').write_text(missing,encoding='utf8')


def run():
    d=pd.read_csv(EVENTS,low_memory=False)
    a=read(AUDIT/'01_inventory_summary.json')
    ml=read(REPORTS/'ml/summary.json')
    market=read(AUDIT/'17_market.json')
    nlp=read(AUDIT/'nlp_summary.json')
    reg=csv('12_estimates')
    verify(d,reg,ml)
    attrition=csv('10_attrition')
    documents(d,a,ml,market,nlp,attrition)
    base=reg.loc[reg.spec.eq('linear_probability')]
    focus=base.loc[base.term.eq('filing_expectation')].iloc[0]
    paired=csv('ml/paired')
    paired=paired.loc[paired.metric.eq('roc_auc'),['model','reference','estimate','low','high']]
    metrics=csv('ml/metrics')
    cols=['model','roc_auc','pr_auc','average_precision','balanced_accuracy','brier','log_loss']
    extra=paired.loc[paired.model.str.endswith('_HSN') & paired.reference.str.endswith('_HS')]
    links=paired.loc[paired.model.str.endswith('_HS') & paired.reference.str.endswith('_H')]
    require(len(extra)==len(links)==4,'Incomplete nested comparisons')
    n_zero=int((extra.low.le(0)&extra.high.ge(0)).sum())
    n_positive=int(links.low.gt(0).sum())
    pic=base64.b64encode((FIGURES/'11_population.png').read_bytes()).decode('ascii')
    results=['term','estimate','se','lower','upper','p','stars','p_holm']
    different=market.get('Trust_Score_EW_different')
    fields=read(AUDIT/'10_validated.json')['fields']
    dates=read(AUDIT/'deadlines/summary.json')
    pilot=read(AUDIT/'pilot/summary.json')
    version=(f"Across {market['legacy_matched']:,} historical matches, {different:,} scores differ by more than 0.000001. "
             f"{market['legacy_date_conflicts']} firm-year keys disagree on the filing date.") if different is not None else 'Legacy version unavailable.'
    report=f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NT 10-K | Research reconstruction</title>
<style>
body{{font:17px/1.55 Segoe UI,Arial,sans-serif;color:#162f45;max-width:1060px;margin:4% auto;padding:0 4%}}
h1,h2{{font-family:Georgia,serif;line-height:1.18}}h1{{max-width:900px;font-size:clamp(34px,4vw,55px)}}h2{{margin-top:2em}}
h3,small,a{{color:#136960}}p{{max-width:86ch}}.intro{{padding:16px 24px;border-left:5px solid #c16423;background:#f7f3e9}}
img{{max-width:100%}}table{{font:14px/1.6 Consolas,monospace;width:100%;border-collapse:collapse}}
td,th{{padding:6px;text-align:right;white-space:nowrap;border-bottom:1px solid #e0e7e8}}td:first-child,th:first-child{{text-align:left}}
th{{background:#163f59;color:white}}tr:nth-child(even){{background:#f2f7f7}}.scroll{{overflow:auto}}
code{{word-break:break-all}}summary{{color:#146963;cursor:pointer;margin:20px 0}}@media print{{.scroll{{overflow:visible}}table{{font-size:8pt}}tr{{break-inside:avoid}}}}
</style><body>
<small>RESEARCH RECONSTRUCTION &nbsp; / &nbsp; {min(d.notice_year)}–{max(d.notice_year)} &nbsp; / &nbsp; EXPLORATORY</small>
<h1>When Firms Fail to File on Time</h1>
<h3>Disclosure Trust and Machine Learning Prediction of 10-K Filing Delays</h3>
<p class="intro">The analysis asks whether explanations help predict a recorded delay of more than 15 days beyond the supplied due date. The comparisons use provisional dates. See section 6 for independent evidence coverage. These comparisons cannot establish legal violations, honesty or causal effects.</p>
<h2>1 &nbsp; Which notices are represented?</h2>
<p>{len(d):,} annual notices across {d.gvkey.nunique():,} supplied firms. The data contain {a['flags']['negative_provided_delay']} negative delays and {a['flags']['provided_delay_over_365']} over one year. No candidate was dropped from the inventory. The bars include unresolved data-quality cases.</p>
<img alt="Annual notice counts and recorded delay distribution" src="data:image/png;base64,{pic}">
<details><summary>Sequential sample restrictions</summary>{display(attrition)}</details>
<details><summary>Annual counts and industry shares</summary>{display(csv('11_annual'))}{display(csv('11_industry'))}</details>
<h2>2 &nbsp; What does the text contain?</h2>
<p>Rules can flag several topics per notice. Each share uses available text. A hit indicates language related to the topic. Independent coders must assess the reason and whether a statement is a promise. {nlp['date_status'].get('unverified_date',0)} calendar targets await review.</p>
{display(csv('11_reasons'))}
<h2>3 &nbsp; Recorded delays and text cues</h2>
<p>In {int(focus.n):,} complete cases, the estimated difference associated with expectation language was {100*focus.estimate:+.2f} percentage points (95% interval {100*focus.lower:+.2f} to {100*focus.upper:+.2f}). Unobserved severity, selection and deadline error remain possible explanations.</p>
{display(base[results].fillna(''))}
<p>Linear probability model with notice-year and supplied industry effects. Standard errors cluster by firm. Coefficients are probability differences. Stars use unadjusted two-sided p below .10 (*), .05 (**) and .01 (***). Holm correction covers all estimable contrasts in the exploratory regression table.</p>
<details><summary>Expectation cue across specifications and outcome scales</summary>{display(reg.loc[reg.term.eq('filing_expectation'),['spec','model','outcome','n',*results[1:]]].fillna(''))}</details>
<p><a href="../tables/12_estimates.csv">All coefficients of interest, contrasts, scales, sample sizes and controls</a> · <a href="../../docs/METHODOLOGY.md">Interpretation and design</a></p>
<h2>4 &nbsp; Forecasting a provisional outcome</h2>
<p>{ml['test']} notices from {ml['firms']} firms in the chronological holdout. H denotes observed history, HS adds expectation and reason cues, HSN adds text measurements. HF and HT compare equal numbers of filing and style features. Strict comparisons beyond verified public financial risk and promise reliability are blocked.</p>
<p>Adding structured cues to history changed ROC area by {links.estimate.min():+.4f} to {links.estimate.max():+.4f}. For {n_positive} of {len(links)} learners the pointwise interval was entirely positive. Adding further narrative features after those cues changed ROC area by {extra.estimate.min():+.4f} to {extra.estimate.max():+.4f}. The interval included zero for {n_zero} of {len(extra)} learners. These results do not establish value beyond verified financial controls.</p>
{display(metrics[cols])}
<p>PR area uses trapezoidal interpolation. For a constant classifier it interpolates to precision 1 at zero recall and can look artificially high. Average precision gives the observed prevalence for that baseline.</p>
<img alt="Held-out ROC, precision-recall and calibration curves" src="data:image/png;base64,{base64.b64encode((FIGURES/'ml/heldout_curves.png').read_bytes()).decode('ascii')}">
<h3>Paired changes in ROC area</h3>
<p>Each estimate subtracts the reference model on the same observations. The pointwise 95% intervals resample firms, conditional on the fitted models. Multiple exploratory contrasts and a selected sample limit generalization.</p>
{display(paired)}
<p><a href="../tables/ml/intervals.csv">Full uncertainty</a> · <a href="../tables/ml/earlier_metrics.csv">Earlier holdout</a> · <a href="../tables/ml/unseen_metrics.csv">Unseen firms</a></p>
<h2>5 &nbsp; Market and survival evidence</h2>
<p>{market['archived_one']:,} archived three-day returns are available. {version} A filing within a calendar window may contaminate the return attributed to the notice. The screen below uses calendar days. The separate market stage reports {read(AUDIT/'market_verified/summary.json')['status']}. The time-to-filing gate reports {read(AUDIT/'13_survival.json')['eligible']} eligible notices.</p>
{display(csv('17_selection')[['link_status','rows','firms','median_words','repeat_share','report_within_1_calendar','report_within_5_calendar']])}
<h2>6 &nbsp; Independent evidence</h2>
<p>The separate panel preserves the same {len(d):,} candidate keys. It contains {fields['notice_accession']} reviewed notices, {fields['annual_accession']} original filings, {fields['regulatory_breach']} evaluated legal outcomes and {fields['commitment_date']} supported commitments. The {pilot['pilot_n']}-case coding pilot is for calibration only.</p>
<p>The {dates['unique_priority']:,} distinct deadline cases include overlapping flags. Under an ordinary calendar scenario, {dates['weekend_label_changes']} weekend cases change classification. This is a sensitivity check. The estimates above still use the original provisional measure.</p>
<p><a href="../../docs/SEC_APPROVAL_PLAN.md">SEC collection plan</a> · <a href="../audit/linkage/summary.json">Linkage</a> · <a href="../audit/deadlines/summary.json">Calendar</a> · <a href="../../docs/FINANCIAL_INVENTORY.csv">Financial fields</a> · <a href="../audit/10_validated.json">Coverage</a></p>
<h2>Source and reproducibility</h2><p>Raw SHA-256 <code>{a['source_sha256']}</code><br>Frozen events SHA-256 <code>{digest(EVENTS)}</code></p>
<p>Use this report only with a successful <a href="../manifest.json">run manifest</a>. See the <a href="../../docs/RESEARCH_AUDIT_TRACKER.csv">audit tracker</a> and <a href="../../docs/DATA_DICTIONARY.csv">variable register</a> for validation limits.</p></body></html>"""
    (REPORTS/'research.html').write_text(report,encoding='utf8')
    print('Report rendered, all cross-stage checks passed')


if __name__=='__main__':
    run()
