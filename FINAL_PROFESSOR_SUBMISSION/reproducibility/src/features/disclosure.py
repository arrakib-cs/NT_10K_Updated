"""Retrospective NT disclosure diagnostics. No changes to prediction or coding assignments."""
import json
import re
from collections import Counter
from datetime import date
from itertools import groupby
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss

from src.data.validated import VERIFIED
from src.features.annotations import LABELS, group_ids
from src.features.narrative import SHARES, REASONS, sentences
from src.utils.core import AUDIT, TABLES, EVENTS, CONFIG, KEY, ROOT, checked_join, digest, require, save, strings

OUT = AUDIT / 'disclosure'
TAB = TABLES / 'disclosure'
LM = ROOT / 'data/dictionaries/LM_MasterDictionary.csv'
MONTH = r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?'
PART = rf'(?:{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?|\d{{1,4}}[-/]\d{{1,2}}[-/]\d{{2,4}})'
SPAN = re.compile(rf'\b({PART})\s*(?:to|through|until|and|[-–—])\s*({PART}|\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?)\b', re.I)
LINK = re.compile(r'\b(?:fil(?:e|ing|ed)|submit|submission|10[- ]?K|annual report)\b', re.I)
RULES = {
    'undertaking': r'undertakes?|commits?|pledges?|promises?|shall file|will file',
    'extension': r'12b-?25|(?:15|fifteen)[ -](?:calendar[ -])?days?|(?:extension|grace) period|extended deadline',
    'qualification': r'if|unless|provided that|subject to|pending|assuming|contingent|dependent on|upon completion|no assurance',
    'revision': r'previously (?:expected|anticipated|announced|indicated)|instead of|revis(?:es?|ed|ing) (?:its |our |the )?(?:expectation|target|filing|anticipated)|now (?:expects?|anticipates?|intends?)',
    'withdrawal': r'no longer (?:expects?|anticipates?|plans?|intends?)|withdraw(?:s|n|ing)?|withdrew|rescinds?',
    'unable_to_forecast': r'cannot (?:currently )?(?:estimate|predict)|unable to (?:estimate|predict)',
    'approximate': r'around|approximately|about|early|late|mid|before(?!\s+or)',
    'competing_scope': r'10[- ]?Q|8[- ]?K|proxy statement|quarterly report|NT 10-K',
}
DETAILS = {
    'severe_issue': r'material weakness(?:es)?|going concern|material misstatement|restatement|bankruptcy|non-reliance',
    'progress_action': r'(?:has|have|had) (?:substantially )?(?:completed|implemented|remediated|resolved|engaged)|(?:remediation|review|audit) (?:is|was) (?:underway|in progress|complete)',
    'record_reference': r'(?:Exhibit|Note|Item)\s+\d+(?:\.\d+)?|Form 8-K|(?:press release|letter|agreement) dated',
    'causal_connector': r'because|due to|as a result of|arising from|caused by|attributable to|owing to',
}
RULES, DETAILS = [{k: re.compile(r'\b(?:'+v+r')\b', re.I) for k, v in x.items()} for x in (RULES, DETAILS)]
# Independent lexical comparator. No vendor labels or outcomes.
LEX = dict(accounting='restatement impairment misstatement valuation reconciliation',
           audit='audit audits auditor auditors auditing', control='weakness weaknesses icfr controls',
           operational='personnel turnover staffing ERP relocation', external='hurricane pandemic coronavirus flood earthquake',
           legal='investigation litigation bankruptcy subpoena lawsuit', transaction='merger acquisition divestiture restructuring')
LEX = {'reason_'+k: re.compile(r'\b(?:'+'|'.join(v.split())+r')\b', re.I) for k, v in LEX.items()}
DAYS = re.compile(r'\b(?:from |between )?(\d{1,3})\s*(?:and|to|through|[-–—])\s*(\d{1,3})[ -](?:calendar |business )?days?\b', re.I)
FULL = re.compile(rf'\b(?:on or before|no later than|by|on)\s+({PART})\b', re.I)
FIELDS = [*RULES, *DETAILS, 'date_pair', 'date_range', 'duration_range', 'scope_uncertain', 'causal_topic',
          'direct_date', *['lex_'+k for k in LEX]]


