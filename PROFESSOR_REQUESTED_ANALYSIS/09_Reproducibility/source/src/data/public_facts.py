"""Offline SEC Companyfacts candidate extraction. Nothing here is a verified control."""
from collections import Counter, defaultdict
import csv
from datetime import date
import json
import math
import re
from zipfile import ZipFile, BadZipFile

import pandas as pd

from src.utils.core import digest, require, save

# Alternative tags are hypotheses, never summed. Different values cause abstention.
TAGS = {
    "assets": ["Assets"],
    "liabilities": ["Liabilities"],
    "equity": ["StockholdersEquity"],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue"],
    "cash_sti": ["CashCashEquivalentsAndShortTermInvestments"],
    "current_debt": ["DebtCurrent"],
    "long_debt": ["LongTermDebtNoncurrent"],
    "sales": ["RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "Revenues"],
    "net_income": ["NetIncomeLoss"],
    "operating_income": ["OperatingIncomeLoss"],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "rd": ["ResearchAndDevelopmentExpense"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "retained_earnings": ["RetainedEarningsAccumulatedDeficit"],
}
FLOW = {"sales","net_income","operating_income","operating_cash_flow","rd","capex"}
FORMS = {"10-K","10-K405","10KSB","10KSB40"}
ANNUAL = FORMS | {f+"/A" for f in FORMS}
HEADER = ("cik notice_accession notice_filed notice_period notice_accepted_raw field status period_end start "
          "taxonomy tag unit value original_accession original_filed original_tag original_value "
          "selected_accession selected_form selected_filed selected_accepted_raw versions change "
          "prior_sales_accession prior_sales_end prior_sales_value annual_sales_growth member_sha256").split()


def day(text):
    if isinstance(text,str) and re.fullmatch(r"\d{4}-\d\d-\d\d", text):
        return date.fromisoformat(text)
    raise ValueError("Date is not ISO YYYY-MM-DD")


def cik(text):
    value = str(text)
    require(re.fullmatch("[0-9]{1,10}",value) and int(value)>0,"Invalid issuer")
    return value.zfill(10)


def indexed_notices(file):
    pool = defaultdict(list)
    seen = set()
    with file.open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            if row["form"].strip().upper() != "NT 10-K" or not 2000 <= day(row["filed"]).year <= 2024:
                continue
            key = cik(row["cik"]),row["accession"]
            require(re.fullmatch(r"\d{10}-\d\d-\d{6}",key[1]) and key not in seen,
                    "Invalid or duplicate NT index key")
            seen.add(key)
            pool[key[0]].append(row)
    return pool


def histories(file, pool):
    out = defaultdict(dict)
    if file.exists():
        with file.open(encoding="utf-8-sig",newline="") as stream:
            for row in csv.DictReader(stream):
                if row["form"] not in ANNUAL | {"NT 10-K"} or cik(row["cik"]) not in pool:
                    continue
                by_issuer=out[cik(row["cik"])]
                key=row["accession"]
                by_issuer[key] = row if key not in by_issuer else {"ambiguous":True}
    return out


def annual_releases(blob, metadata, counts):
    """Separate financial context end from publication date and submission identity."""
    releases = {}
    us = blob.get("facts",{}).get("us-gaap",{})
    for field,tags in TAGS.items():
        for tag in tags:
            for unit, facts in us.get(tag,{}).get("units",{}).items():
                for fact in facts:
                    form = fact.get("form","")
                    if form not in ANNUAL or fact.get("fp") != "FY":
                        continue
                    if unit!="USD":
                        counts["non_usd"]+=1
                        continue
                    accession = fact.get("accn","")
                    value = fact.get("val")
                    try:
                        filed, end = day(fact.get("filed")),day(fact.get("end"))
                        start = fact.get("start","")
                        if (field in FLOW and not 335 <= (end-day(start)).days+1 <= 395) or (field not in FLOW and start):
                            counts["wrong_context"]+=1
                            continue
                    except (ValueError,TypeError):
                        counts["bad_date"]+=1
                        continue
                    if (not re.fullmatch(r"\d{10}-\d\d-\d{6}",accession) or type(value) not in (int,float)
                            or not math.isfinite(value) or end>=filed):
                        counts["invalid_fact"]+=1
                        continue
                    header = metadata.get(accession,{})
                    if header and (header.get("form")!=form or header.get("filed")!=fact["filed"]):
                        counts["header_conflict"]+=1
                        continue
                    record = releases.setdefault(accession,dict(filed=filed,form=form,acc=accession,
                        accepted=header.get("accepted_raw",""),period=header.get("period",""),facts=defaultdict(list)))
                    require(record["filed"]==filed and record["form"]==form,"Conflicting accession")
                    record["facts"][end,field].append((tag,start,value))
    for record in releases.values():
        # Never use the Companyfacts fy field alone to date comparative facts.
        ends = {end for end,field in record["facts"] if field in FLOW or field=="assets"}
        record["end"] = day(record["period"]) if record["period"] else max(ends,default=None)
    return sorted(releases.values(),key=lambda x:(x["filed"],x["acc"]))


def fact_value(record, end, field):
    block = record["facts"].get((end,field),[])
    if not block:
        return "missing_in_release", ("","","")
    if len({(start,value) for tag,start,value in block}) != 1:
        return "conflicting_contexts", ("","","")
    name,start,value = block[0]
    if value<0 and field not in {"net_income","equity","retained_earnings","operating_income","operating_cash_flow","sales"}:
        return "negative_unsigned", (name,start,"")
    return "candidate", block[0]


def match(notice, meta, releases):
    cutoff = day(notice["filed"])
    header = meta.get(notice["accession"],{})
    if header and (header.get("form")!="NT 10-K" or header.get("filed")!=notice["filed"]):
        return "notice_header_conflict", []
    target = day(header["period"]) if header.get("period") else None
    if target and target>cutoff:
        return "invalid_notice_period", []
    known = [r for r in releases if r["filed"]<cutoff]
    originals = [r for r in known if r["form"] in FORMS and r["end"] and r["end"]<(target or cutoff)]
    if not originals:
        return "no_prior_annual_candidate", []
    end = max(r["end"] for r in originals)
    base = [r for r in originals if r["end"]==end]
    if len(base)!=1:
        return "ambiguous_original", []
    original = base[0]
    # Earlier releases only. No cross-accession backfill for a missing current field.
    current = [r for r in known if r["end"]==end and r["filed"]>=original["filed"]]
    latest = current[-1]
    if len(current)>1 and current[-2]["filed"]==latest["filed"]:
        return "same_day_versions", []
    output = []
    for field in TAGS:
        status,(tag,start,value) = fact_value(latest,end,field)
        old_state,(old_tag,_,old) = fact_value(original,end,field)
        change = ("original" if len(current)==1 else "unresolved")
        if len(current)>1 and status==old_state=="candidate" and tag==old_tag:
            change = "changed_value" if value!=old else "same_value"
        out = dict(cik=cik(notice["cik"]),notice_accession=notice["accession"],notice_filed=cutoff,
            notice_period=target or "",notice_accepted_raw=header.get("accepted_raw",""), field=field,
            status=status,period_end=end,start=start,taxonomy="us-gaap",tag=tag,unit="USD",value=value,
            original_accession=original["acc"],original_filed=original["filed"],original_tag=old_tag,
            original_value=old,selected_accession=latest["acc"],selected_form=latest["form"],
            selected_filed=latest["filed"],selected_accepted_raw=latest["accepted"],
            versions=len(current),change=change)
        if field=="sales" and status=="candidate":
            prior_end=date.fromordinal(day(start).toordinal()-1)
            # Only a contiguous comparative year in this same public version.
            old_state,(prev_tag,_,sales) = fact_value(latest,prior_end,"sales")
            if old_state=="candidate" and prev_tag==tag and sales>0:
                out.update(prior_sales_accession=latest["acc"],prior_sales_end=prior_end,
                           prior_sales_value=sales,annual_sales_growth=value/sales-1)
        output.append(out)
    reason = "prior_fiscal_year" if target and latest["period"] and original["period"] else "period_requires_review"
    return reason, output


def run(folder, sec, detail, dest, audit):
    archive = folder/"companyfacts.zip"
    stamp = folder/"companyfacts.json"
    pool = indexed_notices(sec/"universe.csv")
    state = dict(status="BLOCKED_DATA_REQUIRED",issuer_count=len(pool),
        indexed_notices=sum(map(len,pool.values())),index_sha256=digest(sec/"universe.csv"),
        strict_controls=[],matched_notices=0,reviewed=0,reasons=[])
    if not pool:
        state["reasons"].append("No indexed candidate issuers")
    if not archive.exists() or not stamp.exists():
        state["reasons"].append("No complete Companyfacts archive and checksum pair")
    counts,events,coverage=Counter(),Counter(),Counter()
    detail.parent.mkdir(parents=True,exist_ok=True)
    stage=detail.with_suffix(".tmp")
    with stage.open("w",encoding="utf8",newline="") as output:
        writer=csv.DictWriter(output,fieldnames=HEADER,lineterminator="\n")
        writer.writeheader()
        if not state["reasons"]:
            sha = digest(archive)
            require(sha==json.loads(stamp.read_text(encoding="utf-8-sig"))["sha256"], "Bulk archive checksum mismatch")
            state["archive_sha256"]=sha
            if (sec/"filings.csv").exists():
                state["metadata_sha256"]=digest(sec/"filings.csv")
            history=histories(sec/"filings.csv",pool)
            with ZipFile(archive) as z:
                names=Counter(z.namelist())
                for firm,notices in pool.items():
                    name="CIK"+firm+".json"
                    if names[name]!=1:
                        events["missing_or_duplicate_member"]+=len(notices)
                        continue
                    if z.getinfo(name).file_size>128*1024**2:
                        events["oversized_member_review"]+=len(notices)
                        continue
                    try:
                        raw=z.read(name)
                        import hashlib
                        fingerprint=hashlib.sha256(raw).hexdigest()
                        blob=json.loads(raw)
                        require(cik(blob["cik"])==firm,"Member issuer mismatch")
                        releases=annual_releases(blob,history[firm],counts)
                        del blob,raw
                        batch=[match(n,history[firm],releases) for n in notices]
                    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,BadZipFile) as exc:
                        events["issuer_review_"+type(exc).__name__]+=len(notices)
                        continue
                    for reason,rows in batch:
                        events[reason]+=1
                        state["matched_notices"]+=int(any(r["status"]=="candidate" for r in rows))
                        for row in rows:
                            coverage[row["field"],row["status"]]+=1
                            if "annual_sales_growth" in row:
                                coverage["annual_sales_growth","candidate"]+=1
                            writer.writerow(dict(row,member_sha256=fingerprint))
            require(sum(events.values())==state["indexed_notices"],"Unexplained index loss")
            state["status"]="CANDIDATES_ONLY" if state["matched_notices"] else "NO_USABLE_CANDIDATES"
            state["reasons"].append("Public timestamps, contexts, amendments, identity and completeness require review")
        elif pool:
            events["unavailable_archive"]=state["indexed_notices"]
    stage.replace(detail)
    state.update(notice_statuses=dict(events), rejected_fact_counts=dict(counts),detail_sha256=digest(detail))
    save(pd.DataFrame([dict(field=k,tags="|".join(tags),context="annual flow" if k in FLOW else "closing balance",
        candidate=coverage[k,"candidate"],conflict=coverage[k,"conflicting_contexts"],
        missing=coverage[k,"missing_in_release"],invalid=coverage[k,"negative_unsigned"])
        for k,tags in TAGS.items()]),dest/"coverage.csv")
    state["growth_candidates"]=coverage["annual_sales_growth","candidate"]
    save(state,audit/"summary.json")
    return state