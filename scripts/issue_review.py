"""Build the release ledger from a frozen run and a separate issue-level reassessment."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

FIXED = 'FIXED_AND_VERIFIED'
PART = 'PARTIALLY_RESOLVED'
DATA = 'BLOCKED_DATA_REQUIRED'
DECIDE = 'BLOCKED_RESEARCH_DECISION'
HUMAN = 'BLOCKED_HUMAN_VALIDATION'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def records(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:
        yield from csv.DictReader(stream)


def check(test, message):
    if not test:
        raise ValueError(message)


def fingerprint(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def recount(root, models, disclosure):
    """Separate streaming checks of the dictionary, boundary labels and exact repeats."""
    terms, tags = 0, Counter()
    lm = 'data/dictionaries/LM_MasterDictionary.csv'
    check(fingerprint(root/lm)==disclosure['input_sha256'][lm], 'Dictionary changed')
    for word in records(root/lm):
        terms += 1
        for key in ['Positive','Negative','Uncertainty']:
            tags[key] += int(word[key]) > 0
    roles = {r['source_record_id']:r['main'] for r in records(root/'output/tables/ml/membership.csv')}
    train, test, cut, evaluated, total = set(), [], 0, 0, 0
    for row in records(root/'data/processed/10_events.csv'):
        check(row['FORM_FKEY'].strip().upper()=='NT 10-K', 'Nonannual notice')
        total += 1
        role = roles.get(row['source_record_id'])
        if not role:
            continue
        if row['notice_date']==row['provisional_cutoff']:
            check(row['provisional_over_15']=='1','Unexpected boundary classification')
            cut += 1
            evaluated += role=='evaluate'
        text = row['narrative_clean'] if row['narrative_status']=='ok' else ''
        if role=='train' and text:
            train.add(text)
        elif role=='evaluate':
            test.append(text)
    duplicated = sum(bool(t) and t in train for t in test)
    novel = sum(bool(t) and t not in train for t in test)
    check((cut,evaluated,novel,len(test))==(models['cutoff_day'],models['test_cutoff_day'],
          models['evaluated']['novel_text']['rows'],models['evaluated']['main']['rows']), 'Cohort disagreement')
    return total,terms,tags,cut,evaluated,duplicated,novel


def build(root, dest):
    root, dest = Path(root), Path(dest)
    docs = root/'docs'
    audit = root/'output/audit'
    manifest = read(root/'output/manifest.json')
    panel = read(audit/'10_validated.json')
    universe = read(audit/'universe/summary.json')
    stats = read(audit/'independent/stats.json')
    ml = read(audit/'benchmarks/summary.json')
    text = read(audit/'disclosure/summary.json')
    market = read(audit/'market_review/summary.json')
    verified = read(audit/'market_verified/summary.json')
    financial = read(audit/'financial/summary.json')
    inventory = read(audit/'01_inventory_summary.json')
    pilot = read(audit/'pilot/summary.json')
    check(panel['source_sha256']==stats['dataset_sha256']==ml['dataset_sha256']==market['source_sha256']
          ==fingerprint(root/'data/processed/10_events.csv'), 'Mixed source snapshots')
    check(panel['panel_sha256']==fingerprint(root/'data/processed/10_validated.csv'), 'Panel changed')
    n,vocabulary,counts,cut,held,duplicates,novel = recount(root, ml, text)
    check(n==inventory['nt10k_rows']==panel['rows'], 'Candidate count mismatch')
    base = list(records(docs/'RESEARCH_AUDIT_TRACKER.csv'))
    updates = list(records(docs/'review56.csv'))
    index = {r['issue_id']:r for r in updates}
    expected = {f'{i:02d}' for i in range(1,57)}
    check(len(base)==len(updates)==56 and set(index)==expected=={r['issue_id'] for r in base},
          'Original issues must join one-to-one')
    scope = (f"Study archive coverage in the staged snapshot is {universe['study_quarters']}/100 quarters, "
             f"{universe['index_notices']:,} indexed NT notices and {universe['verified_links']:,} verified links.")
    fields = panel['fields']
    current = {
        '04':scope+' An index miss or failed retrieval cannot establish that no filing occurred.',
        '05':f"Reviewed notices {fields['notice_accession']:,}, reviewed annual matches {fields['annual_accession']:,}. "
             'Candidate names and accession leads still require dated continuity and original-document checks.',
        '27':'The competing-risk extension handles tied exits and right censoring. '
             f"Reviewed observation ends total {fields['observation_end']:,}. Follow-up remains indispensable.",
        '32':f"Independent market calculations total {verified['calculated']:,}. Archive-only inference cannot replace security and return validation.",
        '41':'The refreshed literature review documents overlaps. Priority and a distinct empirical contribution remain open.',
        '44':'The source register grades access separately. Some leads and cross-task performance claims remain unsupported.'}
    rows = []
    for old in base:
        k = old['issue_id']
        rev = index[k]
        row = {**old,**rev,'origin':'Original review','prior_status':old['status'],
               'prior_validation_result':old['validation_result'],'prior_limitation':old['remaining_limitation'],
               'validation_result':rev['independent_check'],'remaining_limitation':rev['disposition_basis'],
               'run_id':manifest['run_id']}
        if k in current:
            row['remaining_limitation'] = row['disposition_basis'] = current[k]
        if k=='04':
            row['evidence_path']='output/audit/universe/summary.json'
        if k=='27':
            row['implementation_review']='Separate cumulative incidence and discrete-time forecasts retain competing exits.'
        if k=='41':
            row['additional_data_required']='A tested incremental contribution and an investigator-approved novelty claim'
        if k in ('41','44'):
            row['evidence_path']='docs/LITERATURE_AUDIT.md'
        rows.append(row)

    def add(k, area, issue, cause, action, result, path, status, limitation, needed, owner):
        check(k==len(rows)+1, 'New issue ID sequence')
        rows.append(dict(issue_id=str(k), category=area, original_problem=issue, original_evidence=result,
             affected_files=path, affected_variables=area, proposed_correction=action, implemented_correction=action,
             validation_method='Reconcile with the linked evidence and the scope restriction.',
             validation_result=result, status=status, remaining_limitation=limitation,
             additional_data_required=needed, responsible_party=owner,root_cause=cause,implementation_review=action,
             independent_check=result,evidence_path=path,disposition_basis=limitation,origin='Additional review',
             prior_status='',prior_validation_result='',prior_limitation='',run_id=manifest['run_id']))

    prediction = 'Prediction research lead'
    methods = 'Econometrics lead'
    nlp = 'Disclosure measurement lead'
    add(57,'Proxy timing','Mechanically positive cases at the cutoff',
        'Conditional on later resolution, a notice on the supplied cutoff must exceed that cutoff.',
        'Retain the historical comparison and separately refit without boundary cases.',
        f'{cut} eligible cases are on the cutoff, including {held} tests. Every such proxy label is positive.',
        'output/audit/benchmarks/summary.json',PART,'Later resolution still selects the sample.',
        'Unresolved notices and verified dates',prediction)
    add(58,'Text overlap','Template reuse across time',
        'Temporal separation can leave identical wording on both sides.',
        'Report an evaluation restricted to nonempty text unseen in mature training.',
        f'{duplicates} exact nonempty repeats, {novel} unseen texts and '
        f"{ml['evaluated']['main']['rows']-duplicates-novel} unavailable texts in the main test.",
        'output/tables/benchmarks/membership.csv',PART,'Near-duplicates and related firms can persist.',
        'Independent future corpus and template review',prediction)
    add(59,'Tokenization','Fractions counted as word tokens',
        'The frozen regular expression accepts some nondecimal numeric symbols.',
        'Preserve fitted inputs and recount alphabetic runs separately.',
        f"{text['letters_only_differences']} records differ under the letters-only count.",
        'output/tables/disclosure/dictionary.csv',PART,'Past fits retain the original token definition.',
        'Versioned refit before interpreting corrected word frequencies',nlp)
    add(60,'Lexicon coverage','Negative category size disagrees with manuscript',
        'The cited count lacks a reproducible dictionary vintage.',
        'Count strictly positive flags separately and exclude removal codes.',
        f"{vocabulary:,} entries yield {counts['Negative']:,} negative, {counts['Positive']} positive and "
        f"{counts['Uncertainty']} uncertainty entries. The manuscript reported 3,876 negative entries.",
        'docs/LITERATURE_AUDIT.md',PART,'The current count is reproducible. The historical snapshot remains unknown.',
        'Exact archived dictionary and release notes',nlp)
    add(61,'Lexicon timing','Later-dated category codes in early notices',
        'A single retrospective dictionary cannot demonstrate historical availability.',
        'Report by notice year and exclude current dictionary shares from forecasts.',
        f"{text['later_code_hits']:,} of {text['dictionary_hits']:,} category hits carry later codes.",
        'output/tables/disclosure/dictionary.csv',DATA,'A code year alone cannot date a lexicon release.',
        'Point-in-time dictionaries',nlp)
    register = list(records(docs/'literature.csv'))
    for k, attribution, error, expected_title, correction in [
        (62,'Bochkay, Hales & Chava (2020)','0.61–0.66 attributed to MD&A earnings classification',
         'earnings conference calls','The cited study examines extreme earnings-call language and market reaction.'),
        (63,'Cao, Jiang, Yang & Zhang (2023)','0.62–0.66 attributed to insider-trading prediction',
         'machine is listening','The cited study examines algorithmic readership and disclosure language.'),
        (64,'Bertomeu, Cheynel, Floyd & Pan (2021)','0.63–0.68 presented as an equivalent forest benchmark',
         'misstatements','The study concerns misstatement detection with a different target and information set.'),
        (65,'Huang, Zang & Zheng (2014)','Analyst-report study misdated as 2018 and applied to earnings announcements',
         'analyst reports','The Accounting Review 89, pages 2151–2180, covers analyst reports in 2014.')]:
        reference = [r for r in register if r['author_year']==attribution]
        check(len(reference)==1 and expected_title in reference[0]['title'].lower(),'Citation evidence changed')
        add(k,'Literature',error,'The manuscript attribution conflicts with the documented article scope.',
            'Remove the unsupported comparator and retain the corrected bibliographic record.',
            f"{attribution}. {correction} {reference[0]['url']}",'docs/literature.csv',FIXED,
            'Resolution covers attribution only. No published performance was replicated.',
            'None for the citation correction','Literature review lead')
    protocol = read(root/'config/prospective.json')
    add(66,'Prospective evaluation','The retrospective holdout has already been examined',
        'Repeated exposure removes the basis for claiming an untouched test.',
        'Label all historical experiments exploratory. Record a proposed future accrual protocol.',
        f"{ml['confirmatory']} confirmatory rows. The proposed window runs from {protocol['open']} to {protocol['close']}.",
        'config/prospective.json',DECIDE,'A local plan cannot establish independent registration.',
        'Prospective approval, locked model and contemporaneously archived predictions',prediction)
    add(67,'Dependence','Nearby event dates can share return days',
        'Exact-date clustering leaves dependence across adjacent trading windows.',
        'Check two-way firm and notice-date covariance and separately inspect timing exclusions.',
        f"{market['inferred']} archive estimates across {market['common']} common matches for six windows.",
        'output/tables/market_review/means.csv',PART,'Exact-day clusters cannot absorb all overlapping news.',
        'Daily trading panels and calendar-block inference',methods)
    add(68,'History support','Sparse histories limit reputation projections',
        'Repeated firm observations rarely include repeated comparable targets.',
        'Separate potential history depth from mature verified opportunities.',
        f"{text['prior_date_screens']} notices have an earlier candidate date and {text['prior_evaluable']} have prior evaluable results.",
        'output/tables/disclosure/history_support.csv',DATA,'The candidate count cannot establish a reliable track record.',
        'Multiple verified prior promises per firm and assessed stability',nlp)
    fragility = next(r for r in records(root/'output/tables/independent/misclassification.csv')
                     if r['term']=='filing_expectation' and r['scenario']=='Supplied threshold')
    add(69,'Label sensitivity','Estimated direction is sensitive to targeted reclassification',
        'A small number of high-leverage labels can move the linear contrast.',
        'Bound changes holding the observed design fixed, without altering the research data.',
        f"The first possible zero crossing takes {fragility['first_zero_crossing']} adverse flips among {stats['n_complete']:,} complete cases.",
        'output/tables/independent/misclassification.csv',PART,'This is a stress test. It does not estimate the error rate.',
        'Adjudicated labels and empirical errors',methods)
    thresholds = sorted({float(r['threshold']) for r in records(root/'output/tables/benchmarks/utility.csv')})
    add(70,'Decision utility','Hypothetical review gains cannot be projected as realized value',
        'Relative costs and intervention effects have no independent economic calibration.',
        'Keep review-all and review-none comparisons as scenarios.',
        f"{len(thresholds)} thresholds span {min(thresholds):g} to {max(thresholds):g}.",
        'output/tables/benchmarks/utility.csv',DECIDE,'These scenarios establish no dollar payoff or optimal action.',
        'Approved loss function and independent decision validation',prediction)

    for row in rows:
        check((root/row['evidence_path']).is_file(), 'Missing evidence for '+row['issue_id'])
    counts = Counter(r['status'] for r in rows)
    check(set(counts)<={PART,DATA,DECIDE,HUMAN,FIXED},'Review status vocabulary changed')
    dest.mkdir(parents=True,exist_ok=True)
    with (dest/'FINAL_AUDIT_TRACKER.csv').open('w',newline='',encoding='utf-8') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tests = manifest['tests']
    blocked = counts[HUMAN]+counts[DATA]+counts[DECIDE]
    status_lines = '\n'.join(f"| {label} | {sum(r['status']==label for r in base)} | "
                             f"{sum(r['status']==label for r in rows[56:])} | {counts[label]} |"
                             for label in [FIXED,PART,DATA,HUMAN,DECIDE])
    lo, hi = stats['unadjusted_selection_gap_bounds']
    report = f"""# Final research audit

