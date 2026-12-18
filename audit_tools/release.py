"""Produce a private local dashboard and a deterministic allowlisted aggregate evaluation archive."""
from pathlib import Path
import json, hashlib, html, re, sys, zipfile
from collections import Counter
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.package_project import members,PRIVATE
from audit_tools.verify_release import verify_file,require
FINAL=ROOT/'output/final'
DOCS=ROOT/'docs'
EXPORT=ROOT/'output/package/NT10K_evaluation.zip'

def sha(path):
    with (ROOT/path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def read(name):return json.loads((ROOT/name).read_text(encoding='utf8'))
def write(path,text):path.write_text(text.rstrip()+'\n',encoding='utf8')
def encode(data):return json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
def audit(name):return read('output/audit/'+name+'.json')
def csv(name):return pd.read_csv(ROOT/'output'/name)
def point(x):return f"{x.estimate:+.4f} [{x.low:+.4f}, {x.high:+.4f}]"
def pp(x):return f"{100*x.estimate:+.2f} pp [{100*x.lower:+.2f}, {100*x.upper:+.2f}]"
def row(df,**keys):
    for k,v in keys.items():df=df[df[k]==v]
    require(len(df)==1,'Not unique '+str(keys))
    return df.iloc[0]

def inputs():
    m=read('output/manifest.json')
    require(m['state']=='SUCCESS_WITH_RESEARCH_BLOCKS' and not any(m['tests'][k] for k in ['errors','failures','skipped']),'Run incomplete')
    require(m==read(m['logs']+'/manifest.json'),'Log mismatch')
    for section in ('code','inputs','supporting_inputs','outputs'):
        for k,v in m[section].items():
            require((ROOT/k).resolve().is_relative_to(ROOT) and sha(k)==v,'Rerun for changed '+k)
    for k in ('src','scripts','tests','config'):
        for p in (ROOT/k).rglob('*'):
            if p.suffix in ('.py','.json','.html','.txt','.csv'):
                require(p.relative_to(ROOT).as_posix() in m['code'],'New source '+str(p))
    for d in ['sec','public','validated']:
        for p in (ROOT/'data/external'/d).rglob('*'):
            if p.is_file():require(p.relative_to(ROOT).as_posix() in m['supporting_inputs'],'New input '+str(p))
    require(hashlib.sha256(json.dumps(m['code'],sort_keys=True).encode()).hexdigest()==m['code_sha256'],'Invalid code hash')
    return m

def reports(m):
    b=read('docs/baseline_inventory.json')
    v=audit('verification/summary')
    pilot=audit('document_pilot/summary')
    u=audit('universe/summary')
    f=audit('financial/summary')
    sec=audit('sec/summary')
    al=audit('measurement/summary')
    ext=audit('extension/summary')
    gates=audit('19_checks')
    checks=audit('independent/certification')
    stats=audit('independent/stats')
    market=audit('market_review/summary')
    docs=csv('audit/sec/sources.csv').query("kind=='document'")
    raw=audit('01_inventory_summary')
    record=csv('audit/verification/selection.csv')
    diff=row(record,scope='SEC',grouping='source_lead',indicator='no_observed_original')
    reg=csv('tables/independent/design_diagnostics.csv')
    main=row(reg,spec='reference')
    adjusted=row(reg,spec='additional_problem_cues')
    placebo=row(reg,spec='past_outcome_placebo')
    est=csv('tables/12_estimates.csv')
    within=row(est,spec='firm_year',term='filing_expectation')
    old=csv('tables/benchmarks/metrics.csv')
    old_delta=csv('tables/benchmarks/paired.csv')
    result=row(old,model='Ridge_HSN_text',period='main')
    delta=lambda period:row(old_delta,model='Ridge_HSN_text',reference='Ridge_HSN',metric='roc_auc',period=period)
    metrics=csv('audit/extension/metrics.csv')
    paired=csv('audit/extension/paired.csv')
    tests=csv('audit/extension/tests.csv')
    subset=metrics[metrics.period=='main']
    novel=metrics[metrics.period=='main_novel']
    best=subset.loc[subset.roc_auc.idxmax()]
    loss=subset.loc[subset.log_loss.idxmin()]
    base=row(subset,model='Ridge_clean')
    i=row(csv('audit/extension/intervals.csv'),model=best.model,period='main',metric='roc_auc')
    def change(model,metric='roc_auc',period='main'):
        return row(paired,model=model,reference='Ridge_clean',metric=metric,period=period)
    a=change('Ridge_chars')
    w=change('Ridge_words','log_loss','main_novel')
    track=pd.read_csv(DOCS/'RESEARCH_AUDIT_TRACKER.csv')
    status=track.status.value_counts().to_dict()
    verified=status['FIXED_AND_VERIFIED']
    require(raw['nt10k_rows']==v['source_candidates']==gates['evidence_rows']==al['candidates']==b['annual'] and
            v['sec_candidates']==u['notices'] and len(track)==track.issue_id.nunique()==56,'Cohort mismatch')
    require(abs(result.roc_auc-b['auc'])<1e-10,'Investigate benchmark change')
    require(not any([v['verified_originals'],v['regulatory_observed'],v['strict_prediction'],al['trust_scored'],
        al['human_validated'],ext['confirmatory'],f['matched_events'],gates['samples']['market'],gates['samples']['survival']]),
        'Evidence changed. Reappraise claims before a new release.')
    require(pilot['pairs']==50 and pilot['header_pair']==50 and v['pilot_outstanding']==0,'Incomplete pilot')
    storage=read('output/final/storage_plan.json')
    packet=read('output/restricted_review/manifest.json')
    issues='\n'.join(f'|{k}|{n}|' for k,n in status.items())
    p=pilot
    out={}
    def add(name,title,content):
        path=DOCS/(name+'.md')
        write(path,'# '+title+'\n\n'+content.strip()+f"\n\n*Evaluation {m['run_id']} · [Dashboard](../output/final/dashboard.html) · [Audit](FINAL_RESEARCH_AUDIT.md)*\n")
        out[name]=title
    add('VERIFIED_SAMPLE_REPORT','What the filing evidence establishes',f"""
**No event qualifies for the verified prediction sample.** The pilot covers {p['pairs']} pairs sampled from the high-information leads, two per year. {p['source_consistent']} satisfy the mechanical two-document screen. Their identity, public disclosure time, legal calendar and follow-up remain subject to independent review.

|Evidence unit|Count|Meaning|
|---|---:|---|
|Original rows|{raw['raw_rows']:,}|{raw['raw_columns']} fields preserved|
|Annual source rows|{v['source_candidates']:,}|{raw['unique_gvkey']:,} supplied firm keys|
|Historical selection|{v['historical_retained']:,}|Only the archive excludes 24 missing texts and 43 firm-year collisions|
|Public NT issuer-accession keys|{u['notices']:,}|{u['issuers']:,} issuers, {u['study_quarters']} study quarters|
|Agreeing index and submissions keys with date|{sec['bulk']['index_submission_agreement']:,}|{sec['bulk']['absent_in_submissions']} missing in submissions. All stay in review.|
|Unique original supported by metadata|{v['metadata_pairs']:,}|Index, period, issuer and clock screen before full-document requirements|
|No observed original in reconciliation|{u['statuses'].get('unresolved',0):,}|Outcome unknown. No imputed nonfiling or observation end.|
|Source leads|{v['source_leads']:,}|One-to-one screens against supplied dates, up from 4,991 before support was integrated|
|Paired submissions retrieved|{p['header_pair']:,}|{p['all_source_fields_agree']} pairs agree with the proposed forms, dates and periods|
|Reviewed original reports|{v['verified_originals']}|A dated issuer history and adjudication are required|
|Public candidate annual financial facts|{v['candidate_financial']:,}|Prior period screens. {v['reviewed_pit']} pass the reviewed vintage gate.|

The local-only private event review packet at output/restricted_review/index.html assembles the 50 pairs, including excerpts, original hashes, missing acceptance times and a blank independent reviewer worksheet. It detected {packet['later_cover_cues']} candidate filing-status excerpts. A later cover page serves retrospective verification only. No category or eligibility value is assigned from it. The six early pairs from 2000 through 2002 have clock or document issues. A 2003 case has a revised notice. Resolve those seven first. The packet is excluded from the evaluation ZIP and must stay separate from blinded annotation.

The {u['supporting_quarters']} extra quarters contain {u['supporting_index_notices']:,} indexed support notices outside 2000–2024. They inform lookback and follow-up. A partial terminal quarter cannot establish a completed observation period. The 41,073 public keys and the vendor records have different units. Do not subtract them to estimate exclusions. See [attrition](../output/audit/verification/attrition.csv), [yearly denominators](../output/audit/verification/annual.csv), [coverage](../output/audit/verification/coverage.csv), [exceptions](../output/audit/verification/flag_counts.csv) and [methods](SEC_VERIFICATION_METHODS.md).

## Source pilot and failure ledger

The [new follow-up](SEC_VERIFICATION_REPORT.md) covers 98 additional notices with no original in the metadata. It stays outside the paired pilot.

The study received {int((docs.method=='GET').sum())} document GET attempts across the paired pilot and the new no-original sample, with {v['failed_attempts']} failed attempt receipts across SEC acquisition. Three additional timeout receipts concern one successfully recovered follow-up notice. One original used a legacy wrapper, two early primary payloads lacked a filename and a large annual filing exceeded the original byte cap. The parser now preserves structurally bounded early records without inventing a filename. Blank names still prevent header confirmation. The public submission size justified a 256 MiB allowance restricted to that one report. Three originals were registered locally after checks. The large report was downloaded again. The updated pilot digest is `{p['plan_sha256']}`. The approved target keys stayed fixed. The revised cap changes the request fingerprint.

All {p['notice_available']} notices and {p['report_available']} annual documents are present. {p['original_agrees']} annual accessions agree with the original selected by the metadata screen. For the 50 selected pairs, overlapping review flags are {json.dumps(p['flags'],sort_keys=True)}. The exception counts can overlap. The filing ledger matches {sec['documents_matched']} of the 198 stored documents to the submissions fields, including primary filenames. The private review queue preserves the requested accessions and original evidence hashes. A successful header match does not establish issuer continuity, a valid extension or exact dissemination. Only {p['part_ii'].get('checked',0)} Part II marks were read as checked, {p['part_ii'].get('ambiguous',0)} were ambiguous and {p['part_ii'].get('unknown',0)} remained unknown. Do not infer eligibility from these marks.

Part III sections yielded {p['section'].get('candidate',0)} candidates. On {p['compared']} nonempty comparable text pairs, the median Jaccard overlap of case-folded word-trigram sets was {p['median_word_trigram_jaccard']:.3f}. {p['exact_shingle_sets']} shared all shingles. These checks compare source text to the extracted candidate section. Boundaries, formatting and standard instructions can explain differences. No manual accuracy rate is inferred. The pilot conditions on proposed observed filings. It cannot estimate the rate of omissions among harder cases.

## Selection and public controls

Among {int(diff.included_n):,} public source leads, {diff.included_rate:.1%} lack an observed same-period original compared with {diff.other_rate:.1%} of {int(diff.other_n):,} other public keys. The difference is {100*diff.difference:+.2f} percentage points with issuer-cluster interval [{100*diff.lower95:+.2f}, {100*diff.upper95:+.2f}]. This gap is partly mechanical because the screen uses a supplied filing date. It illustrates the danger of evaluating only matched cases. [Selection table](../output/audit/verification/selection.csv).

The [financial review](../output/audit/verification/finance_coverage.csv) separates genuine zeros, negative values, revisions and missing fields. A field-level availability count can exceed the number of notices with a usable positive denominator. The {audit('06_eligibility')['known_prior_outcomes']:,} supplied histories with earlier outcomes remain left-truncated proxies. No denominators, industry assignments or auditor histories have been promoted into a verified forecast.
""")
    add('TRUST_SCORE_VALIDATION_REPORT','Validation of disclosure measures',f"""
**Validation withheld.** There are {al['human_validated']} independently adjudicated records and {al['trust_scored']} validated scores among {al['candidates']:,} candidates. Neither lexical precision nor the meaning of a proposed score has been established. The new contribution is an auditable measurement design with separate constructs and release criteria. [Methods](TRUST_SCORE_METHODOLOGY.md) and [reader supplement](MEASUREMENT_MANUAL.md).

|Diagnostic|Result|Interpretation|
|---|---:|---|
|Usable narratives|{al['usable']:,}|Blank text remains unknown|
|Mapped spans|{al['raw_mapped']:,}|{al['raw_unresolved']} unresolved raw offsets. Location checks cannot validate labels.|
|Explicit-date screens under the narrower rule|{al['date_plans']:,}|No verified fulfillment labels|
|Prior comparable narratives|{al['prior_comparable']:,}|{al['overlap_flags']:,} flagged at Jaccard ≥0.8|
|Prior verified commitments|{al['prior_verified_commitment']}|No opportunity to estimate reliability|
|Calibration cases|{al['pilot']}|Two independent forms prepared|
|Reserved cases|{al['reserved']:,}|{al['assigned_validation']} validation assignments released|

The first principal component explains {al['pca']['variance']:.1%} of variance in four detection indicators on {al['pca']['training_n']} readable calibration cases before 2020. [Weight sensitivity](../output/audit/measurement/sensitivity.csv) covers {al['pca']['comparison_n']} separate later observations. Collinearity among automated cues cannot establish convergence with independent judgments. Internal consistency cannot validate a formative combination. The 0–100 score, latent factors, invariance conclusions, predictive score ablations and any ranking of issuers remain withheld.

A provisional design samples {al['validation_plan_n']} components for a common proportion under simplified precision assumptions. Use the [precision](../output/audit/measurement/precision.csv) and [power](../output/audit/measurement/power.csv) grids to revise the design after calibration, with separate denominators for positive cases. Size strata lack verified point-in-time assets. No observed agreement, kappa, span accuracy, precision or recall can be reported until two independent sheets and adjudication are available. Reader files and assignments remain private.
""")

    table=novel[['model','n','roc_auc','average_precision','log_loss','brier','balanced_accuracy']].to_markdown(index=False,floatfmt='.4f')
    add('ML_BENCHMARK_REPORT','Does additional text improve forecasts?',f"""
**Exploratory only.** The primary future question remains unanswered. All 2020–24 observations have been inspected. The proxy selects cases with an observed original and uses delay over 15 calendar days after the supplied deadline. New comparisons exclude the cutoff day, use a seven-day training embargo and refit transformations, vocabularies and low-rank projections chronologically. Evaluation uses original prevalence. [Exact schedule and model grid](BENCHMARK_EXTENSION.md).

|Comparison|Notices|ROC AUC or paired change with 95% interval|
|---|---:|---|
|Earlier ridge with word text|{int(result.n)}|{result.roc_auc:.4f}|
|Earlier word increment|{int(result.n)}|{point(delta('main'))}|
|Earlier word increment, previously unseen firms|{int(row(old,model='Ridge_HSN_text',period='unseen_firm').n)}|{point(delta('unseen_firm'))}|
|New ridge with structured and narrative cues|{int(base.n)}|{base.roc_auc:.4f}|
|New ridge with added characters|{int(best.n)}|{i.estimate:.4f} [{i.low:.4f}, {i.high:.4f}]|
|Paired character increment|{int(best.n)}|{point(a)}|
|Paired word increment on unfamiliar templates|{int(w.n) if 'n' in w else ext['evaluated']['main_novel']['rows']}|{point(change('Ridge_words','roc_auc','main_novel'))}|

On the wider new historical test set the largest observed AUC is {best.roc_auc:.4f} for {best.model}. The lowest mean log loss is {loss.log_loss:.4f} for {loss.model}. This is a descriptive ranking. Selection on this table would bias a new test. Compare within each cohort. Subtracting the new best AUC from the old headline mixes methods and eligibility. Both individual and paired intervals condition on fitted models and resample issuers 1,000 times. Estimates for the top ranked model are subject to selection.

The designated exploratory word contrast on unfamiliar templates changes log loss by {point(w)}. Negative values favor text. Its Holm-adjusted p-value is {row(tests,model='Ridge_words',reference='Ridge_clean',period='main_novel').p_holm:.3f} across {len(tests)} paired log-loss tests. In the earlier unfamiliar-template window the corresponding estimate was {point(change('Ridge_words','log_loss','earlier_novel'))}. The results remain compatible with gains and losses.

## All extension fits on unfamiliar templates

{table}

The earlier benchmark includes L1, L2, elastic net, spline logistic, random forest, XGBoost and text models. The extension adds character n-grams, latent semantic projections, extra trees, histogram boosting, unpenalized logistic regression, rolling history and two ensembles. [All periods](../output/audit/extension/metrics.csv), [calibration](../output/audit/extension/calibration.png), [intervals](../output/audit/extension/intervals.csv), [original model suite](../output/tables/benchmarks/metrics.csv) and [paired contrasts](../output/audit/extension/paired.csv) include unfavorable outcomes.

LightGBM and CatBoost were outside the locked environment. Adding more estimators to a proxy would not address selection. No contextual model with demonstrated time-safe weights, permissible text handling and validated extractions was available. No neural or fine-tuned model is claimed. Financial-only, validated-component and confirmatory comparisons remain blocked. The [P2 proposal](../config/extension.json) records the new unconditional, history, financial, notice, validated-component, text and ensemble sequence. It supersedes P1 layer names for future use. The primary comparison holds the learner fixed.
""")
    add('ECONOMETRIC_RESULTS_REPORT','How sensitive is the association to the adjustment set?',f"""
The primary historical estimand is the adjusted difference in the probability of the supplied delay screen between notices with and without a filing-expectation cue. An expectation cue can include hedging. The comparison is observational and conditions on supplied matches. All results are exploratory. Intervals below are pointwise 95% firm-cluster intervals in percentage points.

|Model|n|Estimate and interval|
|---|---:|---|
|Accounting and audit cues, log length, repeat status, industry and notice year|{int(main.n):,}|{pp(main)}|
|Additional problem categories and squared log length|{int(adjusted.n):,}|{pp(adjusted)}|
|Firm and year effects|{int(within.n):,}|{pp(within)}|
|Previous outcome as timing placebo|{int(placebo.n):,}|{pp(placebo)}|

The reference estimate corresponds to about {abs(1000*main.estimate):.1f} fewer screen positives per 1,000 otherwise comparable notices. The interval spans both directions. The cue explains {main.partial_r2:.4%} of the variation left after removing the other regressors. Its variance inflation factor is {main.vif_cue:.2f}. Adding problem cues reduces the magnitude on identical IDs. Unobserved accounting difficulty and selection into the observed cohort remain plausible explanations.

The temporal placebo associates the current cue with the most recent known prior screen. A current statement cannot change a prior filing. The test may capture persistent firm characteristics or responses to past delays. A wide interval cannot establish absence of confounding. Separate tests compare the current outcome with and without the past screen on identical cases. The diagnostic family uses Holm across five estimates. The original regression family covers {stats['terms']} contrasts in {stats['models']} specifications. Independent recalculation found a maximum coefficient discrepancy of {stats['max_errors']['estimate_error']:.2g}.

[Full coefficients and inference](../output/tables/12_estimates.csv) · [Additional models](../output/tables/independent/design_diagnostics.csv) · [Independent checks](../output/tables/independent/coefficients.csv) · [Methods](METHODOLOGY.md)

The verified panel does not support deadline regressions, managerial performance, time-to-event estimates or competing-risk incidence. No substitution of unmatched outcomes or universal censoring dates was made. See [survival methods](SURVIVAL.md) and [risk sets](COMPETING_RISKS.md).
""")
    add('ROBUSTNESS_AND_ABLATION_REPORT','Where the findings change',f"""
**Exploratory.** The new 2020–24 comparison removes boundary notices before fitting. It retains {int(base.n)} records and then evaluates {ext['evaluated']['main_novel']['rows']} with usable text and maximum prior shingle similarity below 0.80. Templates are screened against earlier eligible records. No shingle vocabulary or future outcome enters the similarity rule. Character features change AUC by {point(change('Ridge_chars','roc_auc','main_novel'))} on the restricted subset. The paired change in earlier 2016–19 log loss is {point(change('Ridge_chars','log_loss','earlier'))}. Higher discrimination need not imply better-calibrated probabilities.

[Feature removal](../output/tables/benchmarks/paired.csv) compares history, filing cues, reasons and text. [Model diagnostics](../output/audit/extension/tests.csv) cover all 56 exploratory loss tests. [Calendar omissions](../output/audit/extension/calendar.csv) assess sensitivity to single test years. [Weight sensitivity](../output/audit/measurement/sensitivity.csv) measures agreement of detection summaries only. No validated Trust component was available to ablate. Subgroup errors for industry, reported asset scale, history, stress and severity are descriptive. Some strata use retrospectively observed attributes that are excluded from model fitting.

The minimum forest impurity reduction was {checks['min_gini']:.4f}. The signed permutation change reached {checks['min_permutation']:.5f}. The maximum absolute prediction error from summing local XGBoost log-odds contributions was {checks['max_shap_error']:.3g}. These are properties of fitted functions. The [coefficient stability table](../output/audit/extension/stability.csv) uses training-block standardized scales. Interpret correlated words and rescaled variables cautiously.

Accounting for weekends and screened closures changes {stats['calendar_changes']:,} reference-cohort proxy labels under assumed eligibility. The [misclassification calculation](../output/tables/independent/misclassification.csv) asks how sensitive the coefficient is to targeted errors, without modifying observations. [Year omission](../output/tables/independent/omit_year.csv), [selection bounds](../output/tables/independent/selection.csv) and [sensitivity estimates](../output/tables/independent/sensitivity.csv) address separate risks. Time from notice to resolution and missed extension have different starting dates.

[Hypothetical review scenarios](../output/audit/extension/utility.csv) use TP/n minus FP/n times t/(1−t). Threshold t expresses a hypothetical trade-off. No dollar gain, causal welfare effect or optimal action is identified. The archived study has {market['linked']:,} unambiguous short-window links among {market['candidates']:,} candidates. Daily benchmark factors cover {audit('independent/factors')['daily_observations']:,} sessions for review, but issuer returns and dated security links remain missing. [Archive diagnostics](MARKET_REVIEW.md) do not establish an investor-attention mechanism.
""")
    add('REMAINING_BLOCKERS','Evidence required to proceed',f"""
**Storage constraint.** The outstanding SEC document plan covers {storage['requests']:,} notices and related submissions. Their listed sizes total {storage['listed_GiB']:.1f} GiB before indexes, temporary files, parsing and other work. The project drive had about {__import__('shutil').disk_usage(ROOT).free/1024**3:.1f} GiB available during review. Even without transfer time, the existing 1.1-second spacing implies {storage['min_wait_hours']:.1f} hours. {storage['above_regular_limit']} documents exceed the ordinary single-response limit. The [request budget](../output/final/storage_plan.json) reconciles the plan to the public bulk archive by CIK and accession. These are listed sizes, not observed transfer volumes. The review requires substantially more local space or an approved alternative preservation strategy. No original has been deleted or moved to make room.

1. **Identity and timing.** Review the {p['pairs']} pair files in the private output/audit/document_pilot/review_queue.csv, including {p['pairs']-p['source_consistent']} with unresolved screen conflicts. Confirm dated bidirectional issuer mappings, originals, amendments, public timestamps and linked source hashes. Review the unresolved population independently, including notices without a clear original. The pilot deliberately overrepresents likely matches. Expanding to thousands of filings requires a coverage and storage plan after this review.
2. **Endpoints.** Document the historical issuer class, filing regime, closure calendar, special relief, conditions and relevant exhibits for each period. Establish continuous coverage through the applicable deadline or competing exit. Confirm legal and voluntary clocks separately. Use the [input contract](VALIDATED_INPUTS.md). Never infer absence from a missing file.
3. **Point-in-time risk.** Verify publication dates, release versions, units, asset and equity denominators, auditor and industry histories, trading availability and nonfinancial risk controls. Review amended values only as of their actual releases. Start with [public candidates](PUBLIC_FINANCE.md) and [financial vintages](FINANCIAL_VINTAGES.md).
4. **Measurement.** Two independent readers must complete the private 60-case calibration assignments without outcomes. A separate adjudicator must resolve differences. Freeze the manual and precision plan before releasing held-out assignments. Neither this audit nor an AI substitute supplies those judgments.
5. **Future test.** Independently timestamp the full feature and evidence contract, fitted pipeline, eligibility, tuning and prior outcomes before accrual. If that cannot happen in time, choose a later untouched window. Do not open the 2027–29 proposal retroactively.
6. **Complementary markets.** Supply authorized security histories, timestamped disclosures, exchange sessions, delisting-adjusted daily returns and confounder review. Aggregate factors alone cannot reconstruct any CAR.
7. **Historical archive.** The previous archive settings point outside the permitted root. The private snapshot preserves the earlier replay. The present run reconstructed selection from raw records. Optional table and legacy ML reruns need authorized in-root archival copies. External publication and sharing of private materials were excluded.
""")
    add('JOURNAL_READINESS_REPORT','Journal readiness decision',f"""
**Hold submission of the empirical claims.** A software audit is reproducible on the authorized local inputs. The evidence is insufficient for either central contribution as a validated empirical finding.

|Claim|Strongest available evidence|Release condition|
|---|---|---|
|Disclosure measurement|Source offsets, alternative cue definitions, pilot and sampling protocol|Independent labels, construct evidence, stability and missingness analysis|
|Incremental prediction|Exploratory tests on matched historical cases with issuer uncertainty|Verified outcomes, public risk controls and sealed B4 versus B3 predictions|
|Managerial filing commitments|Date and revision screens|Dated voluntary terms, independent review, fulfillment and observable histories|
|Economic significance|Sensitivity and hypothetical decision curves|Defensible decision context, costs and coverage|
|Market response|Archived selection diagnostics|Verified security and daily event panel|

The sharpened question is whether evidence of remediation and previously fulfilled voluntary commitments changes the predictive content of a notice after controlling for problem type, chronic lateness and public firm risk. The [literature comparison](LITERATURE_AND_NOVELTY_REPORT.md) shows why declarations, reasons and market reactions alone do not establish a new contribution. A precise null would also be informative. The uncertainty here leaves both gains and deterioration plausible.

The next defensible milestone is a reviewed linkage pilot plus independent calibration, with a documented plan for unresolved cases. No claim of managerial honesty, causality, novelty priority or journal acceptance is supported.
""")

    add('REPRODUCIBILITY_REPORT','Reproduction and integrity checks',f"""
Master run `{m['run_id']}` ended **{m['state']}**. The local release verified {len(m['inputs'])} fixed source hashes, {len(m['supporting_inputs'])} supporting fingerprints, {len(m['code'])} code, protocol and configuration files, and {len(m['outputs'])} listed outputs including validation logs. The manifest and the run log copy agree.

The standard 64-bit CPython 3.12 environment uses locked binary dependencies in requirements.txt. The pip check returned "{m['pip_check']}" With seed {m['seeds']['rebuild']} the synthetic suite ran {m['tests']['tests']} tests with {m['tests']['passed']} passes, {m['tests']['failures']} failures, {m['tests']['errors']} errors and {m['tests']['skipped']} skips. See the private {m['logs']}/tests.log for warnings. Passing fixtures do not certify event evidence.

The baseline SHA-256 inventory and private pre-edit snapshot reconcile in [BASELINE_AUDIT.md](BASELINE_AUDIT.md). The previous {b['passed']} tests are verified by archived JUnit. The then-existing expanded tree passed {b['retest']['passed']} before new implementation. An intermediate offline run with one pilot document passed 236 tests. Collection failures and recovery are documented in [the sample report](VERIFIED_SAMPLE_REPORT.md). No duplicate receipt was counted as a second filing. The aggregate record is the [public manifest](../output/final/manifest_public.json), with private paths and event IDs omitted. Code SHA-256 `{m['code_sha256']}`. For internal audit use output/manifest.json.

## Reproduce from the project root

1. For local replication use the authorized four inputs, the same selected SEC objects, original receipts, bulk archives and applicable private review evidence. The aggregate ZIP deliberately excludes them. Follow README.md to use .venv_nt10k. Historical overrides outside the permitted root are skipped.
2. Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\\run_evaluation.ps1`. The master script checks inputs and synthetic fixtures first. Results are current only under a matching successful manifest. A failed run retains its failure log. A restart can revalidate expensive SEC and public-fact stages against byte hashes, dependencies and upstream outputs. The evidence-only mode cannot certify the full analysis.
3. For an independent package check run `.\\.venv_nt10k\\Scripts\\python.exe audit_tools/verify_release.py output/package/NT10K_evaluation.zip` from the workspace. With an extracted audit package the verifier also works with a standard Python 3.12 interpreter and the original ZIP path. It verifies all members, table totals, audit IDs and confusion counts. Full retraining requires authorized inputs.
4. audit_tools/release.py checks the master run again and renders the reports, dashboard and ZIP. Do not treat a report from a prior run as current. Package hashes cover separate release tooling and prose. The external ZIP contains aggregated predictions and calibration diagnostics only. Synthetic validation never enters an empirical table.

Independent recomputation covered {checks['checks']} model-period records. Maximum AUC discrepancy {checks['max_auc_error']:.2g} and maximum log-loss discrepancy {checks['max_loss_error']:.2g}. The model matrix preserves identical IDs for each comparison. Full event-level predictions, attribution rows, filed narratives, coding forms, local settings, fitted objects and contact information stay private. No public upload occurred.
""")
    add('FINAL_RESEARCH_AUDIT','When firms fail to file on time',f"""
**The rebuild supports an exploratory paper draft and replication audit. It does not yet support a validated Trust score or confirmatory prediction claim.** In the 2020–24 historical comparison, adding word features to the baseline cues on {ext['evaluated']['main_novel']['rows']} notices with unfamiliar templates changed mean log loss by {point(w)}. The interval includes no change. The [dashboard](../output/final/dashboard.html) separates coverage, model results and independent verification.

|Research stage|Before this revision|Current evidence|
|---|---|---|
|1. Baseline|{b['passed']} tests in last master log, {b['retest']['passed']} in existing tree, 10 changed result hashes|{m['tests']['passed']} passed. Source, code and output hashes rechecked.|
|2. Filing database|{b['sec_keys']:,} local index keys, stale status recorded no quarters. One complete notice file.|{u['study_quarters']} study and {u['supporting_quarters']} supporting quarters. {p['header_pair']} pilot pairs retrieved, {p['source_consistent']} pass automated screening and {v['verified_originals']} adjudicated originals.|
|3. Prior information|Supplied financial dates and unreviewed bulk matches|{v['candidate_financial']:,} public candidate matches, {v['reviewed_pit']} reviewed. Indexed histories at three windows.|
|4. Measurement|Rule hits and 60 blinded pilot records|{al['raw_mapped']:,} source offsets, {al['weight_comparisons']} weighting checks and an independent validation design. No human validation.|
|5. Benchmarks|Ridge with text {result.roc_auc:.4f} AUC on {int(result.n)} cases|Exact benchmark reproduced. Verified B0–B6 comparison withheld.|
|6. Incremental tests|Exact-text sensitivity|{ext['evaluated']['main']['models']} models with cutoff removal, temporal embargo, near-template and ensemble checks. Peak {best.roc_auc:.4f} AUC on {int(best.n)} cases after excluding nine boundary cases.|
|7. Other analyses|{stats['models']} proxy specifications and archive-only returns|Additional partial fit and negative-control checks. Survival and daily event studies remain blocked.|
|8. Reproduction|Output drift after manual stages|{checks['checks']} model-period checks and {stats['terms']} independent regression checks.|
|9. Scientific audit|{b['issues']['FIXED_AND_VERIFIED']} narrow corrections verified|{verified} narrow fixes verified. All {len(track)} dispositions, evidence requirements and residual threats retained.|

The review upgrades issues 35, 37 and 39 for comparable IDs within cohorts, separation of Gini and signed permutation effects, and distinct penalized fits. The mean absolute L1 versus L2 probability difference on the common HSN records was {checks['mean_L1_L2_distance']:.5f}. Other unresolved aspects of selection, vintage risk and causal interpretation stay open. [Full register](RESEARCH_AUDIT_TRACKER.csv). Historical claims in it refer to the frozen archive review and are separate from the current run.

|Disposition|Count|
|---|---:|
{issues}

## Research decision

Use failure to meet the verified applicable filing cutoff as the proposed primary outcome. It is observable in principle for a continuously followed unresolved case even when an eventual filing is absent, and it makes Part II and prior failures meaningful controls. Include the conditional extension only with supporting evidence. Require the deadline to be ahead at public notice dissemination. Separate elapsed time, exact voluntary commitment failure and competing exits. Never treat failed eligibility, censored status or uncertain dates as a verified positive or negative. No confirmed outcome was inferred from the historical proxy.

The primary future estimand is the paired difference in mean log loss, P2 B4 minus B3, on identical eligible notices. Historical explanations may reveal capacity or unobserved severity. Association tests do not distinguish those channels. The competing hypotheses, maturity cutoffs, learner, tuning and secondary family are documented in [P2](../config/extension.json). The proposal is locally versioned. Independent time-stamping, measurement validation and a genuinely untouched evaluation window remain essential.

[Sample verification](VERIFIED_SAMPLE_REPORT.md) · [Measurement](TRUST_SCORE_METHODOLOGY.md) · [Validation](TRUST_SCORE_VALIDATION_REPORT.md) · [Forecasts](ML_BENCHMARK_REPORT.md) · [Econometrics](ECONOMETRIC_RESULTS_REPORT.md) · [Robustness](ROBUSTNESS_AND_ABLATION_REPORT.md) · [Literature](LITERATURE_AND_NOVELTY_REPORT.md) · [Reproduction](REPRODUCIBILITY_REPORT.md) · [Blockers](REMAINING_BLOCKERS.md) · [Readiness](JOURNAL_READINESS_REPORT.md)
""")
    out.update(TRUST_SCORE_METHODOLOGY='Disclosure measurement methods',LITERATURE_AND_NOVELTY_REPORT='Literature and novelty')
    summary=dict(run=m['run_id'],supplied=v['source_candidates'],historical_retained=v['historical_retained'],sec_candidates=v['sec_candidates'],
        metadata_pairs=v['metadata_pairs'],verified_originals=v['verified_originals'],strict_prediction=v['strict_prediction'],
        review_pairs=p['source_consistent'],validated_scores=al['trust_scored'],human_validated=al['human_validated'],tests=m['tests'],
        historical_auc=result.roc_auc,historical_n=int(result.n),extension_n=int(best.n),highest_auc=best.roc_auc,
        best_by_auc=best.model,best_by_loss=loss.model,character_delta_auc=[a.estimate,a.low,a.high],
        word_delta_loss_unfamiliar=[w.estimate,w.low,w.high],word_n=int(novel.n.iloc[0]),
        regression=[main.estimate,main.lower,main.upper],regression_n=int(main.n),status=status,confirmatory=0)
    write(FINAL/'dashboard.json',encode(summary))
    return out,summary,paired,metrics

def dashboard(out,s,paired,metrics):
    """Self-contained aggregate dashboard. No network calls and no per-document values."""
    charts={}
    tabs={'main':'2020–24','main_novel':'2020–24 · unfamiliar','earlier':'2016–19','earlier_novel':'2016–19 · unfamiliar'}
    labels={'Ridge_words':'Word n-grams','Ridge_chars':'Character n-grams','Ridge_topics':'Latent topics','Stack':'Stacked model','Average':'Mean ensemble','Ridge_rolling':'Rolling history'}
    for period,title in tabs.items():
        for metric in ('roc_auc','log_loss'):
            data=[row(paired,period=period,model=k,metric=metric,reference='Ridge_clean') for k in labels]
            limit=max(.035, np.ceil(max(max(abs(z.low),abs(z.high)) for z in data)*100)/100)
            scale=lambda x:410+180*x/limit
            charts[period+metric]=f'<svg viewBox="0 0 865 306" role="img" aria-label="Paired {metric} differences"><path d="M410 25V270" stroke="#67798c" stroke-dasharray="4 3"/><g font-size="14" fill="#465567"><text x="218" y="18">−{limit:.3f}</text><text x="406" y="18">0</text><text x="560" y="18">+{limit:.3f}</text><text x="615" y="18">Change [95% interval]</text></g>'
            for j,(name,z) in enumerate(zip(labels.values(),data)):
                y=49+40*j
                charts[period+metric]+=f'<g font-size="16" fill="#15354c"><text x="0" y="{y+5}">{name}</text><path d="M215 {y}H600" stroke="#91a2ac" opacity=".2"/><path d="M{scale(z.low)} {y}H{scale(z.high)}" stroke="#03766f" stroke-width="3"/><circle cx="{scale(z.estimate)}" cy="{y}" r="6" fill="#004b51"/><text x="615" y="{y+5}" font-size="14">{point(z)}</text></g>'
            charts[period+metric]+=f'<text x="215" y="293" font-size="14" fill="#52606b">{"Higher AUC favors the alternative →" if metric=="roc_auc" else "← Lower loss favors the alternative"}</text></svg>'
    def cells(items):
        return ''.join(f'<div><b>{n}</b><span>{txt}</span></div>' for n,txt in items)
    def cards():
        return cells([(f"{s['supplied']:,}",'Source notices'),(f"{s['sec_candidates']:,}",'SEC candidates'),(f"{s['review_pairs']} / 50",'Pilot pairs aligned'),(s['verified_originals'],'Reviewed originals'),(s['strict_prediction'],'Strict forecast cases'),(s['validated_scores'],'Validated scores')])
    links=''.join(f'<a href="../../docs/{k}.md">{html.escape(v)} ↗</a>' for k,v in out.items())
    parts={}
    for period,title in tabs.items():
        part=metrics[metrics.period==period][['model','n','roc_auc','average_precision','log_loss','brier','balanced_accuracy']].copy()
        part['n']=part.n.astype(int)
        part.columns=['Model','n','AUC','Avg precision','Log loss','Brier','Balanced accuracy']
        parts[period]=part.to_html(index=False,float_format=lambda v:f'{v:.4f}',border=0)
    options=''.join(f'<option value="{k}">{v}</option>' for k,v in tabs.items())
    body="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NT 10-K | Evidence and prediction</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f4f4;color:#19354a;font:16px/1.55 Segoe UI,Arial,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1090px;margin:auto;padding:38px 26px 80px}header{background:#10334a;color:white;padding:36px 42px;border-top:6px solid #0f9d8d}
h1,h2{font-family:Georgia,serif;font-weight:normal;line-height:1.14;margin:.42em 0}h1{font-size:clamp(32px,4vw,49px);max-width:820px}h2{font-size:29px}
header p{color:#d2e2e7;max-width:780px;margin-bottom:2px}small{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:1.8px;color:#52c8bc}
#cards{display:grid;grid-template-columns:repeat(6,1fr);background:white;border-bottom:1px solid #d1dbe0}
#cards div{padding:20px 14px 24px;border-right:1px solid #dce3e6}#cards b{font-size:27px;display:block;color:#00635e}span{font-size:13px;color:#456}
section{margin-top:22px;background:white;padding:22px 36px;border:1px solid #dce3e6}select{font:inherit;background:#f5faf9;color:#16495a;padding:6px;border:1px solid #9ab9be;margin:4px 12px 4px 0}
svg{max-width:100%;width:100%;margin-top:16px;min-width:620px}#chart,#results{overflow:auto}p{max-width:870px}a{color:#00645f;text-underline-offset:3px;display:block;padding:6px 0}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:right;padding:7px;white-space:nowrap}th{background:#e6f2f1}td:first-child,th:first-child{text-align:left}td{border-bottom:1px solid #e0e6e8}
#links{columns:2}.note{padding:12px 16px;background:#fff6e5;border-left:3px solid #c48a22;font-size:15px}
footer{font-size:13px;color:#58717e;padding-top:20px}@media(max-width:800px){#cards{grid-template-columns:repeat(3,1fr)}main{padding:10px}header,section{padding:18px}#links{columns:1}}@media print{body{background:white}section{break-inside:avoid}header,header p,small{background:white;color:#19354a}}
</style><main>"""
    body+=f"""<header><small>Annual reporting &nbsp; / &nbsp; Exploratory research</small><h1>When firms fail to file on time</h1>
<p>Does the wording of a late notice improve a forecast after the issuer’s filing history, stated reasons and expectations are known?</p></header>
<div id="cards">{cards()}</div>
<section><h2>Does the primary score add information?</h2>
<p><b>4,851 candidate scores</b> have all three inputs. The equal-weight M1 combines credibility, timeliness and integrity. On {s['primary']['eligible']} matched historical notices, adding M1 after timeliness moved ridge AUC from {s['primary']['baseline_auc']} to {s['primary']['augmented_auc']}. The paired log-loss change was {s['primary']['delta_log_loss']} with a 95% interval. The direction remains uncertain.</p>
<p>The pooled association reversed within firms. The current outcome can influence a later timeliness value. Independent validation is still required.</p>
<a href="exhibits/index.html">Explore 22 tables and four figure panels</a>
<a href="../../docs/TRUST_COMPONENT_ABLATION_REPORT.md">Read the twelve component comparisons</a></section>
<section><h2>Earlier text tests on the broader sample</h2>
<p>On {s['extension_n']} matched notices, the character model ranked highest by AUC ({s['highest_auc']:.4f}). Its estimated change against the cue model was {s['character_delta_auc'][0]:+.4f}. The paired interval includes zero. The lowest log loss came from {s['best_by_loss']}. These results use the supplied delay proxy.</p>
<label>Evaluation <select id="period">{options}</select></label>
<label>Metric <select id="metric"><option value="roc_auc">AUC</option><option value="log_loss">Log loss</option></select></label>
<div id="chart">{charts['mainroc_auc']}</div>
<span>Alternative minus Ridge_clean on identical cases. Pointwise 95% issuer-bootstrap intervals with 1,000 draws, conditional on fitted models. Each panel has its own scale.</span>
<div class="note">Outcomes depend on supplied dates and eventual filing. No validated Trust score or confirmatory test has been released.</div>
<details><summary>All 14 models on the selected cohort</summary><div id="results">{parts['main']}</div></details></section>
<section><h2>What the evidence supports</h2>
<p><b>Filing evidence.</b> {s['metadata_pairs']:,} candidate pairs met the metadata screen. Of 50 pairs sampled from likely matches, {s['review_pairs']} also passed the document and timing checks. Independent identity and deadline review remains open.</p>
<p><b>Measurement.</b> The pilot is ready for two independent readers. The observed history of earlier promises remains unvalidated. The proposed measures separate verifiable detail, commitment quality and filing reliability.</p>
<p><b>Association.</b> Among {s['regression_n']:,} cases, an expectation cue corresponds to {100*s['regression'][0]:+.2f} percentage points in the probability of exceeding the proxy threshold. The cluster interval spans {100*s['regression'][1]:+.2f} to {100*s['regression'][2]:+.2f} points.</p>
<p><b>Replication.</b> {s['tests']['passed']} synthetic tests passed. Earlier AUC {s['historical_auc']:.4f} reproduced on {s['historical_n']} notices. Removing boundary cases changes the denominator, so the two AUC levels are not a paired improvement.</p></section>
<section><h2>Research record</h2><div id="links">{links}</div></section>
<footer>NT 10-K only · {s['run']} · Local aggregate report · No external requests</footer></main>"""
    body+="""<script>const charts="""+json.dumps(charts)+',tables='+json.dumps(parts)+""";const p=document.querySelector('#period'),m=document.querySelector('#metric');
function update(){document.querySelector('#chart').innerHTML=charts[p.value+m.value];document.querySelector('#results').innerHTML=tables[p.value]}p.onchange=m.onchange=update;update()</script></html>"""
    write(FINAL/'dashboard.html',body)

def package(m,out,extras):
    body=dict(members(ROOT))
    attachments=[
        'run_evaluation.ps1','audit_tools/release.py','audit_tools/verify_release.py','audit_tools/register_pilot.py',
        'audit_tools/storage_plan.py','audit_tools/review_packet.py','output/final/storage_plan.json',
        'docs/baseline_inventory.json','docs/VALIDATION_REPORT.md','docs/RESEARCH_AUDIT_TRACKER.csv',
        'docs/PROJECT_STATUS.md','docs/SAMPLE_CONSTRUCTION.md','docs/MISSING_DATA_REPORT.md',
        'docs/DATA_DICTIONARY.csv','docs/FINANCIAL_INVENTORY.csv',
        'output/final/dashboard.json','output/final/dashboard.html']
    attachments.extend('docs/'+name+'.md' for name in out)
    attachments.extend(['audit_tools/primary_release.py','audit_tools/folio.py','audit_tools/expand.py',
        'src/features/primary.py','src/econometrics/primary.py','src/ml/primary.py','scripts/20_primary.py',
        'tests/test_primary.py','tests/test_primary_econ.py','docs/ORIGINAL_PIPELINE_AUDIT.md','docs/literature_comparison.csv',
        'output/tables/05_financial.csv'])
    attachments.extend('output/final/exhibits/'+p for p in extras)
    attachments.extend('output/audit/primary/'+p for p in (
        'econ_checks.csv econ_controls.csv econ_diagnostics.csv econ_estimates.csv econ_feedback.csv econ_joint.csv '
        'econ_nested.csv econ_sensitivity.csv ml_calibration.csv ml_curves.csv ml_gates.csv ml_groups.csv '
        'ml_importance.csv ml_intervals.csv ml_metrics.csv ml_paired.csv ml_summary.json ml_validation.csv '
        'score_archive.csv score_construct.csv score_corr.csv score_cues.csv score_describe.csv score_ff12.csv '
        'score_notice_year.csv score_windows.csv summary.json').split())
    def include(folder,names):
        attachments.extend('output/'+folder+'/'+name for name in names.split())
    include('audit/verification','attrition.csv coverage.csv selection.csv annual.csv finance_coverage.csv flag_counts.csv')
    include('audit/document_pilot','yearly.csv summary.json')
    include('audit/measurement','summary.json strata.csv coverage.csv sensitivity.csv design.csv precision.csv power.csv')
    include('audit/extension','metrics.csv intervals.csv paired.csv tests.csv calendar.csv utility.csv calibration.csv calibration.png calibration.pdf stability.csv prospective.csv validation.csv')
    include('tables','12_estimates.csv 03_public_population.csv 11_annual.csv 10_attrition.csv 11_delay.csv 11_reasons.csv')
    include('tables/benchmarks','metrics.csv calibration.csv paired.csv intervals.csv utility.csv yearly.csv validation.csv')
    include('tables/ml','metrics.csv paired.csv intervals.csv forest_importance.csv xgb_shap_summary_log_odds.csv')
    include('tables/independent','coefficients.csv sensitivity.csv design_diagnostics.csv prediction_checks.csv omit_year.csv selection.csv misclassification.csv')
    include('tables/market_review','means.csv selection.csv annual.csv')
    include('figures/benchmarks','exploratory.pdf exploratory.png')
    include('figures/independent','sensitivity.pdf sensitivity.png')
    for k in sorted(set(attachments)):
        p=ROOT/k
        require(p.resolve()==p and p.is_file(),'Missing or redirected package member '+k)
        if k.startswith('output/') and not k.startswith('output/final/'):
            require(k in m['outputs'] and sha(k)==m['outputs'][k],'Missing current-run result '+k)
        data=p.read_bytes()
        if k.endswith('.csv'):
            header=data.splitlines()[0].decode('utf-8-sig').lower().split(',')
            require(not set(header)&{'source_record_id','event_id','gvkey','cik','permno','accession','narrative_text','blind_id','narrative_clean','cusip'},'Private table '+k)
        body[k]=data
    public={k:m[k] for k in ('run_id','state','phases','tests','python','packages','seeds','inputs','code','code_sha256','skipped')}
    public['outputs']={k:v for k,v in m['outputs'].items() if k in body}
    public['source_manifest_sha256']=sha('output/manifest.json')
    public['supporting_inventory_sha256']=hashlib.sha256(encode(m['supporting_inputs']).encode()).hexdigest()
    public['all_outputs_inventory_sha256']=hashlib.sha256(encode(m['outputs']).encode()).hexdigest()
    public['steps']=[dict(name=x['name'],status=x['status'],files=len(x['files'])) for x in m['steps']]
    public['scope']='Aggregate verification only. Private evidence and row identifiers are excluded. Code lists include checksums of historical utilities excluded from this archive.'
    write(FINAL/'manifest_public.json',encode(public))
    body['output/final/manifest_public.json']=(FINAL/'manifest_public.json').read_bytes()
    body['START_HERE.md']=("""# NT 10-K evaluation pack

Open [the primary table and figure collection](output/final/exhibits/index.html), [the local dashboard](output/final/dashboard.html) and [audit](docs/FINAL_RESEARCH_AUDIT.md). The aggregate archive supports offline review of the comparisons, methods, code, test evidence and unresolved restrictions. No validated disclosure score or confirmatory model is released.

To check this archive without access to the source data, run audit_tools/verify_release.py with Python 3.12 and supply the ZIP path. It checks the member inventory, SHA-256 checksums, classification denominators and audit ledger. See [reproduction](docs/REPRODUCIBILITY_REPORT.md) for the distinction between a package audit and a full local rerun. Links to private source files, local logs, individual predictions, assignment forms and older archival artifacts intentionally remain available only in the private workspace.
""").encode()
    for name,data in body.items():
        require(not PRIVATE.search(data) and not re.search(rb'(?i)[a-z]:[\\/]users[\\/]|@(?:gmail|outlook|hotmail|yahoo)\.',data),'Sensitive content '+name)
        if name in public['code']:require(public['code'][name]==hashlib.sha256(data).hexdigest(),'Source drift')
    hashes={name:hashlib.sha256(data).hexdigest() for name,data in body.items()}
    body['PACKAGE_SHA256.json']=encode(hashes).encode()
    EXPORT.parent.mkdir(exist_ok=True)
    tmp=EXPORT.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w') as archive:
        for name,data in sorted(body.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    verify_file(tmp)
    tmp.replace(EXPORT)
    for name,h in hashes.items():
        if name!='START_HERE.md':require(sha(name)==h,'Source changed during packaging '+name)
    result=dict(run=m['run_id'],archive=EXPORT.relative_to(ROOT).as_posix(),bytes=EXPORT.stat().st_size,
                sha256=sha(EXPORT),members=len(body),package_files=hashes,master_manifest=sha('output/manifest.json'),
                private_review_manifest=sha('output/restricted_review/manifest.json'))
    write(FINAL/'release_manifest.json',encode(result))
    print('Archive verified',result['sha256'],result['bytes'])

def main():
    m=inputs()
    FINAL.mkdir(exist_ok=True,parents=True)
    from audit_tools.review_packet import render
    from audit_tools.storage_plan import estimate
    pkt=render()
    require(pkt['review_rows']==audit('document_pilot/summary')['pairs'],'Packet count drift')
    storage=FINAL/'storage_plan.json'
    queue=audit('sec/summary')
    if not storage.is_file() or read(storage)['sha256']!=queue['requests']['document']['sha256'] or read(storage)['bulk_sha256']!=queue['bulk']['source']:
        write(storage,encode(estimate()))
    else:
        expected=estimate()
        require(expected==read(storage),'Inconsistent retrieval size estimate')
    out,s,paired,metrics=reports(m)
    from audit_tools.primary_release import render as primary_release
    extras=primary_release(m,out)
    s['primary']=read('output/final/exhibits/primary.json')
    write(FINAL/'dashboard.json',encode(s))
    dashboard(out,s,paired,metrics)
    package(m,out,extras)

if __name__=='__main__':main()
