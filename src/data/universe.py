"""Independent EDGAR annual notice census. No joins to vendor records or predictions."""
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import json
from pathlib import Path
import re
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from src.data.evidence import FORMS, HEX
from src.data.linkage import ANNUALS, NOTICES, TRANSITIONS, chronology
from src.data.sec_stage import NOTICE, master_rows, parse_document, write_csv
from src.data.sec_transport import Target, digest, encoded, fingerprint, quarters, supporting_quarters
from src.utils.core import ROOT, AUDIT, require, save, digest as filehash

NY = ZoneInfo("America/New_York")
REPORTS = ANNUALS | {"10KT405/A","10KSB40/A"}
RELEVANT = REPORTS | NOTICES
FIELDS = {
    "events":"cik accession form filed period accepted_raw accepted_utc document_sha256 "
             "index_count submissions_count history_complete duplicate_period duplicate_accession "
             "notice_amendments annual_amendments transitions original_count original_accession "
             "original_form original_filed original_accepted_utc original_document_sha256 "
             "candidate_resolution_days index_confirmed status flags",
    "notice_sources":"cik accession form filed period origin source_sha256 index_sha256 accepted_raw name",
    "annual_candidates":"cik notice_accession period accession form filed accepted_raw source_sha256 document_sha256 role",
    "annual_index":"cik accession form filed path source_sha256 source_url",
    "extracted_forms":"cik accession form filed period source_sha256 accepted_raw primary_document encoding "
                      "text_start_byte text_end_byte text_sha256 section_status part_iii_start part_iii_end "
                      "part_iii_visible candidate_narrative prompt_removed part_ii_box part_ii_evidence "
                      "part_iv_2 part_iv_2_evidence part_iv_3 part_iv_3_evidence transition_box visible_text",
    "quarters":"key role status nt_count annual_count source_sha256 issues",
    "exceptions":"kind reference reason source_sha256",
    "support_requests":"kind key url max_bytes",
}
MARK = r"(?:\[\s*(?:x|✓|✔)?\s*\]|/ *x? */|☑|☒|☐|□|✓|✔)"
PART2 = re.compile(r"\bpart\s+(?:ii|2)\b[\s:.\-–—]*rules?\s+12b\s*-\s*25",re.I)
PART3 = re.compile(r"\bpart\s+(?:iii|3)\b[\s:.\-–—]*narrative\b[\s:.\-–—]*",re.I)
PART4 = re.compile(r"\bpart\s+(?:iv|4)\b[\s:.\-–—]*other\s+information\b",re.I)
QUESTION = re.compile(r"\b(?:have\s+all\s+other\s+periodic|is\s+it\s+anticipated\s+that)\b",re.I)
PROMPT = re.compile(r"^state\s+below\s+in\s+reasonable\s+detail\b.{0,700}?\bprescribed\s+time\s+period\s*[.:]?\s*",re.I)


def table(folder,name):
    with (folder/f"{name}.csv").open(encoding="utf-8-sig",newline="") as f:
        yield from csv.DictReader(f)


def write(out,stem,rows,schema=None):
    write_csv(out,stem,rows,FIELDS[schema or stem].split())


def visible(raw):
    try:
        markup,codec = raw.decode("utf-8"),"utf-8"
    except UnicodeError:
        markup,codec = raw.decode("cp1252",errors="replace"),"cp1252"
    soup = BeautifulSoup(markup,"html.parser")
    for node in soup.select("script,style,noscript,head"):
        node.decompose()
    for box in soup.select("input"):
        box.replace_with(("☒" if box.has_attr("checked") else "☐") if
                         box.get("type","").lower()=="checkbox" else " ")
    return " ".join(soup.stripped_strings).replace("\xa0"," ").strip(),codec


def mark(value):
    s = re.sub(r"\s","",value).lower()
    return "unchecked" if s in {"[]","//","☐","□"} else "checked"


def yes_no(section):
    """Accept two explicit opposing marks only. Unreadable or single glyphs remain unknown."""
    options=[]
    for pattern in (rf"\byes\b\s*({MARK})\s*\bno\b\s*({MARK})",
                    rf"({MARK})\s*\byes\b\s*({MARK})\s*\bno\b"):
        options.extend(re.finditer(pattern,section,re.I))
    if len(options)!=1:
        return "unknown",""
    pair=options[0]
    y,n=map(mark,pair.groups())
    return ("ambiguous" if y==n else ("yes" if y=="checked" else "no")),pair[0]


