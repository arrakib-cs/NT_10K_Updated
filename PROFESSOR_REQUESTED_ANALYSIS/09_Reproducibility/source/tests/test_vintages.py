"""Synthetic vintage histories only."""
import json
import pandas as pd
import pytest
from src.data.vintages import (AMOUNTS, FIELDS, attach, load_panel, select_event,
                               utc, validate_panel)
from src.utils.core import digest

LIMIT = utc("2024-01-01T00:00:00Z")
ORIGIN = dict(gvkey="123", verified_cik="1", report_period="2021-12-31",
              notice_date="2022-03-01", notice_accession="0000000001-22-000001",
              notice_accepted_utc="2022-03-01T15:00:00Z")


def snapshot(**options):
    values = dict.fromkeys(AMOUNTS, "")
    values.update(vintage_id="first", gvkey="000123", cik="0000000001", period_type="FY",
        period_start="2020-01-01", period_end="2020-12-31", currency="USD", unit="ones",
        scope="consolidated", source="sec", source_id="0000000001-21-000001", release_type="original",
        supersedes="", public_utc="2021-03-01T15:00:00Z", vendor_utc="", evidence_file="a.txt",
        evidence_sha256="test", locator="p.1", assets="100", net_income="-2", equity="-50",
        long_debt="35", current_liabilities="0", current_assets="20")
    return {**values, **options}


def choose(*records, **changes):
    return select_event({**ORIGIN, **changes}, validate_panel(pd.DataFrame(records), LIMIT), LIMIT)


def test_original_and_revision_strictly_before_cutoff():
    restate = snapshot(vintage_id="second", supersedes="first", release_type="restatement",
                       public_utc="2022-03-01T10:00:00-05:00", assets="200")
    first = choose(restate, snapshot())
    assert first["pit_vintage_id"] == "first" and first["pit_roa"] == -.02
    later = choose(restate, snapshot(), notice_accepted_utc="2022-03-01T15:00:01Z")
    assert later["pit_original_id"] == "first" and later["pit_roa"] == -.01
    pending = dict(restate, source="authorized_pit", vendor_utc="2022-03-02T10:00:00Z")
    assert choose(snapshot(), pending, notice_accepted_utc="2022-03-01T16:00:00Z")["pit_status"] == "vendor_pending"


def test_prior_period_and_identity():
    older = snapshot(period_start="2019-01-01", period_end="2019-12-31",
                     vintage_id="old", public_utc="2022-02-28T12:00:00Z")
    target = snapshot(period_start="2021-01-01", period_end="2021-12-31",
                      vintage_id="target", public_utc="2022-02-27T12:00:00Z")
    assert choose(snapshot(), target, older)["pit_vintage_id"] == "first"
    assert choose(target)["pit_status"] == "no_prior_public_annual"
    assert choose(snapshot(), verified_cik="2")["pit_status"] == "no_verified_issuer_pair"
    assert choose(snapshot(), notice_accession="")["pit_status"] == "unverified_notice"
    assert choose(snapshot(), notice_accepted_utc="2024-02-01T15:00:00Z",
                  notice_date="2024-02-01")["pit_status"] == "outside_reviewed_coverage"


def test_withdrawal_and_signed_balances():
    withdrawal = snapshot(vintage_id="second", supersedes="first", release_type="withdrawal",
                          public_utc="2022-02-28T12:00:00Z", **dict.fromkeys(AMOUNTS, ""))
    assert choose(snapshot(), withdrawal)["pit_status"] == "withdrawn_unresolved"
    row = choose(snapshot())
    assert row["pit_roe"] is None and row["pit_current_ratio"] is None and row["pit_debt_assets"] is None
    assert row["pit_equity_usd"] == -50 and row["pit_rd_assets"] is None
    row = choose(snapshot(current_debt="5", current_liabilities="10", equity="50", rd="0"))
    assert row["pit_debt_assets"] == .4 and row["pit_current_ratio"] == 2
    assert row["pit_roe"] == -.04 and row["pit_rd_assets"] == 0


@pytest.mark.parametrize("bad", [dict(public_utc="2021-03-01T00:00:00"), dict(period_end="20201231"),
    dict(period_type="Q3"), dict(currency="GBP"), dict(release_type="revision"), dict(assets="NaN"),
    dict(public_utc="2019-12-31T10:00:00Z"), dict(unit="millions")])
def test_invalid_snapshot_rejected(bad):
    with pytest.raises(ValueError):
        choose(snapshot(**bad))


def test_review_packet_and_hash(tmp_path):
    (tmp_path/"evidence").mkdir()
    evidence = tmp_path/"evidence/a.txt"
    evidence.write_text("test-only source", encoding="utf8")
    csv = tmp_path/"vintages.csv"
    pd.DataFrame([snapshot(evidence_sha256=digest(evidence))], columns=FIELDS).to_csv(csv, index=False)
    metadata = dict(schema="annual-usd-v1", vintages_sha256=digest(csv), prepared_by="A", reviewed_by="B",
        authorized=True, identities_verified=True, public_times_verified=True, statements_reconciled=True,
        revision_history_complete=True, full_fiscal_coverage=True, original_values_preserved=True,
        complete_through_utc=LIMIT.isoformat(), reviewed_utc="2024-02-01T00:00:00Z")
    path = tmp_path/"manifest.json"
    path.write_text(json.dumps(metadata), encoding="utf8")
    assert load_panel(tmp_path)[1] == LIMIT
    for change in [dict(reviewed_by="a"), dict(public_times_verified=False),
                   dict(reviewed_utc="2099-01-01T00:00:00Z"), dict(complete_through_utc="2024-03-01T00:00:00Z")]:
        path.write_text(json.dumps({**metadata, **change}), encoding="utf8")
        with pytest.raises(ValueError):
            load_panel(tmp_path)
    path.write_text(json.dumps(metadata), encoding="utf8")
    evidence.write_text("changed", encoding="utf8")
    with pytest.raises(ValueError):
        load_panel(tmp_path)


def test_ambiguous_chain_and_linkage_rejected():
    with pytest.raises(ValueError):
        choose(snapshot(), snapshot(vintage_id="other"))
    event = dict(ORIGIN, source_record_id="r1", FORM_FKEY="NT 10-K")
    with pytest.raises(ValueError):
        attach(pd.DataFrame([event]), pd.DataFrame([event, event]), {}, None)