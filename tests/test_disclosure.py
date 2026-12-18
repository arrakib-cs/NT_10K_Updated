"""Synthetic software tests. No annotations are supplied to the research sample."""
import pandas as pd
import pytest

from src.features.disclosure import cues, literal, history, benchmark, lexicon, overlap
from src.features.annotations import LABELS


def test_offsets_and_range():
    text = 'A. We expect to file between March 2, 2020 and March 5, 2020 if approved.'
    row, evidence = cues(text, '2020-03-01')
    assert row['date_range'] == row['qualification'] == 1
    assert not row['direct_date_iso']
    assert all(text[x[1]:x[2]] == x[3] for x in evidence)
    assert next(x[-2:] for x in evidence if x[0]=='date_range') == ('2020-03-02','2020-03-05')
    row, _ = cues('We expect to file March 2–5, 2020.', '2020-03-01')
    assert row['scope_uncertain'] and row['date_pair'] and not row['date_range']
    assert cues('', '', False)[0]['date_range'] is None
    assert literal('Feb. 29, 2019') == literal('03/04/2020') == ''
    assert literal('Feb. 29, 2020') == '2020-02-29'


@pytest.mark.parametrize('prefix,label', [
    ('We no longer expect to file. ', 'withdrawal'),
    ('We previously expected to file. ', 'revision'),
    ('Filing is subject to approval. ', 'qualification'),
    ('We expect to file within 10 to 15 days. ', 'duration_range'),
    ('Our annual report is subject to Rule 12b-25. ', 'extension'),
    ('We will file Form 10-Q. ', 'competing_scope'),
])
def test_cross_sentence_conflict(prefix,label):
    statement = 'We will file on or before March 15, 2020.'
    assert cues(statement,'2020-03-01')[0]['direct_date_iso'] == '2020-03-15'
    row, _ = cues(prefix+statement,'2020-03-01')
    assert row[label] and not row['direct_date_iso']


def test_causal_scope():
    row, _ = cues('A material weakness delayed filing due to an audit review. See Exhibit 2.', '2020-01-01')
    assert all(row[k] for k in ['severe_issue','lex_reason_audit','causal_topic','record_reference'])
    assert not cues('An audit took place. The delay is due to weather.', '')[0]['causal_topic']


def test_history_maturity_and_calendar_error():
    prior = dict(source_record_id='1', notice_date='2018-01-01', report_period='2017-12-31',
                 gvkey='G', verified_cik='C', notice_accession='N', blind_id='x', explicit_commitment='1',
                 unconditional_target='1', adjudicated_date='2018-01-08', commitment_date='2018-01-08',
                 candidate_filing_date='', annual_accession='A', actual_filing_date='2018-02-01',
                 outcome_available_date='2018-02-01', commitment_breach='1', commitment_available_date='2018-01-09')
    rows = [prior]
    for i, stamp in enumerate(['2018-01-09','2018-01-10','2018-02-01','2018-02-02','2018-02-03'], 2):
        rows.append(dict(prior, source_record_id=str(i), notice_date=stamp, report_period='2016-12-31',
                         commitment_breach='', commitment_available_date='', verified_cik='new' if i==6 else 'C'))
    h = history(pd.DataFrame(rows[::-1]))
    assert h.evaluable_past.tolist() == [0,0,1,1,1,0]
    assert h.forecast_n.tolist() == [0,0,0,0,1,0]
    assert h.loc[4,'mean_signed_days'] == 24 and h.loc[4,'smoothed'] == .25
    rows[0]['commitment_available_date'] = '2018-01-08'
    with pytest.raises(ValueError, match='Premature'):
        history(pd.DataFrame(rows))


def test_dictionary_recount_and_overlap(tmp_path):
    path = tmp_path/'terms.csv'
    path.write_text('Word,Positive,Negative,Uncertainty,Strong_Modal\nSAFE,2019,0,0,0\nLOSS,0,-2020,0,0\n')
    df = pd.DataFrame([dict(narrative_clean='Safe loss 5', notice_date='2018-01-01',
        narrative_sha256='same', gvkey='G', narrative_status='ok', word_count='2', lexicon_coverage='1',
        lm_positive_share='.5', lm_negative_share='0',lm_uncertainty_share='0',lm_strong_modal_share='0')])
    result = lexicon(df,path)
    assert result.later_code_hits.sum() == 1 and result.negative_code_hits.sum() == 1
    conflict = pd.concat([df,df.assign(notice_date='2020-01-01', gvkey='H')])
    assert overlap(conflict)['repeated_exact_unseen_firm'] == 1
    with pytest.raises(ValueError, match='Dictionary'):
        lexicon(df.assign(lm_positive_share='0'),path)


def test_label_benchmark_abstains_and_excludes_shared_components():
    rows = []
    for i in range(6):
        val = str(i%2)
        labels = {(k if k in ('explicit_commitment','unconditional_target') else 'human_'+k): val for k in LABELS}
        rows.append(dict(blind_id=str(i), component=str(i if i<5 else 0), narrative_status='ok',
                         notice_date='2018-01-01' if i<4 else '2020-01-01',
                         narrative_clean='audit' if val=='1' else 'other', **labels))
    d = pd.DataFrame(rows)
    assert benchmark(d.assign(blind_id='')).status.eq('BLOCKED_HUMAN_VALIDATION').all()
    result = benchmark(d)
    assert result.train.eq(3).all() and result.test.eq(2).all() and result.average_precision.eq(1).all()


def test_fiscal_dates_are_pairs_only_and_mixed_fractions_are_reported(tmp_path):
    row, _ = cues('Our annual report covers periods ended June 30, 2020 and September 30, 2020.', '2019-12-31')
    assert row['date_pair'] and not row['date_range']
    path = tmp_path/'terms.csv'
    path.write_text('Word,Positive,Negative,Uncertainty,Strong_Modal\nLOSS,0,2009,0,0\n')
    df = pd.DataFrame([dict(narrative_clean='LOSS ½', notice_date='2018-01-01',
        word_count='2', lexicon_coverage='.5', lm_positive_share='0', lm_negative_share='.5',
        lm_uncertainty_share='0',lm_strong_modal_share='0')])
    assert lexicon(df,path).letters_only_difference.eq(1).all()