def sections(text):
    result=dict(section_status="missing_or_ambiguous",part_ii_box="unknown",part_iv_2="unknown",
                part_iv_3="unknown",transition_box="unknown")
    starts=list(PART3.finditer(text))
    ends=list(PART4.finditer(text))
    if len(starts)!=1 or len(ends)!=1 or starts[0].end()>=ends[0].start():
        return result
    left,right=starts[0].end(),ends[0].start()
    body=text[left:right]
    filtered,n=PROMPT.subn("",body,count=1)
    result.update(part_iii_start=left,part_iii_end=right,part_iii_visible=body,
                  candidate_narrative=filtered.strip(),prompt_removed=n,
                  section_status="candidate" if filtered.strip() else "empty")
    section2=list(PART2.finditer(text,0,starts[0].start()))
    if len(section2)==1:
        head=text[:section2[0].start()]
        trans=re.findall(rf"({MARK})\s*(?:for\s+the\s+)?transition\s+period\b",head,re.I)
        if len(trans)==1:
            result["transition_box"]=mark(trans[0])
        content=text[section2[0].end():starts[0].start()]
        checks=list(re.finditer(MARK,content,re.I))
        if len(checks)==1:
            check=checks[0]
            result["part_ii_box"]=mark(check[0])
            result["part_ii_evidence"]=content[max(0,check.start()-55):check.end()+55]
        elif checks:
            result["part_ii_box"]="ambiguous"
            result["part_ii_evidence"]=content
    tail=text[ends[0].end():]
    qs=list(QUESTION.finditer(tail))
    if len(qs)==2 and qs[0][0].lower().startswith("have") and qs[1][0].lower().startswith("is"):
        for i,block in ((2,tail[qs[0].start():qs[1].start()]),(3,tail[qs[1].start():])):
            result[f"part_iv_{i}"],result[f"part_iv_{i}_evidence"]=yes_no(block)
    return result


def extract(target,raw):
    header=parse_document(target,raw)
    require(header["form"] in NOTICES,"Expected NT 10-K family")
    first=raw.index(b"<DOCUMENT>")+len(b"<DOCUMENT>")
    stop=raw.index(b"</DOCUMENT>",first)
    start=raw.index(b"<TEXT>",first,stop)+6
    end=raw.index(b"</TEXT>",start,stop)
    payload=raw[start:end]
    text,codec=visible(payload)
    text=" ".join(text.split())
    return dict(**header,source_sha256=digest(raw),text_start_byte=start,text_end_byte=end,
                text_sha256=digest(payload),encoding=codec,visible_text=text,**sections(text))


def key(row):
    return row["cik"],row["accession"]


def clock(row):
    if not row:
        return None
    return chronology(SimpleNamespace(filed=row["filed"],accepted_raw=row["accepted_raw"]))


def header_time_agrees(row):
    if not row or not row.get("document_accepted_raw") or not clock(row):
        return False
    return clock(row).astimezone(NY).strftime("%Y%m%d%H%M%S")==row["document_accepted_raw"]


def role(form):
    if form in FORMS:
        return "original"
    if form.startswith("NT "):
        return "notice_amendment"
    if form in TRANSITIONS or form.startswith(("10-KT","10KT")):
        return "transition"
    return "annual_amendment"