def literal(s):
    """Independent strict parse for explicitly dated literals only."""
    import calendar
    match = re.fullmatch(r'([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})', s.lower())
    try:
        if match:
            months = {m.lower(): i for names in (calendar.month_name, calendar.month_abbr)
                      for i, m in enumerate(names) if m}
            return date(int(match[3]), months[match[1]], int(match[2])).isoformat()
        if re.fullmatch(r'\d{4}[-/]\d{1,2}[-/]\d{1,2}', s):
            return date(*map(int, re.split('[-/]', s))).isoformat()
        if re.fullmatch(r'\d{1,2}[-/]\d{1,2}[-/]\d{4}', s):
            m, d, y = map(int, re.split('[-/]', s))
            return date(y, m, d).isoformat() if m > 12 or d > 12 or m == d else ''
    except (KeyError, ValueError):
        pass
    return ''


def cues(text, notice, usable=True):
    if not usable:
        return dict.fromkeys([*FIELDS, 'direct_date_iso']), []
    hits, targets, evidence = set(), set(), []
    for offset, line in sentences(text):
        def add(label, match, start='', end=''):
            a, b = (offset, offset+len(line)) if match is None else (offset+match.start(), offset+match.end())
            hits.add(label)
            evidence.append((label, a, b, text[a:b], offset, offset+len(line), start, end))

        for label, pattern in [*DETAILS.items(), *(('lex_'+k, v) for k, v in LEX.items())]:
            for m in pattern.finditer(line):
                add(label, m)
        if DETAILS['causal_connector'].search(line) and any(p.search(line) for p in REASONS.values()):
            add('causal_topic', None)
        anchor = LINK.search(line)
        if not anchor:
            continue
        for label, pattern in RULES.items():
            for m in pattern.finditer(line):
                if label == 'approximate' and m.group().lower() == 'before' and line[:m.start()].lower().endswith('on or '):
                    continue
                add(label, m)
        for m in SPAN.finditer(line, anchor.end()):
            left, right = literal(m[1]), literal(m[2])
            add('date_pair', m, left, right)
            before = line[:m.start()].rstrip()
            if (left and right and notice <= left <= right and
                    (' and ' not in m.group().lower() or before.lower().endswith('between')) and
                    re.search(r'\b(?:file|submit|filing)\b[^;]{0,80}$', before, re.I) and
                    not re.search(r'\b(?:year|period|quarter)s? ended\b', before[-80:], re.I)):
                add('date_range', m, left, right)
            else:
                add('scope_uncertain', None)
        for m in DAYS.finditer(line, anchor.end()):
            add('duration_range', m)
        for m in FULL.finditer(line, anchor.end()):
            if len(line[anchor.end():m.start()]) > 100 or not re.search(
                    r'\b(?:will|shall|expects?|intends?|plans?|anticipates?|commits?|undertakes?)\b.{0,70}\b(?:file|submit|filing)\b',
                    line[:m.start()], re.I):
                continue
            target = literal(m[1])
            if not target or target < notice or re.search(r'\b(?:year ended|period ended|cannot|not|unlikely|unable)\b', line[:m.start()], re.I):
                add('scope_uncertain', None)
            else:
                add('direct_date', m, target)
                targets.add(target)
    withheld = hits & {'scope_uncertain','qualification','revision','withdrawal','extension','approximate',
                       'competing_scope','date_pair','duration_range','unable_to_forecast'}
    return dict(**{k: int(k in hits) for k in FIELDS},
                direct_date_iso=next(iter(targets)) if len(targets)==1 and not withheld else ''), evidence


