"""Synthetic SEC-shaped fixtures. No live requests or production evidence files."""
import csv
from io import BytesIO
import json
from urllib.error import HTTPError

import pytest

from scripts import sec_collect, sec_prepare
from src.data import sec_transport as t
from src.data.sec_stage import parse_document, stage

ISSUER = "9999999998"
AGENT = "Synthetic Research contact@example.invalid"
ACC = "9999999997-03-000001"  # Different filer agent
ACTUAL = "9999999997-03-000002"
SEG = "CIK"+ISSUER+"-submissions-001.json"
MASTER = b"""Synthetic test index
CIK|Company Name|Form Type|Date Filed|Filename
-----------------
9999999998|Example|nt 10-k|2003-04-01|edgar/data/9999999998/9999999997-03-000001.txt
9999999998|Example|NT 10-Q|2003-04-01|edgar/data/9999999998/9999999997-03-000003.txt
"""
HEADER = """<SEC-DOCUMENT>{acc}.txt
<SEC-HEADER>
<ACCEPTANCE-DATETIME>20030401185500
ACCESSION NUMBER: {acc}
CONFORMED SUBMISSION TYPE: {form}
CONFORMED PERIOD OF REPORT: 20021231
FILED AS OF DATE: {filed}
FILER:
    CENTRAL INDEX KEY: 9999999998
</SEC-HEADER>
<DOCUMENT>
<TYPE>{form}
<SEQUENCE>1
<FILENAME>{filename}
<TEXT>
Synthetic text only
</TEXT>
</DOCUMENT>
</SEC-DOCUMENT>
"""


def block(acc=ACC, form="nt 10-k", day="2003-04-01", name="late.htm"):
    return {"filingDate":[day],"form":[form],"reportDate":["2002-12-31"],
            "acceptanceDateTime":[day+"T18:55:00.000Z"],"primaryDocument":[name],"accessionNumber":[acc]}


def index():
    return dict(cik=ISSUER,name="Example",formerNames=[{"name":"Old example","from":"1990-01-01","to":"2000-01-01"}],
                filings={"recent":block(ACTUAL,"10-K","2003-04-11","report.htm"),
                         "files":[dict(name=SEG,filingFrom="2003-04-01",filingTo="2003-04-01",filingCount=1)]})


def store(tmp_path,kind,key,data):
    raw = tmp_path/"input.txt"
    content = data if isinstance(data,bytes) else t.encoded(data)
    raw.write_bytes(content)
    result = t.acquire(tmp_path/"repo",t.Target(kind,key),local=raw)
    assert raw.read_bytes()==content
    assert (tmp_path/"repo"/"objects"/result).read_bytes()==content
    return result


