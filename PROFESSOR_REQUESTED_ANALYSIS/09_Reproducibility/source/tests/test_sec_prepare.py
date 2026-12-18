"""Synthetic API shapes only, no real SEC requests."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from scripts import sec_prepare as sec
from src.data.timing import verified_link


def index_fixture():
    filing = {"filingDate":["2003-04-01", "2003-04-08"], "reportDate":["2002-12-31","2002-12-31"],
              "accessionNumber":["9999999998-03-000001","9999999998-03-000002"], "form":["NT 10-K","10-K"]}
    older = dict(name="history.json",filingFrom="2001-01-01",filingTo="2002-01-01",filingCount=1)
    return dict(cik="9999999998",filings=dict(recent=filing,files=[older]))


def test_no_request_by_default_or_without_consent(monkeypatch,capsys):
    monkeypatch.setattr(sec, "build_opener", lambda *args: pytest.fail("Unexpected network"))
    sec.main(["--cik","9999999998"])
    assert "Offline preview" in capsys.readouterr().out
    for approved, agent in [(False,"Example test@example.invalid"),(True,""),(True,"Example\r\n test@example.invalid")]:
        with pytest.raises(ValueError):
            sec.fetch("9999999998",approved,agent)


def test_staged_rows_are_candidates_with_separate_verified_link():
    rows, gaps = sec.prepare(json.dumps(index_fixture()),"9999999998")
    assert gaps.still_needed.all()
    for col in ("filed","period"):
        rows[col] = pd.to_datetime(rows[col])
    event = SimpleNamespace(gvkey="synthetic",notice_date=pd.Timestamp("2003-04-01"),report_period=pd.Timestamp("2002-12-31"),
                            AC_FORM_FKEY="10-K",provided_actual_date=pd.Timestamp("2003-04-08"))
    mapping = pd.DataFrame({"gvkey":["synthetic"],"cik":["9999999998"],"verified":[False],
                            "start":[pd.Timestamp("2003-01-01")],"end":[pd.Timestamp("2003-12-31")]})
    assert verified_link(event,mapping,rows)[1] is None
    assert verified_link(event,mapping.assign(verified=True),rows)[0] == "matched_candidate"


def test_rejects_ragged_or_wrong_issuer_and_duplicate_accessions():
    x = index_fixture()
    with pytest.raises(ValueError,match="CIK"):
        sec.prepare(json.dumps(x),"9999999997")
    x["filings"]["recent"]["form"].pop()
    with pytest.raises(ValueError,match="arrays"):
        sec.prepare(json.dumps(x),"9999999998")
    x = index_fixture()
    x["filings"]["recent"]["accessionNumber"][1] = x["filings"]["recent"]["accessionNumber"][0]
    with pytest.raises(ValueError,match="same accession"):
        sec.prepare(json.dumps(x),"9999999998")


def test_known_older_file_without_report_period_remains_unresolved():
    block = {"filingDate":["2001-03-31"],"reportDate":[""],"accessionNumber":["9999999998-01-000001"],"form":["10-K/A"]}
    path = SimpleNamespace(name="history.json", read_bytes=lambda: json.dumps(block).encode())
    staged, gaps = sec.prepare(json.dumps(index_fixture()),"9999999998",[path])
    assert not gaps.still_needed.any()
    assert staged.iloc[-1].period == "" and staged.iloc[-1].form == "10-K/A"
    block["filingDate"] = ["2020-02-29"]
    with pytest.raises(ValueError,match="outside index"):
        sec.prepare(json.dumps(index_fixture()),"9999999998",[path])