def lexicon(data, path):
    """Recount via character runs and independent frequency maps. Category codes are only sensitivity markers."""
    lm = pd.read_csv(path, usecols=['Word', *SHARES.values()], keep_default_na=False)
    require(lm.Word.str.upper().is_unique, 'Ambiguous dictionary')
    lookup = {str(w).upper(): [(key, int(code)) for key, code in zip(SHARES, vals) if code]
              for w, *vals in lm[['Word', *SHARES.values()]].itertuples(index=False, name=None)}
    years = {}
    for r in data.itertuples():
        year = int(r.notice_date[:4])
        # The source regex includes nondecimal numeric symbols (e.g. fractions).
        runs = groupby(r.narrative_clean, lambda c: c.isalnum() and not c.isdecimal())
        freq = Counter(''.join(g).upper() for alphabet, g in runs if alphabet)
        alpha_n = sum(1 for alphabet, _ in groupby(r.narrative_clean, str.isalpha) if alphabet)
        n = sum(freq.values())
        require(n == int(r.word_count), 'Token count mismatch')
        counts = Counter()
        for token, count in freq.items():
            if token in lookup:
                counts['lexicon_coverage'] += count
            for k, tag in lookup.get(token, []):
                if tag < 0:
                    counts[k+'_excluded'] += count
                else:
                    counts[k] += count
                    if tag >= year:
                        counts[k+'_same_or_later'] += count
                    if tag > year:
                        counts[k+'_later'] += count
        for key in ['lexicon_coverage', *SHARES]:
            require(abs(counts[key]/n - float(getattr(r, key))) < 1e-12, 'Dictionary share mismatch')

        for k in SHARES:
            c = years.setdefault((year,k), Counter())
            c.update(documents=1, tokens=n, letters_only_difference=int(n != alpha_n),
                     hits=counts[k], negative_code_hits=counts[k+'_excluded'],
                     later_code_hits=counts[k+'_later'], same_or_later_code_hits=counts[k+'_same_or_later'],
                     documents_exposed=int(counts[k+'_later'] > 0))
    return pd.DataFrame([dict(year=y, measure=k, **v) for (y,k),v in sorted(years.items())])


def history(data):
    """Forecast errors mature on actual filing, sometimes much later than breach observability."""
    out = []
    ordered = data.sort_values(['gvkey','notice_date', KEY]).itertuples(index=False)
    for _, g in groupby(ordered, lambda r: r.gvkey):
        seen = []
        for r in g:
            earlier = [s for s in seen if r.gvkey and s.notice_date < r.notice_date and
                       s.report_period and r.report_period and s.report_period != r.report_period]
            observable = [s for s in earlier if r.verified_cik and r.verified_cik == s.verified_cik
                          and s.commitment_available_date and s.commitment_available_date < r.notice_date]
            forecast = [s for s in observable if s.actual_filing_date and s.outcome_available_date < r.notice_date]
            errors = [(date.fromisoformat(s.actual_filing_date)-date.fromisoformat(s.commitment_date)).days for s in forecast]
            n = len(observable)
            k = sum(s.commitment_breach == '0' for s in observable)
            row = {KEY: r.source_record_id, 'prior_date_screens': sum(bool(s.candidate_filing_date) for s in earlier),
                   'evaluable_past': n, 'fulfilled_past': k if n else None, 'reliability': k/n if n else None,
                   'forecast_n': len(errors), 'mean_signed_days': np.mean(errors) if errors else None,
                   'mean_absolute_days': np.mean(np.abs(errors)) if errors else None,
                   'current_fulfilled': None, 'current_error_days': None,
                   'smoothed': None, 'posterior_low': None, 'posterior_high': None}
            if n:
                a, b = k+.5, n-k+.5
                low, high = beta.ppf([.025,.975], a, b)
                row.update(smoothed=a/(a+b), posterior_low=low, posterior_high=high)
            if r.commitment_available_date or r.commitment_breach:
                require(r.verified_cik and r.notice_accession and r.blind_id and r.explicit_commitment == '1' and
                        r.unconditional_target == '1' and r.adjudicated_date == r.commitment_date >= r.notice_date
                        and r.commitment_breach in {'0','1'} and r.commitment_available_date >= r.notice_date,
                        'Unsupported commitment')
                if r.actual_filing_date:
                    require(r.annual_accession and r.outcome_available_date == r.actual_filing_date and
                            (r.actual_filing_date > r.commitment_date) == (r.commitment_breach == '1'),
                            'Inconsistent fulfillment')
                    row['current_error_days'] = (date.fromisoformat(r.actual_filing_date) -
                                                 date.fromisoformat(r.commitment_date)).days
                else:
                    require(r.right_censored == '1' and r.commitment_breach == '1' and
                            r.observation_end >= r.commitment_available_date, 'Unobserved commitment')
                require(r.commitment_available_date == (r.actual_filing_date if r.commitment_breach == '0' else
                        (date.fromisoformat(r.commitment_date)+pd.Timedelta(days=1)).isoformat()),
                        'Premature commitment status')
                row['current_fulfilled'] = int(r.commitment_breach == '0')
            out.append(row)
            seen.append(r)
    return pd.DataFrame(out)