def reconcile(index,filings,documents,extracts):
    """One candidate per issuer and accession. Preserve source multiplicity separately."""
    notices=defaultdict(lambda:defaultdict(list))
    by_period=defaultdict(list)
    annual_index=defaultdict(list)
    accession_issuers=defaultdict(set)
    unperioded=defaultdict(list)
    for origin,rows in (("index",index),("submissions",filings),("document",documents)):
        for row in rows:
            pair=key(row)
            accession_issuers[pair[1]].add(pair[0])
            if row["form"]==NOTICE:
                notices[pair][origin].append(row)
            if origin=="index" and row["form"] in REPORTS:
                annual_index[pair].append(row)
            if origin=="submissions":
                if row["period"]:
                    by_period[(row["cik"],row["period"])].append(row)
                elif row["form"] in RELEVANT:
                    unperioded[row["cik"]].append(row)
    events,sources,support,candidates=[],[],[],[]
    for (issuer,accession),parts in sorted(notices.items()):
        dates={r["filed"] for rows in parts.values() for r in rows}
        for origin,rows in parts.items():
            for row in rows:
                record=dict(row,origin=origin)
                if 2000<=int(row["filed"][:4])<=2024:
                    sources.append(record)
                else:
                    support.append(record)
        if not any(2000<=int(d[:4])<=2024 for d in dates):
            continue
        ix,meta,doc=parts["index"],parts["submissions"],parts["document"]
        nt=meta[0] if len(meta)==1 else {}
        period=nt.get("period","")
        filed=nt.get("filed",min(dates))
        flags=[]
        def flag(condition,code):
            if condition:
                flags.append(code)
        duplicate=max(map(len,(ix,meta,doc)))>1 or len(accession_issuers[accession])!=1
        flag(duplicate,"duplicate_accession")
        flag(len(ix)!=1,"missing_or_multiple_notice_index")
        flag(len(meta)!=1,"missing_or_multiple_notice_metadata")
        flag(len(dates)!=1,"notice_date_conflict")
        flag(not period,"missing_period")
        flag(period>filed,"period_after_notice")
        history=nt.get("history_complete")=="True"
        flag(not history,"incomplete_history")
        flag(len(doc)!=1 or nt.get("document_status")!="matched","notice_document_unconfirmed")
        nt_at=clock(nt)
        flag(not nt_at,"notice_clock_unknown")
        flag(nt and not header_time_agrees(nt),"notice_header_clock_unconfirmed")
        flags_doc=extracts.get((issuer,accession),{})
        flag(flags_doc.get("transition_box")=="checked","notice_transition_box")
        flag(any(x["filed"]>=period and x["accession"]!=accession for x in unperioded[issuer]),
             "unallocated_filing_without_period")
        group=by_period[(issuer,period)] if period else []
        originals=[r for r in group if r["form"] in FORMS]
        others=[r for r in group if r["form"]!=NOTICE]
        counts=Counter(role(r["form"]) for r in others)
        repeat=sum(x["form"]==NOTICE for x in group)>1
        flag(repeat,"duplicate_period")
        flag(counts["transition"],"transition_review")
        flag(counts["notice_amendment"],"revised_notice")
        flag(not originals,"no_original_observed")
        flag(len(originals)>1,"multiple_originals")
        for r in others:
            candidates.append(dict(r,notice_accession=accession,role=role(r["form"])))
        annual=originals[0] if len(originals)==1 else {}
        annual_at=clock(annual)
        aligned=False
        if annual:
            annual_ix=annual_index[key(annual)]
            aligned=len(annual_ix)==1 and all(annual_ix[0][k]==annual[k] for k in ("filed","form"))
            flag(not aligned,"annual_index_unconfirmed")
            flag(annual["accession"]==accession or len(accession_issuers[annual["accession"]])!=1,
                 "annual_accession_conflict")
            flag(annual["filed"]<filed,"annual_before_notice")
            flag(not annual_at,"annual_clock_unknown")
            flag(annual_at and nt_at and annual_at<=nt_at,"acceptance_order_conflict")
            flag(annual.get("document_status")!="matched","annual_document_unconfirmed")
            flag(not header_time_agrees(annual),"annual_header_clock_unconfirmed")
        status="source_consistent_candidate" if not flags else ("unresolved" if not originals else "review")
        days=(date.fromisoformat(annual["filed"])-date.fromisoformat(filed)).days if not flags else ""
        events.append(dict(cik=issuer,accession=accession,form=NOTICE,filed=filed if len(dates)==1 else "",
            period=period,accepted_raw=nt.get("accepted_raw",""),accepted_utc=nt_at.isoformat() if nt_at else "",
            document_sha256=nt.get("document_sha256",""),index_count=len(ix),submissions_count=len(meta),
            history_complete=history,duplicate_period=repeat,duplicate_accession=duplicate,
            notice_amendments=counts["notice_amendment"],annual_amendments=counts["annual_amendment"],
            transitions=counts["transition"],original_count=len(originals),original_accession=annual.get("accession",""),
            original_form=annual.get("form",""),original_filed=annual.get("filed",""),
            original_accepted_utc=annual_at.isoformat() if annual_at else "",
            original_document_sha256=annual.get("document_sha256",""),index_confirmed=aligned,
            candidate_resolution_days=days,status=status,flags="|".join(flags)))
    return events,sources,support,candidates


