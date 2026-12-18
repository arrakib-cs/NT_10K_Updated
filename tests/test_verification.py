"""Synthetic checks for annual-notice evidence and endpoint separation."""
from types import SimpleNamespace

import pandas as pd
import pytest

from src.data.verification import (PAIR, TAGS, attach, check_endpoint, finance, indexed_history,
                                   ordered_stamps, screen_events)


def sample():
    return dict(cik="9999999999", accession="9999999999-21-000001", form="NT 10-K",
                filed="2021-03-31", period="2020-12-31", accepted_utc="2021-03-30T23:00:00+00:00",
                index_count="1", submissions_count="1", history_complete="True",
                duplicate_accession="False", original_count="1", original_form="10-K",
                original_accession="9999999999-21-000002", original_filed="2021-04-10",
                original_accepted_utc="2021-04-10T12:00:00+00:00", index_confirmed="True",
                document_sha256="", original_document_sha256="", flags="notice_document_unconfirmed")


def test_document_gate_does_not_certify_metadata():
    result = screen_events(pd.DataFrame([sample()])).iloc[0]
    assert result.metadata_pair and result.notice_acceptance_before_filing_day
    assert not result.notice_doc and not result.documents_aligned
    for key, value in [("original_form","10-K/A"), ("original_form","10-KT"), ("flags","duplicate_period"),
                       ("original_accepted_utc",sample()["accepted_utc"]), ("index_confirmed","False")]:
        assert not screen_events(pd.DataFrame([{**sample(),key:value}])).metadata_pair.any()


def test_duplicates_forms_and_orphans():
    for records in [[sample(), sample()], [dict(sample(), form="NT 10-Q")]]:
        with pytest.raises(ValueError):
            screen_events(pd.DataFrame(records))
    with pytest.raises(ValueError):
        attach(pd.DataFrame([sample()]),pd.DataFrame([dict(cik="1", accession="other")]),PAIR)


def test_lookback_excludes_same_day_and_followup():
    d = screen_events(pd.DataFrame([sample(),dict(sample(),accession="9999999999-21-000005")]))
    support = pd.DataFrame([dict(sample(),accession="9999999999-99-000003",filed="1999-04-30",origin="index"),
                            dict(sample(),accession="9999999999-25-000003",filed="2025-04-30",origin="index")])
    counts = indexed_history(d,support)
    assert counts.earlier_indexed_nt.tolist() == [1,1] and not counts.earlier_indexed_nt_1825d.any()


def test_available_clock_and_censoring():
    r = SimpleNamespace(actual_filing_date="", observation_end="2021-04-15", competing_event="0")
    check_endpoint(r,"2021-04-15","","")
    with pytest.raises(ValueError):
        check_endpoint(r,"2021-04-15","1","2021-04-16")
    r.observation_end="2021-04-16"
    check_endpoint(r,"2021-04-15","1","2021-04-16")
    r.competing_event="1"
    check_endpoint(r,"2021-04-15","","")
    assert not ordered_stamps("bad","2021-04-16T14:00:00Z")


def test_no_same_day_finance_or_imputed_zero():
    v = pd.DataFrame([dict(cik="9999999999", notice_accession="9999999999-21-000001",
            notice_filed="2021-03-31", notice_period="2020-12-31", field=k, taxonomy="us-gaap", unit="USD",
            selected_accession="9999999999-20-000003", selected_filed="2020-04-01", original_filed="2020-04-01",
            selected_accepted_raw="2020-04-01T15:20:00Z", notice_accepted_raw="2021-03-30T23:00:00Z",
            selected_form="10-K", period_end="2019-12-31", member_sha256="f"*64,
            status="candidate" if k=="assets" else "missing_in_release", value="0" if k=="assets" else "")
            for k in TAGS])
    records, info = finance(v)
    assert records.fact_fields.iloc[0] == 1 and not records.candidate_for_size.any()
    assert info.genuine_zeros.sum() == 1
    with pytest.raises(ValueError):
        finance(v.assign(selected_filed="2021-03-31"))
    assert finance(v.iloc[:0])[0].empty




