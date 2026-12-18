"""Offline extraction from original EDGAR master indexes, submissions and complete filings."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from datetime import date, datetime
from io import BytesIO
import json
from pathlib import Path
import re

from scripts.sec_prepare import parse_filing_block, date_field
from src.data.sec_transport import ACCESSION, Target, catalog, cik, digest, encoded, fingerprint, quarters

ORIGINAL = {"10-K","10KSB","10-K405","10KSB40","10-KT","10KT405"}
NOTICE = "NT 10-K"
TABLES = {
    "filings":"cik form period filed accession accepted_raw primary_document source_sha256 document_sha256 "
              "history_complete source_url document_url document_path index_sha256 document_status "
              "document_period document_accepted_raw",
    "names":"cik name name_type from_date to_date source_sha256 source_url",
    "universe":"cik name form filed accession year quarter path source_sha256 source_url",
    "exceptions":"kind reference reason source_sha256",
    "documents":"cik accession form period filed accepted_raw primary_document source_sha256 source_url path",
    "sources":"kind key url sha256 bytes selected method status http_status initiated_utc finished_utc "
              "request_id batch_id attempt plan_sha256 receipt_sha256 reason etag last_modified retry_after",
    "segments":"cik key filing_count filing_from filing_to index_sha256 source_sha256 status",
    "quarters":"key url source_sha256 status notices issues",
}
MASTER_HEADER = b"CIK|Company Name|Form Type|Date Filed|Filename"
MASTER_PATH = re.compile(r"edgar/data/([0-9]{1,10})/("+ACCESSION+r")\.txt")
PARSE_ERRORS = (KeyError, ValueError, TypeError, AttributeError, IndexError, OSError, OverflowError)


def normalized(form):
    return " ".join(form.split()).upper()


def write_csv(out, stem, rows, columns=None):
    with (out / f"{stem}.csv").open("w",newline="",encoding="utf8") as stream:
        writer = csv.DictWriter(stream,fieldnames=columns or TABLES[stem].split(),extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def master_rows(target, body, sha, issues, *, forms=(NOTICE,)):
    """Preserve duplicate index rows. A CIK in the accession can identify a filing agent."""
    year, quarter = int(target.key[:4]), int(target.key[-1])
    header, seen = False, 0
    for line, raw in enumerate(BytesIO(body),1):
        raw = raw.strip()
        if not header:
            if raw == MASTER_HEADER:
                header = True
            elif line > 100:
                break
            continue
        if not raw or raw.startswith(b"---"):
            continue
        fields = raw.split(b"|")
        try:
            if len(fields)!=5:
                raise ValueError("Invalid master field count")
            seen += 1
            form = normalized(fields[2].decode("ascii"))
            if form not in forms:
                continue
            identifier = cik(fields[0].decode("ascii"))
            name = fields[1].decode("latin1").strip()
            filed = date.fromisoformat(fields[3].decode("ascii").strip()).isoformat()
            day = date.fromisoformat(filed)
            if (day.year,(day.month-1)//3+1)!=(year,quarter):
                raise ValueError("Notice date outside requested index")
            path = fields[4].decode("ascii").strip()
            match = MASTER_PATH.fullmatch(path)
            if not match or cik(match[1])!=identifier or not name:
                raise ValueError("Malformed path, conflicting issuer or missing name")
            yield dict(cik=identifier,name=name,form=form,filed=filed,accession=match[2],year=year,
                       quarter=quarter,path=path,source_sha256=sha,source_url=target.url)
        except (UnicodeError,ValueError) as exc:
            issues.append(("master",f"{target.key} line {line}",str(exc),sha))
    if not header or not seen:
        raise ValueError("Missing master header or no index records")


def header_field(text, caption, tag=None):
    match = re.search(r"(?im)^\s*"+re.escape(caption)+r":[ \t]*([^\r\n]+)",text)
    if not match and tag:
        match = re.search(r"(?im)^\s*<"+tag+r">[ \t]*([^<\r\n]+)",text)
    return match[1].strip() if match else ""


def parse_document(target,body):
    """Parse the identity-bearing SEC header only. No rendering or execution of embedded files."""
    issuer, accession = target.key.split("/")
    # Old EDGAR files use an outer Privacy-Enhanced Mail envelope. Keep original hashes.
    start=b'-----BEGIN PRIVACY-ENHANCED MESSAGE-----'
    end=b'-----END PRIVACY-ENHANCED MESSAGE-----'
    if body.lstrip().startswith(start):
        match=re.search(rb'(?m)^<(?:SEC|IMS)-DOCUMENT>',body[:16384])
        if not match or not body.rstrip().endswith(end):
            raise ValueError("Incomplete SEC filing envelope")
        body=body[match.start():body.rfind(end)]
    source = body[:1024*1024].decode("latin1")
    if not re.match(r"\s*<(SEC|IMS)-DOCUMENT>",source,re.I) or not re.search(
            rb"</(?:SEC|IMS)-DOCUMENT>\s*$",body[-2048:],re.I):
        raise ValueError("Incomplete SEC filing envelope")
    header, marker, primary = source.partition("<DOCUMENT>")
    if not marker or not re.search(r"(?i)<(?:SEC|IMS)-HEADER>",header):
        raise ValueError("Missing SEC header or document marker")
    saved = header_field(header,"ACCESSION NUMBER","ACCESSION-NUMBER")
    entities = re.findall(r"(?im)^\s*(?:CENTRAL INDEX KEY:|<CIK>)[ \t]*([0-9]{1,10})[ \t]*\r?$",header)
    if saved!=accession or issuer not in {cik(value) for value in entities}:
        raise ValueError("Document identity differs from requested issuer or accession")
    form = normalized(header_field(header,"CONFORMED SUBMISSION TYPE","TYPE"))
    primary_header = primary.partition("<TEXT>")[0]
    if not form or form!=normalized(header_field(primary_header,"TYPE","TYPE")):
        raise ValueError("Submission and first document types missing or inconsistent")
    filename = header_field(primary_header,"FILENAME","FILENAME")
    filed = header_field(header,"FILED AS OF DATE","FILING-DATE")
    # Some early original submissions omit FILENAME. Permit archival intake
    # only with a bounded sequence-one payload. No filename is manufactured,
    # and blank primary names still prevent metadata confirmation.
    unnamed_legacy = (not filename and "<FILENAME>" not in primary_header.upper()
        and date.fromisoformat(filed) < date(2001,1,1)
        and header_field(primary_header,"SEQUENCE","SEQUENCE")=="1"
        and b"<TEXT>" in body and b"</TEXT>" in body.split(b"</DOCUMENT>",1)[0]
        and b"</DOCUMENT>" in body)
    if (not filename and not unnamed_legacy) or "/" in filename or chr(92) in filename:
        raise ValueError("Missing or invalid primary document filename")
    period = header_field(header,"CONFORMED PERIOD OF REPORT","PERIOD")
    accepted = header_field(header,"ACCEPTANCE DATETIME","ACCEPTANCE-DATETIME")
    if accepted:
        datetime.strptime(accepted,"%Y%m%d%H%M%S")
    return dict(cik=issuer,accession=accession,form=form,period=date.fromisoformat(period).isoformat() if period else "",
                filed=date.fromisoformat(filed).isoformat(),accepted_raw=accepted,primary_document=filename)


def parse_index(target,body):
    data = json.loads(body)
    if cik(data["cik"])!=target.key:
        raise ValueError("Issuer does not match submissions URL")
    filings = data["filings"]
    files = filings.get("files",[])
    if not isinstance(files,list):
        raise ValueError("Invalid segment directory")
    return data,parse_filing_block(filings["recent"],target.key),files


def validate_object(target,body):
    if target.kind in ("master","support"):
        if MASTER_HEADER not in body[:16384] or b"edgar/data/" not in body:
            raise ValueError("Unexpected master index content")
    elif target.kind=="issuer":
        parse_index(target,body)
    elif target.kind=="segment":
        parse_filing_block(json.loads(body),target.key[3:13])
    else:
        parse_document(target,body)


def history_day(value):
    # SEC bulk archive serializes date-valued bounds at UTC midnight.
    if isinstance(value,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT00:00:00(?:\.0+)?Z',value):
        value=value[:10]
    return date_field(value,optional=True)


def names(data, target, sha, issues):
    former = data.get("formerNames",[])
    if not isinstance(former,list):
        issues.append(("names",target.key,"Invalid former name list",sha))
        former = []
    for item, category in [({"name":data.get("name")},"current"),*((k,"former") for k in former)]:
        try:
            name = item["name"].strip()
            start,end = (history_day(item.get(col)) for col in ("from","to"))
            if not name or (start and end and start>end):
                raise ValueError("Empty issuer name or conflicting dates")
            yield dict(cik=target.key,name=name,name_type=category,from_date=start,to_date=end,
                       source_sha256=sha,source_url=target.url)
        except PARSE_ERRORS as exc:
            issues.append(("names",target.key,str(exc),sha))


def history(target,body,sha,selected,load,issues,registered,segments,issuer_names):
    data,recent,older = parse_index(target,body)
    issuer_names.extend(names(data,target,sha,issues))
    complete = "files" in data["filings"]
    if not complete:
        issues.append(("issuer",target.key,"No explicit history file list",sha))
    frames = [(target,sha,recent)]
    observed = set()
    for desc in older:
        outcome = dict(cik=target.key,index_sha256=sha,status="invalid")
        try:
            entry = Target("segment",desc["name"])
            outcome.update(key=entry.key)
            if entry.key[3:13]!=target.key or entry in observed:
                raise ValueError("Wrong issuer or repeated segment")
            observed.add(entry)
            n = int(desc["filingCount"])
            start,end = date_field(desc["filingFrom"]),date_field(desc["filingTo"])
            if start>end or n<1:
                raise ValueError("Invalid history bounds")
            registered.add(entry)
            outcome.update(filing_from=start,filing_to=end,filing_count=n)
            if entry not in selected:
                outcome["status"]="missing"
                raise ValueError("Missing listed segment")
            segment_sha = selected[entry]
            outcome.update(source_sha256=segment_sha)
            rows = parse_filing_block(json.loads(load(entry)),target.key)
            if len(rows)!=n or not rows.filed.between(start,end).all():
                raise ValueError("Historical count or date outside submissions index")
            frames.append((entry,segment_sha,rows))
            outcome["status"]="matched"
        except PARSE_ERRORS as exc:
            complete = False
            issues.append(("segment",outcome.get("key",target.key),str(exc),outcome.get("source_sha256",sha)))
        segments.append(outcome)
    counts = Counter(acc for _,_,f in frames for acc in f.accession)
    duplicates = {a for a,n in counts.items() if n>1}
    for acc in sorted(duplicates):
        issues.append(("issuer",target.key+"/"+acc,"Duplicate accession within issuer history",sha))
    return frames,complete and not duplicates and bool(counts),duplicates


def stage(folder:Path,out:Path):
    """No external requests. Stream one issuer at a time and retain unresolved metadata."""
    out.mkdir(parents=True,exist_ok=True)
    selected,issues,audit = catalog(folder)
    by_kind = defaultdict(list)
    for item in sorted(selected):
        by_kind[item.kind].append(item)
    def load(item):
        body = (folder/"objects"/selected[item]).read_bytes()
        if digest(body)!=selected[item]:
            raise ValueError("Source changed after catalog")
        return body

    universe,quarter_log,issuer_names,segments = [],[],[],[]
    docs,registered,nt_docs,annual_docs = {},set(),set(),set()
    for target in quarters():
        sha = selected.get(target,"")
        log = dict(key=target.key,url=target.url,source_sha256=sha,status="missing",notices=0,issues=0)
        if sha:
            before = len(issues)
            try:
                rows = list(master_rows(target,load(target),sha,issues))
                universe.extend(rows)
                log.update(notices=len(rows),status="review" if len(issues)>before else "parsed")
            except PARSE_ERRORS as exc:
                issues.append(("master",target.key,str(exc),sha))
                log["status"]="invalid"
            log.update(issues=len(issues)-before)
        quarter_log.append(log)
    master_n = Counter((r["cik"],r["accession"]) for r in universe)
    for row in universe:
        entry = Target("document",row["cik"]+"/"+row["accession"])
        if entry not in nt_docs and master_n[row["cik"],row["accession"]]>1:
            issues.append(("master",entry.key,"Repeated index key",row["source_sha256"]))
        nt_docs.add(entry)
    for target in by_kind["document"]:
        sha = selected[target]
        try:
            docs[target] = dict(**parse_document(target,load(target)),source_sha256=sha,source_url=target.url,
                                path=f"data/external/sec/objects/{sha}")
        except PARSE_ERRORS as exc:
            issues.append(("document",target.key,str(exc),sha))

    filings_n,matched,complete_n = 0,0,0
    nt_submitted = {}
    with (out/"filings.csv").open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=TABLES["filings"].split())
        writer.writeheader()
        for target in by_kind["issuer"]:
            sha = selected[target]
            try:
                frames,complete,duplicates = history(target,load(target),sha,selected,load,issues,
                                                      registered,segments,issuer_names)
            except PARSE_ERRORS as exc:
                issues.append(("issuer",target.key,str(exc),sha))
                continue
            complete_n += int(complete)
            periods,annuals = set(),[]
            for origin,source_hash,frame in frames:
                for row in frame.fillna("").to_dict("records"):
                    form = row["form"] = normalized(row["form"])
                    doc = Target("document",target.key+"/"+row["accession"])
                    original = docs.get(doc)
                    relevant = form==NOTICE and "2000"<=row["filed"][:4]<="2024"
                    row.update(history_complete=complete,source_sha256=source_hash,source_url=origin.url,index_sha256=sha,
                               document_url=doc.url,document_status="missing" if relevant or form in ORIGINAL else "outside_scope")
                    if original:
                        row.update(document_period=original["period"],document_accepted_raw=original["accepted_raw"])
                        if row["accession"] in duplicates or any(
                                not row[k] or original[k]!=row[k] for k in ("filed","period","form","primary_document")):
                            row["document_status"]="conflict_or_incomplete"
                            issues.append(("document",doc.key,"Header and submissions incomplete or inconsistent",
                                           original["source_sha256"]))
                        else:
                            row.update(document_sha256=original["source_sha256"],document_path=original["path"],
                                       document_status="matched")
                            matched += 1
                    if relevant:
                        nt_docs.add(doc)
                        nt_submitted[doc]=row["filed"]
                        if row["period"]:
                            periods.add(row["period"])
                        else:
                            issues.append(("issuer",doc.key,"NT reporting period missing",source_hash))
                    elif form in ORIGINAL:
                        annuals.append((doc,row["period"]))
                    writer.writerow(row)
                    filings_n += 1
            annual_docs.update(doc for doc,period in annuals if period in periods)

    for item in sorted(set(by_kind["segment"])-registered):
        issues.append(("segment",item.key,"Segment not listed in selected index",selected[item]))
    for row in universe:
        doc = Target("document",row["cik"]+"/"+row["accession"])
        if row["filed"] != nt_submitted.get(doc):
            issues.append(("reconciliation",doc.key,"No same-date submissions notice",row["source_sha256"]))
    for doc in sorted(nt_submitted):
        if tuple(doc.key.split("/")) not in master_n:
            issues.append(("reconciliation",doc.key,"Missing master notice or quarter",selected[Target("issuer",doc.key[:10])]))

    for record in audit:
        record["selected"] = (record["status"]=="saved" and
                              selected.get(Target(record["kind"],record["key"]))==record.get("sha256"))
    for name,rows in (("universe",universe),("names",issuer_names),("segments",segments),
                      ("documents",docs.values()),("quarters",quarter_log),("sources",audit)):
        write_csv(out,name,rows)
    write_csv(out,"exceptions",(dict(zip(TABLES["exceptions"].split(),values,strict=True)) for values in issues))
    plans = {}
    for kind,items in [("master",quarters()),("issuer",{Target("issuer",r["cik"]) for r in universe}),
                       ("segment",registered),("document",nt_docs|annual_docs)]:
        plan = sorted(set(items)-set(selected))
        write_csv(out,kind+"_requests",(x.record() for x in plan),["kind","key","url","max_bytes"])
        plans[kind] = dict(count=len(plan),sha256=fingerprint(plan))
    selection = folder/"selection.csv"
    summary = dict(status="STAGED_FOR_REVIEW" if selected else "BLOCKED_NO_VALID_SEC_SOURCES",
                   filings=filings_n,names=len(issuer_names),universe=len(universe),exceptions=len(issues),
                   quarters_present=sum(x["status"] in ("parsed","review") for x in quarter_log),
                   quarters_expected=len(quarter_log),history_complete_ciks=complete_n,documents_matched=matched,
                   network_requests=0,requests=plans,accepted_objects=len(selected),
                   decisions_sha256=digest(selection.read_bytes()) if selection.exists() else "",
                   evidence_sha256=digest(encoded(sorted((x.url,h) for x,h in selected.items()))),
                   issuer_identity_verified=False,coverage_verified=False)
    (out/"summary.json").write_bytes(encoded(summary))
    return summary
