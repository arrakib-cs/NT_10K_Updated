"""Synthetic regressions for conflicts that previously promoted reviewed records."""
import hashlib
import json

import pandas as pd
import pytest

from src.data.evidence import SCHEMAS, bundle, instant
from src.data.linkage import reconcile
from src.data.validated import overlay
from test_evidence import K, contract, records


def open_review(x):
    x[5] = x[5].assign(decision='open', annual_accession='', annual_sha256='')


def overlapping_mapping(x, direction):
    # A short overlap ends before the original filing. Checking only endpoints misses it.
    if direction == 'other_gvkey':
        x[0] = pd.concat([x[0], x[0].assign(source_record_id='2', gvkey='888')], ignore_index=True)
        other = x[1].assign(gvkey='888')
    else:
        other = x[1].assign(cik='0000000124')
    x[1] = pd.concat([x[1], other.assign(valid_from='2019-04-05', valid_to='2019-04-07')],
                     ignore_index=True)


@pytest.mark.parametrize('problem,exception', [
    ('missing_period', 'relevant_period_missing'),
    ('orphan_amendment', 'orphan_annual_amendment'),
    ('other_gvkey', 'annual_order_identity_or_accession_conflict'),
    ('other_cik', 'annual_order_identity_or_accession_conflict'),
    ('dated_name_conflict', 'name_history_unconfirmed'),
    ('late_acceptance', 'annual_order_identity_or_accession_conflict'),
])
def test_conflicts_block_decision_and_queue_unreviewed_case(problem, exception):
    x = records()
    if problem in ('missing_period', 'orphan_amendment'):
        open_review(x)
        if problem == 'missing_period':
            assert x[2].loc[1, 'filed'] != x[0].loc[0, 'provided_actual_date']
            x[2].loc[1, 'period'] = ''
        else:
            x[2].loc[1, 'form'] = '10-K/A'
    elif problem in ('other_gvkey', 'other_cik'):
        overlapping_mapping(x, problem)
    elif problem == 'dated_name_conflict':
        x[3] = pd.concat([x[3].assign(name_type='current', from_date='', to_date=''),
                          x[3].assign(name_type='former', name='Different Issuer')], ignore_index=True)
    elif problem == 'late_acceptance':
        # Both clocks agree, but acceptance postdates the claimed filing day in New York.
        x[2].loc[1, 'accepted_raw'] = '2019-04-17T12:00:00Z'
        x[2].loc[1, 'document_accepted_raw'] = '20190417080000'

    with pytest.raises(ValueError, match='contradictory adjudication'):
        reconcile(*x)
    x[5] = x[5].iloc[:0]
    link = reconcile(*x).iloc[0]
    assert link.exception == exception
    assert not link.confidence.startswith('verified')
    assert link.verified_cik == link.notice_accession == link.annual_accession == link.actual_filing_date == ''


@pytest.mark.parametrize('reason,limit', [
    ('expiry', '2019-04-05'), ('other_gvkey', '2019-04-04'), ('other_cik', '2019-04-04')
])
def test_unresolved_followup_stops_at_identity_boundary(tmp_path, reason, limit):
    x = records()
    open_review(x)
    x[2] = x[2].iloc[:1]
    if reason == 'expiry':
        x[1]['valid_to'] = limit
    else:
        overlapping_mapping(x, reason)
    links = reconcile(*x)
    assert links.loc[0, 'identity_valid_to'] == limit
    tables = contract(tmp_path)
    args = [x[0], links, x[0][[K]], pd.DataFrame(columns=[K, 'commitment_date', 'blind_id']), tables]
    with pytest.raises(ValueError, match='follow-up'):
        overlay(*args)
    tables['observation']['observed_through'] = limit
    row = overlay(*args).iloc[0]
    assert row.right_censored == 1 and row.observation_end == limit
    assert row.regulatory_breach == '' and row.eligible_verified_outcome == 0


@pytest.mark.parametrize('bad_review', [
    '2099-12-31T12:00:00Z',  # Future timestamp
    '2019-05-10T12:00:00Z',  # Follow-up beyond review
    '2019-06-02T02:00:00Z',  # June 1 is still in progress in New York
])
def test_review_cannot_attest_future_followup(tmp_path, bad_review):
    proof = b'Synthetic observation proof'
    digest = hashlib.sha256(proof).hexdigest()
    folder = tmp_path / 'evidence'
    folder.mkdir()
    (folder / digest).write_bytes(proof)
    frame = contract(tmp_path)['observation'].assign(proof_sha256=digest, reviewer='R')
    table = tmp_path / 'observation.csv'
    frame[SCHEMAS['observation'].split()].to_csv(table, index=False)
    meta = dict(version=1, reviewed=True, reviewed_at='2019-06-03T12:00:00Z', reviewer='R',
                files={table.name: dict(source='synthetic', sha256=hashlib.sha256(table.read_bytes()).hexdigest())})
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps(meta), encoding='utf-8')
    assert bundle(tmp_path)['observation'].loc[0, 'observed_through'] == '2019-06-01'
    manifest.write_text(json.dumps(dict(meta, reviewed_at=bad_review)), encoding='utf-8')
    with pytest.raises(ValueError, match='Future review|Follow-up exceeds'):
        bundle(tmp_path)


def test_decision_cannot_predate_acceptance():
    x = records()
    x[5].attrs['reviewed_at'] = instant('2019-04-16T16:59:59Z')
    with pytest.raises(ValueError, match='predates filing evidence'):
        reconcile(*x)
    x[5].attrs['reviewed_at'] = instant('2019-04-16T17:00:01Z')
    assert reconcile(*x).loc[0, 'confidence'] == 'verified_original'
