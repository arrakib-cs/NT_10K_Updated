"""Synthetic records only. No software test simulates labels in the research data."""
from __future__ import annotations

import json
import re

import pandas as pd
import pytest

from src.features.annotations import LABELS, FIELDS
from src.features.pilot import (ROLES, HUMAN, calibration_sample, packet, process_stage,
                                read_sheet, validate_plan, adjudicated_rows)

DEFS = {k: k.replace("_", " ") for k in LABELS}
TEXT = "We will file the annual report by April 15, 2023."


def cases(partition="validation"):
    return pd.DataFrame([dict(source_record_id="1", blind_id="fictional", group="testgroup", partition=partition,
                              notice_date="2023-04-01", narrative_clean=TEXT,
                              NARRATIVE_TEXT="</script><img src=x onerror=alert(1)>",
                              reason_audit="PRIVATE_MACHINE_VALUE", actual_filing_date="PRIVATE_OUTCOME")])


def sheet(identity, explicit=True):
    yes = {"filing_dated","filing_expectation","unconditional_target"}
    if explicit:
        yes.add("explicit_commitment")
    return pd.DataFrame([["fictional", identity, k, "1" if k in yes else "0",
                          "0" if k in yes else "", str(len(TEXT)) if k in yes else "",
                          TEXT if k in yes else "", "2023-04-15" if k=="unconditional_target" else "",
                          "Explicit date tied to undertaking" if k=="unconditional_target" else ""]
                         for k in LABELS], columns=FIELDS)


def test_balancing_and_reordering():
    rows = []
    for year in range(2000,2025):
        for j in range(6):
            unusable = year==2002 and j in (0,1)
            rows.append(dict(partition="pilot", year=year, group=f"{year}_{j}", blind_id=f"{year}_{j}",
                             narrative_status="missing" if unusable else "ok",
                             word_count="" if unusable else (20,50,60,65,130,100)[j], boilerplate_count=j%2,
                             candidate_date_status=("unknown" if unusable else
                                ["unverified_date","relative_only","conditional|negated","multiple_targets|negated",
                                 "no_date_link","no_predicate_match"][j]),
                             **{k:int(j%2==0) for k in LABELS if k.startswith("reason_")}))
    pool = pd.DataFrame(rows)
    a, coverage, _ = calibration_sample(pool, 13)
    b, _, _ = calibration_sample(pool.iloc[::-1], 13)
    assert a.blind_id.tolist() == b.blind_id.tolist()
    assert len(a)==60 and a.group.nunique()==60 and a.year.nunique()==25
    assert all(coverage.selected >= coverage.minimum)
    with pytest.raises(ValueError, match="calibration pool"):
        calibration_sample(pool.assign(partition="validation"),13)


def test_escaped_blinding_and_role_isolation():
    html_a = packet(cases(), "coder_a", "validation", DEFS)
    html_b = packet(cases(), "coder_b", "validation", DEFS)
    assert "PRIVATE_" not in html_a and "<img" not in html_a
    payload = lambda html: json.loads(re.search(r'id="packet">(.*?)</script>', html)[1])
    a,b = map(payload,[html_a,html_b])
    assert not a["review"] and a["version"] != b["version"]
    assert a["cases"][0]["raw"] == cases().iloc[0].NARRATIVE_TEXT
    with pytest.raises(ValueError, match="Blinding"):
        packet(cases(),"coder_a","validation",DEFS,{"other":"unblinded"})


def test_no_approval_by_pilot_or_unattested_sheets(tmp_path):
    path = tmp_path / "input"
    path.mkdir()
    state,human = process_stage("pilot",cases("pilot"),path,tmp_path,DEFS,"manual")
    assert state["status"]=="awaiting_two_coders" and human.empty and human.columns.tolist()==HUMAN
    for role in ROLES:
        sheet(role).to_csv(path / f"{role}.csv",index=False)
    state,human = process_stage("pilot",cases("pilot"),path,tmp_path,DEFS,"manual")
    assert state["status"]=="calibration_only" and human.empty
    with pytest.raises(ValueError,match="Never promote"):
        adjudicated_rows(cases("pilot"),read_sheet(path/"adjudicated.csv",cases()))
    plan = dict(locked_on="2024-01-01",manual_sha256="manual",approved_by="test",design="all",
                pilot_review="completed",size_justification="all",blind_ids=["fictional"])
    (path/"plan.json").write_text(json.dumps(plan))
    with pytest.raises(ValueError):
        validate_plan(plan,cases("pilot"),"manual")
    frame = validate_plan(plan,cases(),"manual")
    state,human = process_stage("validation",frame,path,tmp_path,DEFS,"manual")
    assert state["status"]=="awaiting_independent_signoff" and human.empty
    signed = json.loads((tmp_path/"attestation_template.json").read_text())
    signed.update(reviewer="test", signed_on="2024-01-02")
    signed.update({k:True for k,v in signed.items() if v is False})
    (path/"attestation.json").write_text(json.dumps(signed))
    state,human = process_stage("validation",frame,path,tmp_path,DEFS,"manual")
    assert human.loc[0,"commitment_date"] == "2023-04-15"
    sheet("newcoder").to_csv(path/"coder_b.csv",index=False)
    with pytest.raises(ValueError,match="hashes"):
        process_stage("validation",frame,path,tmp_path,DEFS,"manual")


def test_expectation_alone_never_creates_a_promise(tmp_path):
    path = tmp_path/"coder_a.csv"
    sheet("reader",explicit=False).to_csv(path,index=False)
    out = adjudicated_rows(cases(),read_sheet(path,cases()))
    assert out.loc[0,"commitment_date"] == ""
    with pytest.raises(ValueError,match="precedes"):
        read_sheet(path,cases().assign(notice_date="2023-04-16"))


def test_shared_identity_and_unexplained_adjudication_block(tmp_path):
    for role in ["coder_a","coder_b"]:
        sheet("same").to_csv(tmp_path / f"{role}.csv",index=False)
    with pytest.raises(ValueError,match="distinct"):
        process_stage("pilot",cases("pilot"),tmp_path,tmp_path,DEFS,"manual")
    sheet("new",explicit=False).to_csv(tmp_path/"coder_b.csv",index=False)
    sheet("third").to_csv(tmp_path/"adjudicated.csv",index=False)
    with pytest.raises(ValueError,match="decisions"):
        process_stage("pilot",cases("pilot"),tmp_path,tmp_path,DEFS,"manual")


def test_screen_uses_human_reference_only():
    from src.features.pilot import screen_diagnostics
    from src.features.narrative import FEATURES
    frame = cases().assign(**{name:"0" for name in FEATURES["structured"]},
                           narrative_status="ok",candidate_filing_date="2023-04-15")
    human = frame[["source_record_id","blind_id"]].assign(
        **{"human_"+name:"0" for name in FEATURES["structured"]}, unconditional_target="U")
    human["human_reason_audit"] = "1"
    out = screen_diagnostics(frame, human).set_index("label")
    assert out.at["reason_audit","fn"] == 1 and out.at["reason_audit","fp"] == 0
    assert out.at["unconditional_target","scored"] == 0

