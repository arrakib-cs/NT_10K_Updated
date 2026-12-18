"""Synthetic complete text, history, duplicates and strictly bounded transport only."""
from io import BytesIO
from urllib.error import HTTPError
import json
import csv
import pytest

from src.data import sec_transport as tx
from src.data.sec_stage import stage
from src.data.universe import extract, reconcile, run, sections, yes_no


CIK="9999999998"
NT="9999999997-24-001001"
AN="9999999997-25-001002"
AGENT="Fixture Example test@example.invalid"
HEADER=b"CIK|Company Name|Form Type|Date Filed|Filename\n"
DOC="""
<SEC-DOCUMENT>{acc}.txt
<SEC-HEADER>
<ACCEPTANCE-DATETIME>{accepted}
ACCESSION NUMBER: {acc}
CONFORMED SUBMISSION TYPE: {form}
CONFORMED PERIOD OF REPORT: 20240930
FILED AS OF DATE: {filed}
CENTRAL INDEX KEY: 9999999998
</SEC-HEADER>
<DOCUMENT>
<TYPE>{form}
<FILENAME>first.htm
<TEXT>
<html><p>[ ] For the transition period</p>
PART II - RULES 12b-25(b) and (c)
<table><tr><td>&#9746;</td><td>Representation (a)</td></tr></table>
PART III - NARRATIVE
State below in reasonable detail the reasons for being unable to file within the prescribed time period.
<p>Testing on December 31.</p>
<script>Hidden</script>
PART IV - OTHER INFORMATION
(2) Have all other periodic reports been filed? Yes [x] No [ ]
(3) Is it anticipated that any results will change? [ ] Yes [X] No
</html>
</TEXT>
</DOCUMENT>
<DOCUMENT><TYPE>EX-99
<TEXT>Do not include this exhibit</TEXT></DOCUMENT>
</SEC-DOCUMENT>
"""


def filing(annual=False):
    return DOC.format(acc=AN if annual else NT,form="10-K" if annual else "NT 10-K",
                      accepted="20250103100000" if annual else "20241230160000",
                      filed="20250103" if annual else "20241230").encode()


def metadata(annual=False):
    return dict(cik=CIK,accession=AN if annual else NT,form="10-K" if annual else "NT 10-K",
                filed="2025-01-03" if annual else "2024-12-30",period="2024-09-30",
                accepted_raw="2025-01-03T15:00:00Z" if annual else "2024-12-30T21:00:00Z",
                document_accepted_raw="20250103100000" if annual else "20241230160000",
                history_complete="True",document_status="matched")


def indexline(row):
    return f"{row['cik']}|Synthetic|{row['form']}|{row['filed']}|edgar/data/{row['cik']}/{row['accession']}.txt\n".encode()


def test_part_iii_offsets_and_yes_no():
    raw=filing()
    result=extract(tx.Target("document",CIK+"/"+NT),raw)
    assert result["candidate_narrative"]=="Testing on December 31."
    assert result["part_iii_visible"]==result["visible_text"][result["part_iii_start"]:result["part_iii_end"]]
    assert "Hidden" not in result["visible_text"] and "exhibit" not in result["visible_text"]
    assert result["text_sha256"]==tx.digest(raw[result["text_start_byte"]:result["text_end_byte"]])
    assert (result["part_ii_box"],result["part_iv_2"],result["part_iv_3"])==("checked","yes","no")
    assert result["transition_box"]=="unchecked"
    assert yes_no("Yes [x] No [x]")[0]=="ambiguous"
    assert yes_no("Yes No")[0]=="unknown"
    assert sections("Part III Narrative no delimiting heading")["section_status"]=="missing_or_ambiguous"