def rows(tmp_path,stem):
    with (tmp_path/"out"/(stem+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def run(tmp_path):
    return stage(tmp_path/"repo",tmp_path/"out")


def test_preview_and_empty_stage(tmp_path,capsys,monkeypatch):
    monkeypatch.setattr(sec_collect,"execute",lambda *a,**kw:pytest.fail("Unexpected network"))
    sec_collect.main([])
    plan = json.loads(capsys.readouterr().out)
    summary = run(tmp_path)
    assert plan["count"]==summary["requests"]["master"]["count"]==100
    assert t.fingerprint(t.read_plan(tmp_path/"out"/"master_requests.csv"))==plan["plan_sha256"]
    assert summary["network_requests"]==summary["filings"]==0
    assert not (tmp_path/"repo").exists()
    assert all(rows(tmp_path,k)==[] for k in ("filings","names","universe","exceptions"))
    assert plan["requests"][0]["url"].endswith("full-index/2000/QTR1/master.idx")
    assert plan["requests"][-1]["url"].endswith("full-index/2024/QTR4/master.idx")


@pytest.mark.parametrize("kind,key",[
    ("issuer","0"),("master","2025Q1"),("segment","../submissions.json"),
    ("segment",SEG+"?secret"),("document","123/http://other.invalid/"),("evil","x")])
def test_target_allowlist(kind,key):
    with pytest.raises(ValueError):
        t.Target(kind,key)


def test_index_segments_documents_provenance_and_history(tmp_path):
    master = store(tmp_path,"master","2003Q2",MASTER)
    assert run(tmp_path)["requests"]["issuer"]["count"]==1
    assert rows(tmp_path,"universe")[0]["source_sha256"]==master
    issuer = store(tmp_path,"issuer",ISSUER,index())
    first = run(tmp_path)
    assert first["filings"]==first["universe"]==1
    assert first["requests"]["segment"]["count"]==1
    assert rows(tmp_path,"filings")[0]["history_complete"]=="False"
    assert [x["name_type"] for x in rows(tmp_path,"names")]==["current","former"]
    segment = store(tmp_path,"segment",SEG,block())
    assert run(tmp_path)["requests"]["document"]["count"]==2
    for acc,form,filename,filed in [(ACC,"NT 10-K","late.htm","20030401"),(ACTUAL,"10-K","report.htm","20030411")]:
        original = HEADER.format(acc=acc,form=form,filename=filename,filed=filed).encode()
        store(tmp_path,"document",ISSUER+"/"+acc,original)
    info = run(tmp_path)
    assert info["exceptions"]==0 and info["documents_matched"]==2
    assert not info["coverage_verified"] and not info["issuer_identity_verified"]
    assert info["requests"]["document"]["count"]==0
    annual,notice = rows(tmp_path,"filings")
    assert annual["source_sha256"]==issuer==notice["index_sha256"]
    assert notice["source_sha256"]==segment
    assert notice["history_complete"]=="True" and notice["period"]=="2002-12-31"
    assert notice["document_status"]=="matched" and len(notice["document_sha256"])==64
    assert rows(tmp_path,"universe")[0]["path"].endswith(ACC+".txt")
    assert run(tmp_path)==info


def test_invalid_segment_bounds_and_master_quarter(tmp_path):
    store(tmp_path,"master","2004Q2",MASTER)
    store(tmp_path,"issuer",ISSUER,index())
    store(tmp_path,"segment",SEG,block(day="2003-04-02"))
    info = run(tmp_path)
    assert info["filings"]==1 and info["universe"]==0 and info["history_complete_ciks"]==0
    assert rows(tmp_path,"segments")[0]["status"]=="invalid"
    assert {r["kind"] for r in rows(tmp_path,"exceptions")}=={"master","segment"}


def test_header_or_period_conflict_cannot_satisfy_document_gate(tmp_path):
    original = HEADER.format(acc=ACTUAL,form="10-K",filename="report.htm",filed="20030411").encode()
    with pytest.raises(ValueError,match="identity"):
        parse_document(t.Target("document",ISSUER+"/"+ACC),original)
    store(tmp_path,"issuer",ISSUER,index())
    store(tmp_path,"document",ISSUER+"/"+ACTUAL,original.replace(b"20021231",b"20011231"))
    assert run(tmp_path)["documents_matched"]==0
    row = rows(tmp_path,"filings")[0]
    assert row["document_status"]=="conflict_or_incomplete" and not row["document_sha256"]
    assert row["document_period"]=="2001-12-31"


def test_duplicate_history_preserved_and_never_complete(tmp_path):
    data = index()
    data["filings"]["recent"]=block()
    store(tmp_path,"issuer",ISSUER,data)
    store(tmp_path,"segment",SEG,block())
    info = run(tmp_path)
    assert info["filings"]==2 and not info["history_complete_ciks"]
    assert any("Duplicate accession" in row["reason"] for row in rows(tmp_path,"exceptions"))


def test_conflict_and_integrity_detection(tmp_path):
    first = store(tmp_path,"master","2003Q2",MASTER)
    store(tmp_path,"master","2003Q2",MASTER.replace(b"Example",b"Alternate"))
    assert run(tmp_path)["universe"]==0
    (tmp_path/"repo"/"selection.csv").write_text("kind,key,sha256,reason\nmaster,2003Q2,"+first+",synthetic\n")
    assert run(tmp_path)["universe"]==1
    obj = tmp_path/"repo"/"objects"/first
    obj.write_bytes(b"tamper simulation")
    assert run(tmp_path)["exceptions"]>=1
    assert any("checksum" in row["reason"] for row in rows(tmp_path,"exceptions"))
    with pytest.raises(ValueError,match="integrity"):
        t.preserve(obj,MASTER)


def test_rejected_response_saved_but_excluded(tmp_path):
    with pytest.raises(ValueError,match="Unexpected master"):
        store(tmp_path,"master","2003Q2",b"<html>Access denied</html>")
    info = run(tmp_path)
    assert info["accepted_objects"]==0 and info["exceptions"]==1
    assert rows(tmp_path,"sources")[0]["status"]=="failed"


def test_no_request_without_all_live_gates(tmp_path):
    plan=t.quarters()
    args=dict(approved=True,approved_hash=t.fingerprint(plan),maximum=100,agent=AGENT,
              opener_factory=lambda *x:pytest.fail("Unexpected network"))
    for invalid in [dict(approved=False),dict(approved_hash="bad"),dict(maximum=101),
                    dict(maximum=99),dict(agent=""),dict(agent="X\r\n test@example.invalid")]:
        with pytest.raises(ValueError):
            t.execute(tmp_path,plan,**(args|invalid))
    assert not (tmp_path/"receipts").exists()


def test_mock_throttle_cache_stop_and_receipt(tmp_path,monkeypatch):
    waits,requests=[],[]
    monkeypatch.setattr(t.time,"sleep",waits.append)
    class Response(BytesIO):
        status=200
        headers={}
        def geturl(self):
            return requests[-1]

    class Opener:
        def open(self,request,timeout):
            assert timeout==60 and request.get_method()=="GET"
            assert request.get_header("User-agent")==AGENT
            requests.append(request.full_url)
            if len(requests)>1:
                raise HTTPError(request.full_url,429,"Too many",{"Retry-After":"600"},None)
            return Response(MASTER)

    plan=[t.Target("master",q) for q in ("2003Q2","2003Q3","2003Q4")]
    args=dict(approved=True,maximum=3,agent=AGENT,opener_factory=lambda *x:Opener())
    with pytest.raises(HTTPError):
        t.execute(tmp_path/"repo",plan,approved_hash=t.fingerprint(plan),**args)
    t.execute(tmp_path/"repo",plan[:1],approved_hash=t.fingerprint(plan[:1]),**args)
    assert len(requests)==2 and waits==[1.1,1.1]
    run(tmp_path)
    log=rows(tmp_path,"sources")
    assert {r["status"] for r in log}=={"saved","failed","cached"}
    assert any(r["http_status"]=="429" and r["retry_after"]=="600" for r in log)
    assert AGENT not in json.dumps(log)
    assert not (tmp_path/"repo"/"transport.lock").exists()


def test_legacy_interface_registers_originals(tmp_path,monkeypatch):
    monkeypatch.setattr(sec_prepare,"FOLDER",tmp_path/"repo")
    monkeypatch.setattr(sec_prepare,"ROOT",tmp_path)
    top = tmp_path/"input.json"
    old = tmp_path/SEG
    top.write_bytes(t.encoded(index()))
    old.write_bytes(t.encoded(block()))
    sec_prepare.main(["--cik",ISSUER,"--input",str(top),"--older",str(old)])
    assert run(tmp_path)["history_complete_ciks"]==1