def test_synthetic_run_retains_unverified_and_detects_stale(tmp_path):
    from src.data.public_facts import HEADER
    from src.data.sec_transport import fingerprint
    from src.data.verification import run
    from src.utils.core import digest, save, strings

    def write(name, data):
        path = tmp_path / name
        save(data, path)
        return digest(path)

    def table(name, data):
        return write("output/audit/"+name+".csv",data)

    def summary(name, **fields):
        return write("output/audit/"+name+"/summary.json",fields)

    def empty(names):
        return pd.DataFrame(columns=names.split())

    source = pd.DataFrame([dict(source_record_id="1", FORM_FKEY="NT 10-K", gvkey="99",
            notice_date="2021-03-31", report_period="2020-12-31", AC_FORM_FKEY="10-K",
            missing_narrative=False, negative_provided_delay=False, provided_delay_over_365=False,
            financial_period_after_notice=True)])
    data_hash = write("data/processed/10_events.csv", source)
    write("output/historical/historical_disposition.csv",
          source[["source_record_id"]].assign(historical_status="retained"))
    validation = source[["source_record_id","FORM_FKEY","notice_date","report_period"]].copy()
    for name in ("verified_cik notice_accession annual_accession notice_accepted_utc annual_accepted_utc "
                 "notice_document_sha256 annual_document_sha256 actual_filing_date statutory_deadline "
                 "effective_due extended_deadline pit_status statutory_delay regulatory_breach commitment_date "
                 "commitment_breach right_censored observation_end competing_date competing_type duration_days "
                 "outcome_available_date legal_available_date commitment_available_date eligible_strict_prediction").split():
        validation[name] = ""
    panel_hash = write("data/processed/10_validated.csv", validation.assign(confidence="unlinked"))
    write("output/audit/10_validated.json",dict(source_sha256=data_hash,panel_sha256=panel_hash))
    summary("sec",bulk={})
    summary("universe",notices=1,issuers=1,study_quarters=1,supporting_quarters=0,source_tables={})
    summary("bridge",unique_screen=0,plan_sha256=fingerprint([]))
    table("bridge/document_sample", empty("kind key url max_bytes"))
    table("bridge/candidate_pairs", pd.DataFrame([dict(source_record_id="1", gvkey="99",notice_date="2021-03-31",
          source_period="2020-12-31", status="no_same_name_date", contradictory_firm=False,
          competing_firm=False, reused_accession=False, candidate_cik="", nt="")]))
    table("universe/events",pd.DataFrame([dict(sample(), duplicate_period=False, transitions=0,
                                                notice_amendments=0,annual_amendments=0)]))
    table("universe/support_notices",empty("cik accession filed origin form"))
    table("universe/notice_sources",pd.DataFrame([dict(sample(),origin="index",source_sha256="b"*64)]))
    table("universe/annual_candidates",empty("cik notice_accession accession form filed source_sha256 role"))
    table("universe/annual_index",empty("cik accession form filed source_sha256"))
    table("sec/documents",empty("cik accession form filed source_sha256"))
    table("sec/sources",empty("kind key sha256 selected status"))
    detail_hash = write("data/interim/05_public_facts.csv",pd.DataFrame(columns=HEADER))
    summary("public_facts",matched_notices=0,detail_sha256=detail_hash)
    outcome = run(tmp_path)
    assert outcome["metadata_pairs"] == 1 and outcome["verified_notices"] == 0
    assert outcome["verified_originals"] == outcome["reviewed_pit"] == 0
    assert outcome["historical_retained"] == 1
    folder = tmp_path/"output/audit/verification"
    assert strings(folder/"verified_events.csv").empty
    records = strings(folder/"sec_candidates.csv")
    assert len(records) == 1 and records.regulatory_breach.iloc[0] == ""
    assert outcome["outputs_sha256"] == run(tmp_path)["outputs_sha256"]
    write("data/processed/10_validated.csv",validation.assign(confidence="disputed"))
    with pytest.raises(ValueError, match="freeze mismatch"):
        run(tmp_path)




def test_public_dissemination_is_a_separate_origin():
    from src.data.verification import response_clock
    r = SimpleNamespace(public_at="", actual_filing_date="2021-04-15", observation_end="2021-04-30",
                        competing_date="", annual_accepted_utc="2021-04-15T15:00:00Z",
                        extended_deadline="2021-04-20", effective_due="2021-04-05")
    assert response_clock(r)["public_to_filing_days"] == ""
    r.public_at="2021-04-01T15:00:00Z"
    assert response_clock(r)["public_to_filing_days"] == 14
    assert response_clock(r)["resolution_15d"] == "filed"
    r.public_at=r.annual_accepted_utc
    assert response_clock(r)["public_to_filing_days"] == ""
    r.public_at="2021-04-01T15:00:00Z"
    r.actual_filing_date=""
    assert response_clock(r)["resolution_15d"] == "observed_open"
    assert response_clock(r)["resolution_30d"] == ""
    r.competing_date="2021-04-20"
    assert response_clock(r)["resolution_30d"] == "competing"