**{len(rows)} findings reviewed.** {counts[FIXED]} verified corrections, {counts[PART]} partial resolutions and {blocked} open blockers. The four new verified corrections address specific literature attributions. They establish no new economic result. The evidence supports a retrospective methods study. Confirmatory submission remains premature.

| Disposition | Original | Added | Total |
|---|---:|---:|---:|
{status_lines}
| Total | 56 | {len(rows)-56} | {len(rows)} |

[Issue-level evidence](FINAL_AUDIT_TRACKER.csv) records the original review in prior fields and separates refreshed checks from unresolved limitations. Source dates remain provisional unless independently reviewed.

## Seven audit passes

| Pass | Evidence and decision |
|---|---|
| A · Data integrity | {n:,} annual candidates retained with {inventory['raw_columns']} original fields. The analytical freeze excludes quarterly notices. {scope} |
| B · Measurement | {text['usable']:,} usable narratives, {pilot['validated_n']:,} independently released labels, {fields['commitment_date']:,} verified targets and {fields['regulatory_breach']:,} classified regulatory outcomes. Language alone cannot establish reliability. |
| C · Statistics | {stats['terms']} terms across {stats['models']} specifications. The unadjusted selection sensitivity range is [{lo:.4f}, {hi:.4f}]. It is a worst-case bound rather than a confidence interval. |
| D · Prediction | {ml['eligible']:,} eligible proxy records, {cut} mechanically positive boundary cases and {held} such tests. Among {ml['evaluated']['main']['rows']} main tests, {duplicates} exact texts repeat training material. Historical evaluation is exploratory. |
| E · Engineering | Manifest run {manifest['run_id']} recorded {manifest['state']}. Of {tests['tests']} software tests, {tests['passed']} passed, {tests['failures']} failed, {tests['errors']} errored and {tests['skipped']} were skipped. {manifest['pip_check']} |
| F · Literature | {len(register)} scoped records. Issues 62–65 remove three inappropriate AUC comparisons and correct the year and setting of the Huang study. Broader citation coverage and novelty remain open. |
| G · Reproduction | {stats['status']}. Maximum coefficient difference {stats['max_errors']['estimate_error']:.3g} and maximum metric difference {stats['max_metric_error']:.3g} across {stats['forecast_checks']} metric checks. Numerical agreement concerns the same underlying extract. |

## Publication gates

The staged SEC snapshot reports {universe['status']} with {universe['supporting_quarters']} supporting quarters. Coverage verification is {str(universe['coverage_verified']).lower()}. A request or partial current-year archive does not establish complete observation or a nonfiling. This report uses the staged snapshot only. It does not count subsequent downloads.

The panel has {fields['annual_accession']:,} reviewed annual filings and {fields['observation_end']:,} documented observation ends. Financial vintages match {financial['matched_events']:,} events. Independent market calculations cover {verified['calculated']:,} events. Archive sensitivities, machine screens and hypothetical utility cannot replace continuous follow-up, time-stamped financial inputs, independently coded promises, verified trading data and prospectively recorded forecasts.

Source freeze SHA-256 \u0060{panel['source_sha256']}\u0060. Reviewed panel SHA-256 \u0060{panel['panel_sha256']}\u0060.
"""
    (dest/'FINAL_AUDIT_REPORT.md').write_text(report,encoding='utf-8')
    return dict(original=len(base),new=len(rows)-len(base),total=len(rows),fixed=counts[FIXED],
                partial=counts[PART],blocked=blocked,counts=dict(counts))