def overlap(data, origin='2020-01-01'):
    """Overlap is a risk diagnostic. No fitted representation enters any prediction."""
    observed = data.narrative_status.eq('ok')
    past = data[observed & data.notice_date.lt(origin)]
    future = data[observed & data.notice_date.ge(origin)]
    normal = lambda s: s.str.lower().str.replace(r'\d+', '#', regex=True)
    tok = lambda s: re.findall('[a-z]+', s.lower())
    vocab = {t for s in past.narrative_clean for t in tok(s)}
    counts = Counter(t for s in future.narrative_clean for t in tok(s))
    exact = future.narrative_sha256.isin(past.narrative_sha256)
    return dict(origin=origin, earlier_usable=len(past), later_usable=len(future), repeated_exact=int(exact.sum()),
                repeated_exact_unseen_firm=int((exact & ~future.gvkey.isin(past.gvkey)).sum()),
                repeated_digits_masked=int(normal(future.narrative_clean).isin(normal(past.narrative_clean)).sum()),
                later_tokens=sum(counts.values()), tokens_unseen=sum(n for k,n in counts.items() if k not in vocab))


def benchmark(data):
    """Fixed classifier versus attested adjudication only. Keep all test components out of training."""
    out = []
    coded = data[data.blind_id.ne('') & data.narrative_status.eq('ok')]
    later = coded[coded.notice_date.ge('2020-01-01')]
    earlier = coded[coded.notice_date.lt('2020-01-01') & ~coded.component.isin(later.component)]
    for label in LABELS:
        field = label if label in {'explicit_commitment','unconditional_target'} else 'human_'+label
        train, test = (df[df[field].isin(['0','1'])] for df in (earlier, later))
        item = dict(label=label, train=len(train), test=len(test), train_positive=int(train[field].eq('1').sum()),
                    test_positive=int(test[field].eq('1').sum()), test_unknown=int(later[field].eq('U').sum()),
                    status='INSUFFICIENT_CLASSES' if len(coded) else 'BLOCKED_HUMAN_VALIDATION',
                    average_precision=None, brier=None)
        out.append(item)
        if train[field].nunique() < 2 or test[field].nunique() < 2:
            continue
        vec = TfidfVectorizer(ngram_range=(1,2), token_pattern=r'(?u)\b\w+\b')
        fit = LogisticRegression(max_iter=2000).fit(vec.fit_transform(train.narrative_clean), train[field].astype(int))
        require(fit.n_iter_.max() < 2000, 'Unconverged label benchmark')
        prob = fit.predict_proba(vec.transform(test.narrative_clean))[:,1]
        truth = test[field].astype(int)
        item.update(status='EXPLORATORY_ONLY', average_precision=average_precision_score(truth,prob),
                    brier=brier_score_loss(truth,prob))
    return pd.DataFrame(out)