def run(staged=AUDIT/"sec",folder=ROOT/"data/external/sec",out=AUDIT/"universe"):
    """Use the selected SEC stage snapshot only. Never inspect a partially downloaded source."""
    out.mkdir(parents=True,exist_ok=True)
    published=json.loads((staged/"summary.json").read_text(encoding="utf8"))
    selected={}
    for rec in table(staged,"sources"):
        if rec["selected"]=="True" and rec["kind"] in ("master","support","document"):
            target=Target(rec["kind"],rec["key"])
            require(HEX.fullmatch(rec["sha256"]) and rec["url"]==target.url,"Invalid stage source")
            require(selected.get(target,rec["sha256"])==rec["sha256"],"Multiple selected sources")
            selected[target]=rec["sha256"]
    def load(item):
        value=(folder/"objects"/selected[item]).read_bytes()
        require(digest(value)==selected[item],"Changed SEC original")
        return value
    index,coverage,issues=[],[],[]
    for target in quarters()+supporting_quarters():
        sha=selected.get(target,"")
        state="missing"
        before=len(issues)
        rows=[]
        if sha:
            raw=load(target)
            try:
                rows=list(master_rows(target,raw,sha,issues,forms=RELEVANT))
                state="review" if len(issues)>before else "parsed"
            except ValueError as exc:
                issues.append(("index",target.key,str(exc),sha))
                state="invalid"
            del raw
            index.extend(rows)
        coverage.append(dict(key=target.key,role="study" if target.kind=="master" else
                             ("lookback" if target.key[:4]<"2000" else "followup"),status=state,
                             nt_count=sum(x["form"]==NOTICE for x in rows),
                             annual_count=sum(x["form"] in REPORTS for x in rows),source_sha256=sha,
                             issues=len(issues)-before))
    observed=sum(r["nt_count"] for r in coverage if r["role"]=="study")
    require(observed==published["universe"],"Independent annual notice index counts disagree with stage")
    filings=[r for r in table(staged,"filings") if r["form"] in RELEVANT]
    documents=[r for r in table(staged,"documents") if r["form"] in NOTICES]
    extracts={}
    for row in documents:
        target=Target("document","/".join(key(row)))
        require(selected.get(target)==row["source_sha256"],"Selected document missing")
        raw=load(target)
        try:
            evidence=extract(target,raw)
            if evidence["section_status"]!="candidate":
                issues.append(("form",target.key,evidence["section_status"],row["source_sha256"]))
            extracts[key(row)]=evidence
        except (ValueError,TypeError,IndexError,AssertionError) as exc:
            issues.append(("form",target.key,str(exc),row["source_sha256"]))
    events,sources,support,candidates=reconcile(index,filings,documents,extracts)
    require(len(events)==len(set(map(key,events))),"Duplicated independent event")
    issuers={r["cik"] for r in events}
    unresolved=[x for x in events if x["status"]!="source_consistent_candidate"]
    plan=[x for x in supporting_quarters() if x not in selected]
    for stem,rows in (("events",events),("quarters",coverage),("extracted_forms",extracts.values()),
                      ("notice_sources",sources),("annual_candidates",candidates),
                      ("support_requests",(r.record() for r in plan)),
                      ("annual_index",(r for r in index if r["form"] in REPORTS and r["cik"] in issuers)),
                      ("exceptions",(dict(zip(FIELDS["exceptions"].split(),r,strict=True)) for r in issues))):
        write(out,stem,rows)
    write(out,"support_notices",support,"notice_sources")
    write(out,"unresolved",unresolved,"events")
    counts=dict(Counter(x["status"] for x in events))
    summary=dict(status="CANDIDATES_FOR_REVIEW" if events else "BLOCKED_NO_STUDY_NOTICES",
                 notices=len(events),index_notices=observed,issuers=len(issuers),unresolved=len(unresolved),
                 source_consistent_candidates=counts.get("source_consistent_candidate",0),statuses=counts,
                 study_quarters=sum(x["role"]=="study" and x["status"] in ("parsed","review") for x in coverage),
                 supporting_quarters=sum(x["role"]!="study" and x["status"] in ("parsed","review") for x in coverage),
                 supporting_index_notices=sum(x["nt_count"] for x in coverage if x["role"]!="study"),
                 support_requests=len(plan),support_plan_sha256=fingerprint(plan),issues=len(issues),
                 part_iii_candidates=sum(x["section_status"]=="candidate" and x["form"]==NOTICE and
                                         "2000"<=x["filed"][:4]<="2024" for x in extracts.values()),
                 phase_evidence_sha256=published["evidence_sha256"],
                 source_tables={f:filehash(staged/f) for f in ["filings.csv","sources.csv","documents.csv","summary.json"]},
                 network_requests=0,verified_links=0,coverage_verified=False)
    save(summary,out/"summary.json")
    return summary
