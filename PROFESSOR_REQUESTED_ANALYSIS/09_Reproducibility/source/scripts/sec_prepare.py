"""Optional one-issuer SEC submissions staging. No network activity without explicit consent."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import build_opener

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.data.sec_transport import API, Target, acquire, execute, fingerprint

FOLDER = ROOT / "data/external/sec"
FIELDS = {
    "accessionNumber": "accession", "filingDate": "filed", "reportDate": "period",
    "form": "form", "acceptanceDateTime": "accepted_raw", "primaryDocument": "primary_document",
}



def canonical_cik(value):
    key = str(value).strip()
    if not re.fullmatch(r"[0-9]{1,10}", key) or int(key) == 0:
        raise ValueError("Expected a nonzero issuer CIK of at most ten digits")
    return key.zfill(10)


def fetch(cik, approved, agent):
    """Route the historical single-issuer opt-in through the shared evidence and rate controls."""
    entry = Target("issuer",canonical_cik(cik))
    results = execute(FOLDER,[entry],approved=approved,approved_hash=fingerprint([entry]),
                      maximum=1,agent=agent,opener_factory=build_opener)
    return (FOLDER / "objects" / results[entry]).read_bytes()


def date_field(value, optional=False):
    if optional and value in (None, ""):
        return ""
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        raise ValueError("Invalid SEC date")
    return date.fromisoformat(value).isoformat()


def parse_filing_block(block, cik):
    """Preserve all forms and missing periods in staging, separate from analytical samples."""
    cik = canonical_cik(cik)
    required = ["accessionNumber", "filingDate", "reportDate", "form"]
    if not isinstance(block, dict) or not set(required).issubset(block):
        raise ValueError("Missing SEC submission fields")
    cols = {k:v for k,v in block.items() if k in FIELDS}
    if any(not isinstance(v,list) for v in cols.values()) or len({len(x) for x in cols.values()}) != 1:
        raise ValueError("Unequal or invalid SEC column arrays")
    records = []
    for i, accession in enumerate(cols["accessionNumber"]):
        if not isinstance(accession, str) or not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession):
            raise ValueError("Missing or malformed accession")
        row = {FIELDS[k]:v[i] for k,v in cols.items()}
        row.update(cik=cik, filed=date_field(row["filed"]), period=date_field(row["period"], optional=True))
        if not isinstance(row["form"],str) or not row["form"].strip():
            raise ValueError("Missing SEC form type")
        row["form"] = " ".join(row["form"].split()).upper()
        for field in ("accepted_raw","primary_document"):
            if row.get(field) is not None and not isinstance(row[field],str):
                raise ValueError("Invalid filing metadata")
        records.append(row)
    return pd.DataFrame(records, columns=["cik", *FIELDS.values()])


def prepare(body, expected_cik, older=()):
    data = json.loads(body)
    cik = canonical_cik(data["cik"])
    if cik != canonical_cik(expected_cik):
        raise ValueError("SEC response CIK disagrees with requested CIK")
    filings = data["filings"]
    frames = [parse_filing_block(filings["recent"], cik)]
    segments = pd.DataFrame(filings.get("files",[]),columns=["name","filingCount","filingFrom","filingTo"])
    if segments.name.isna().any() or segments.name.duplicated().any():
        raise ValueError("Ambiguous historical segment names")
    known = set(segments.name)
    supplied = {}
    for path in older:
        if path.name not in known or path.name in supplied:
            raise ValueError("Historical file must match a unique listed segment")
        segment = path.read_bytes()
        frame = parse_filing_block(json.loads(segment), cik)
        row = segments[segments.name.eq(path.name)].iloc[0]
        if len(frame) != int(row.filingCount) or not frame.filed.between(
                date_field(row.filingFrom), date_field(row.filingTo)).all():
            raise ValueError("Historical file count or filing date outside index")
        supplied[path.name] = sha256(segment).hexdigest()
        frames.append(frame)
    segments["provided_sha256"] = segments.name.map(supplied)
    segments["still_needed"] = segments.provided_sha256.isna()
    rows = pd.concat(frames, ignore_index=True)
    if rows.accession.duplicated().any():
        raise ValueError("Multiple rows with the same accession. Review source versions.")
    return rows, segments


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cik", type=canonical_cik, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--input", type=Path, help="Local SEC issuer submissions JSON")
    mode.add_argument("--fetch-one", action="store_true", help="One SEC request, requires --approve-download")
    parser.add_argument("--approve-download", action="store_true")
    parser.add_argument("--older", action="append", type=Path, default=[], help="Local named history file from issuer index")
    args = parser.parse_args(argv)
    if not args.fetch_one and not args.input:
        if args.older or args.approve_download:
            parser.error("Specify the issuer index using --input or --fetch-one")
        print("Offline preview only. Required issuer index", API + f"CIK{args.cik}.json")
        return
    if args.fetch_one:
        body = fetch(args.cik, args.approve_download, os.environ.get("NT10K_SEC_USER_AGENT",""))
    else:
        sha = acquire(FOLDER,Target("issuer",args.cik),local=args.input)
        body = (FOLDER / "objects" / sha).read_bytes()
    records, gaps = prepare(body,args.cik,args.older)
    for path in args.older:
        segment = Target("segment",path.name)
        if segment.key[3:13] != args.cik:
            raise ValueError("Historical segment belongs to another issuer")
        acquire(FOLDER,segment,local=path)
    index_hash = sha256(body).hexdigest()
    fingerprint = sha256((index_hash + "".join(gaps.provided_sha256.dropna())).encode()).hexdigest()
    folder = ROOT / "data/external/sec" / f"CIK{args.cik}" / fingerprint
    folder.mkdir(parents=True,exist_ok=True)
    if args.fetch_one:
        source = folder / f"CIK{args.cik}.json"
        if not source.exists():
            source.write_bytes(body)
    records.to_csv(folder / "filings.csv", index=False)
    gaps.to_csv(folder / "older_files.csv", index=False)
    metadata = dict(cik=args.cik, index_sha256=index_hash, filings=len(records),
                    still_needed=int(gaps.still_needed.sum()), missing_periods=int(records.period.eq("").sum()),
                    origin=API+f"CIK{args.cik}.json" if args.fetch_one else args.input.name,
                    prepared_utc=datetime.now(timezone.utc).isoformat(), verified_link=False,
                    issuer_history_complete=False)
    (folder/"provenance.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf8")
    print("Staged public submissions for review at",folder)


if __name__ == "__main__":
    main()
