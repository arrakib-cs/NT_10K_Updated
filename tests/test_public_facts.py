"""Small local, synthetic SEC-shaped packets with no network dependency."""
from collections import Counter
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from src.data.public_facts import annual_releases, match, run
from src.utils.core import ROOT, digest

NT=dict(cik="1",form="NT 10-K",accession="0000000001-23-000001",filed="2023-03-01")


def fact(**extra):
    return {**dict(val=100,end="2021-12-31",filed="2022-03-01",form="10-K",fp="FY",
                   accn="0000000001-22-000001"),**extra}


def blob(*assets):
    return dict(cik=1,facts={"us-gaap":{
        "Assets":{"units":{"USD":list(assets),"CAD":[fact()]}},
        "Revenues":{"units":{"USD":[fact(start="2021-01-01"),
            fact(start="2020-01-01",end="2020-12-31",val=80),fact(start="2021-09-30",val=20)]}}
    }})


def test_later_corrections_same_day_and_missing_context():
    amended=fact(accn="0000000001-23-000002",form="10-K/A",filed=NT["filed"],val=115)
    counts=Counter()
    records=annual_releases(blob(fact(),amended),{},counts)
    reason,rows=match(NT,{},records)
    assert reason=="period_requires_review"
    by_name={r["field"]:r for r in rows}
    assert by_name["assets"]["value"]==100 and by_name["sales"]["annual_sales_growth"]==.25
    assert counts["non_usd"]==counts["wrong_context"]==1
    _,rows=match(dict(NT,filed="2023-03-02"),{},records)
    latest={r["field"]:r for r in rows}
    assert latest["assets"]["change"]=="changed_value" and latest["assets"]["value"]==115
    assert latest["sales"]["status"]=="missing_in_release"


def test_context_conflicts_and_target_period():
    records=annual_releases(blob(fact(),fact(val=180)),{},Counter())
    _,rows=match(NT,{},records)
    assert next(r for r in rows if r["field"]=="assets")["status"]=="conflicting_contexts"
    meta={NT["accession"]:dict(NT,period="2021-12-31")}
    assert match(NT,meta,records)[0]=="no_prior_annual_candidate"


def test_optional_packet_checksum_and_scope():
    with TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        with (folder/"universe.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(NT))
            writer.writeheader()
            writer.writerows([NT,dict(NT,form="NT 10-Q",cik="2")])
        def execute():
            return run(folder,folder,folder/"details.csv",folder/"table",folder/"audit")
        assert execute()["status"]=="BLOCKED_DATA_REQUIRED"
        archive=folder/"companyfacts.zip"
        with ZipFile(archive,"w") as z:
            z.writestr("CIK0000000001.json",json.dumps(blob(fact())))
            z.writestr("CIK0000000002.json","invalid if read")
        stamp=folder/"companyfacts.json"
        stamp.write_text(json.dumps(dict(sha256=digest(archive))))
        state=execute()
        assert state["issuer_count"]==state["matched_notices"]==state["growth_candidates"]==1
        assert state["strict_controls"]==[]
        stamp.write_text(json.dumps(dict(sha256="changed")))
        with pytest.raises(ValueError):
            execute()