def test_study_boundaries_and_complete_document_join(tmp_path):
    folder,staged,out=tmp_path/"repo",tmp_path/"sec",tmp_path/"out"
    def put(kind,key,body):
        path=tmp_path/"input"
        path.write_bytes(body)
        tx.acquire(folder,tx.Target(kind,key),local=path)
    n,a=metadata(),metadata(True)
    future=dict(n,filed="2025-01-08",accession="9999999997-25-001003")
    old=dict(n,filed="1999-02-08",accession="9999999997-99-001004")
    put("master","2024Q4",HEADER+indexline(n)+indexline(dict(n,form="NT 10-Q")))
    put("support","1999Q1",HEADER+indexline(old))
    put("support","2025Q1",HEADER+indexline(a)+indexline(future))
    for row,flag in [(n,False),(a,True)]:
        put("document",CIK+"/"+row["accession"],filing(flag))
    cols={"filingDate":"filed","accessionNumber":"accession","form":"form",
          "acceptanceDateTime":"accepted_raw","reportDate":"period"}
    recent={k:[n[v],a[v]] for k,v in cols.items()}
    recent["primaryDocument"]=["first.htm","first.htm"]
    put("issuer",CIK,tx.encoded(dict(cik=CIK,name="Synthetic",filings=dict(recent=recent,files=[]))))
    assert stage(folder,staged)["universe"]==1
    info=run(staged,folder,out)
    assert info["notices"]==info["source_consistent_candidates"]==1
    assert info["part_iii_candidates"]==1 and info["supporting_index_notices"]==2
    assert info["support_requests"]==26 and info["verified_links"]==0
    with (out/"events.csv").open() as f:
        event=list(csv.DictReader(f))[0]
    assert event["original_accession"]==AN and event["candidate_resolution_days"]=="4"


def test_missing_ambiguous_and_unordered_outcomes():
    n,a=metadata(),metadata(True)
    def candidate(more,idx=None):
        return reconcile([n,a] if idx is None else idx,[n,*more],[n],{})[0][0]
    assert candidate([])["status"]=="unresolved"
    assert "multiple_originals" in candidate([a,a])["flags"]
    assert "transition_review" in candidate([dict(a,form="10-KT")])["flags"]
    assert "annual_before_notice" in candidate([dict(a,filed="2024-12-29")])["flags"]
    assert "acceptance_order_conflict" in candidate([dict(a,accepted_raw=n["accepted_raw"])])["flags"]
    assert candidate([dict(a,form="10-K/A")])["annual_amendments"]==1
    assert candidate([a],[n,n,a])["duplicate_accession"]
    assert candidate([a,dict(n,accession="9999999997-24-001000")])["duplicate_period"]


def test_no_study_input_is_blocked(tmp_path):
    stage(tmp_path/"repo",tmp_path/"sec")
    result=run(tmp_path/"sec",tmp_path/"repo",tmp_path/"out")
    assert result["status"].startswith("BLOCKED") and result["network_requests"]==0
    assert result["support_requests"]==28
    assert tx.fingerprint(tx.quarters())=="0ab663445225c6f55db6b88ca1f3da17375467c33f56e7992d1b3abfda897e82"


@pytest.mark.parametrize("code,retry_after,budget,expected",[
    (401,"",2,1),(403,"",2,1),(429,"",2,1),(503,"600",2,1),(503,"",1,1),(502,"",2,2)])
def test_backoff_and_receipts(tmp_path,monkeypatch,code,retry_after,budget,expected):
    sent=[]; waits=[]
    monkeypatch.setattr(tx.time,"sleep",waits.append)
    plan=[tx.Target("master","2024Q4")]
    class Response(BytesIO):
        status=200
        headers={}
        def geturl(self):
            return sent[-1]
    class Opener:
        def open(self,request,timeout):
            sent.append(request.full_url)
            if len(sent)==1:
                raise HTTPError(sent[-1],code,"synthetic",{"Retry-After":retry_after},None)
            return Response(HEADER+indexline(metadata()))
    def collect():
        return tx.execute(tmp_path,plan,approved=True,approved_hash=tx.fingerprint(plan),
                          maximum=budget,retries=2,agent=AGENT,opener_factory=lambda *_:Opener())
    if expected==1:
        with pytest.raises(HTTPError):
            collect()
    else:
        assert collect()==collect()
    assert len(sent)==expected and waits==[1.1,5][:expected]
    attempts=[r for r in tx.catalog(tmp_path)[2] if r["method"]=="GET"]
    assert sorted(r["attempt"] for r in attempts)==list(range(1,expected+1))