def comparison(data):
    def pair(name, a, b):
        return dict(screen=name, denominator=len(a), both=int((a & b).sum()), first_only=int((a & ~b).sum()),
                    second_only=int((~a & b).sum()), neither=int((~a & ~b).sum()))
    result = [pair(k, data[k].eq('1'), data['lex_'+k].eq(1)) for k in LEX]
    a, b = data.candidate_filing_date.ne(''), data.direct_date_iso.ne('')
    result.append(dict(**pair('calendar_target', a, b),
                       same_date=int((a & b & data.candidate_filing_date.eq(data.direct_date_iso)).sum())))
    result.append(pair('part2b_vs_extension', data.PART2_B_CHECK.eq('1'), data.extension.eq(1)))
    return pd.DataFrame(result)


def frequencies(data):
    numeric = [*FIELDS, 'filing_expectation', 'filing_negation', 'filing_conditional', 'filing_relative',
               'detail_count', 'milestone_count', 'organization_count', 'boilerplate_count', *REASONS]
    flags = data[numeric].astype(float).gt(0)
    flags['candidate_date'] = data.candidate_filing_date.ne('')
    flags['screened_date'] = data.direct_date_iso.ne('')
    # Component-cluster sandwich for the rate intercept, descriptive only.
    cluster = flags.groupby(data.component).sum()
    size = data.groupby('component').size()
    m = len(cluster)
    share = flags.mean()
    residual = cluster - np.outer(size.to_numpy(), share.to_numpy())
    se = np.sqrt(m/(m-1)*(residual**2).sum())/len(flags) if m > 1 else np.nan
    result = pd.DataFrame(dict(usable=len(data), hits=flags.sum(), frequency=share, components=m,
                               positive_components=cluster.gt(0).sum(), component_se=se))
    result.loc[(result.positive_components < 2) | (result.hits == len(flags)), 'component_se'] = np.nan
    return result.rename_axis('measure').reset_index()


def run():
    save({'status':'INCOMPLETE'}, OUT/'summary.json')
    frozen = json.loads((AUDIT/'10_validated.json').read_text(encoding='utf-8-sig'))
    pilot = json.loads((AUDIT/'pilot/summary.json').read_text(encoding='utf-8-sig'))
    human_path = AUDIT/'pilot/human.csv'
    hashes = {p.relative_to(ROOT).as_posix(): digest(p) for p in [EVENTS,VERIFIED,LM,human_path,Path(__file__).resolve()]}
    require(digest(EVENTS)==frozen['source_sha256'] and digest(VERIFIED)==frozen['panel_sha256']
            and digest(LM)==CONFIG['inputs'][LM.relative_to(ROOT).as_posix()]
            and digest(human_path)==pilot['human_sha256'], 'Disclosure inputs changed')
    raw, verified = strings(EVENTS), strings(VERIFIED)
    require(len(raw)==len(verified)==frozen['rows'] and raw[KEY].is_unique and raw[KEY].ne('').all()
            and raw.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all()
            and raw[[KEY,'gvkey','notice_date','report_period','FORM_FKEY']].equals(
                verified[[KEY,'gvkey','notice_date','report_period','FORM_FKEY']]), 'Cohort disagreement')
    human = strings(human_path).rename(columns={'commitment_date':'adjudicated_date'})
    coded = verified.loc[verified.blind_id.ne(''), human.columns]
    require(len(human)==len(coded)==pilot['validated_n'] and
            (human.empty or (pilot['status']=='ATTESTED_LABELS_AVAILABLE' and
             human.set_index(KEY).sort_index().equals(coded.set_index(KEY).sort_index()))), 'Undocumented labels')
    features = [KEY,'narrative_status','narrative_clean','narrative_sha256','candidate_filing_date','word_count',
                *SHARES,'lexicon_coverage','filing_expectation','filing_negation','filing_conditional','filing_relative',
                'detail_count','milestone_count','organization_count','boilerplate_count',*REASONS,'PART2_B_CHECK']
    d = checked_join(verified,raw[features])
    d['component'] = group_ids(d)
    rows, spans = [], []
    for r in d.itertuples():
        row, hits = cues(r.narrative_clean, r.notice_date, r.narrative_status=='ok')
        rows.append({KEY:r.source_record_id, **row})
        spans.extend((r.source_record_id,*v) for v in hits)
    diag = pd.DataFrame(rows)
    hist = history(d)
    require(hist.set_index(KEY).evaluable_past.sort_index().equals(
        d.set_index(KEY).prior_verified_commitments.astype('int64').sort_index()), 'History count disagreement')
    # A separate literal letters-only sensitivity fixes fractions without silently refitting old models.
    diag['letters_only_words'] = [sum(int(a) for a, _ in groupby(t, str.isalpha)) if ok else None
                                  for t,ok in zip(d.narrative_clean, d.narrative_status.eq('ok'))]
    diag['token_count_delta'] = diag.letters_only_words - pd.to_numeric(d.word_count, errors='coerce')
    save(checked_join(diag,hist), OUT/'review.csv')
    save(pd.DataFrame(spans, columns=[KEY,'measure','start','end','quote','sentence_start','sentence_end',
                                     'first_literal_iso','last_literal_iso']), OUT/'evidence.csv')
    d = checked_join(d, diag)
    available = d[d.narrative_status.eq('ok')]
    lex = lexicon(available, LM)
    cuts = pd.DataFrame([overlap(d, f'{year}-01-01') for year in (2005,2010,2015,2020)])
    paired = comparison(available)
    counts = frequencies(available)
    performance = benchmark(d)
    history_table = pd.DataFrame([dict(metric=k,minimum=j,rows=int(hist[k].ge(j).sum()))
                                  for k in ['prior_date_screens','evaluable_past','forecast_n'] for j in (1,2,3,5)])
    outputs = dict(dictionary=lex,temporal_overlap=cuts,agreement_screens=paired,frequencies=counts,
                   label_benchmark=performance,history_support=history_table)
    for name, table in outputs.items():
        save(table,TAB/(name+'.csv'))
    summary = dict(status='RETROSPECTIVE_DIAGNOSTICS_ONLY', candidates=len(d), usable=len(available), spans=len(spans),
                   human_validated=len(human), human_status=pilot['status'], benchmark_fits=int(performance.status.eq('EXPLORATORY_ONLY').sum()),
                   date_screens=int(available.candidate_filing_date.ne('').sum()),
                   direct_dates=int(available.direct_date_iso.ne('').sum()),
                   date_pairs=int(available.date_pair.sum()), filing_ranges=int(available.date_range.sum()),
                   revision_cues=int(available.revision.sum()), withdrawal_cues=int(available.withdrawal.sum()),
                   verified_targets=int(d.commitment_date.ne('').sum()), observable_outcomes=int(hist.current_fulfilled.notna().sum()),
                   prior_evaluable=int(hist.evaluable_past.gt(0).sum()), prior_date_screens=int(hist.prior_date_screens.gt(0).sum()),
                   signed_errors=int(hist.current_error_days.notna().sum()), dictionary_mismatches=0,
                   dictionary_hits=int(lex.hits.sum()), later_code_hits=int(lex.later_code_hits.sum()),
                   letters_only_differences=int(lex.groupby('year').letters_only_difference.max().sum()),
                   model_vintage='No pretrained text representation used. Historical availability of lexicon not demonstrated.',
                   input_sha256=hashes, table_sha256={k:digest(TAB/(k+'.csv')) for k in outputs})
    save(summary, OUT/'summary.json')
    print(summary)
