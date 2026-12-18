"""EDGAR request allowlist, plan digests and content-addressed evidence receipts."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from http.client import IncompleteRead
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import uuid4

API = "https://data.sec.gov/submissions/"
ARCHIVE = "https://www.sec.gov/Archives/edgar/"
ACCESSION = r"[0-9]{10}-[0-9]{2}-[0-9]{6}"
SEGMENT = r"CIK([0-9]{10})-submissions-[0-9]{3,6}\.json"
QUARTER = r"(20(?:0[0-9]|1[0-9]|2[0-4]))Q([1-4])"
SUPPORT = r"(?:199[5-9]|202[56])Q[1-4]"
SIZES_MIB = {"support":256, "master":256, "issuer":64, "segment":64, "document":128}
LIMIT = 100


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, indent=2) + "\n").encode()


def cik(value):
    value = str(value).strip()
    if not re.fullmatch("[0-9]{1,10}", value) or int(value) < 1:
        raise ValueError("Invalid CIK")
    return value.zfill(10)


@dataclass(frozen=True, order=True)
class Target:
    kind: str
    key: str

    def __post_init__(self):
        if not isinstance(self.key, str):
            raise ValueError("Request keys must be strings")
        if self.kind == "master" and re.fullmatch(QUARTER, self.key):
            return
        if self.kind == "support" and re.fullmatch(SUPPORT, self.key):
            return
        if self.kind == "issuer":
            object.__setattr__(self, "key", cik(self.key))
            return
        if self.kind == "segment" and (match := re.fullmatch(SEGMENT, self.key)):
            cik(match[1])
            return
        if self.kind == "document" and (match := re.fullmatch(r"([0-9]{1,10})/("+ACCESSION+")",self.key)):
            object.__setattr__(self, "key", f"{cik(match[1])}/{match[2]}")
            return
        raise ValueError("Unrecognized SEC request kind or key")

    @property
    def url(self):
        if self.kind == "issuer":
            return API + f"CIK{self.key}.json"
        if self.kind == "segment":
            return API + self.key
        if self.kind in ("master","support"):
            return ARCHIVE + f"full-index/{self.key[:4]}/QTR{self.key[-1]}/master.idx"
        issuer, accession = self.key.split("/")
        return ARCHIVE + f"data/{int(issuer)}/{accession}.txt"

    @property
    def max_bytes(self):
        # The public submissions record lists 254,086,356 bytes for one
        # pilot annual report. Restrict the enlarged cap to that one key.
        if self.kind=='document' and sha256(self.key.encode()).hexdigest()=='089a36abfedb27989e30d0f47d3bb7b1b031fc5ccbdf1b17291466b08bd6d6f2':
            return 256 * 1024 * 1024
        return SIZES_MIB[self.kind] * 1024 * 1024

    def record(self):
        return dict(kind=self.kind, key=self.key, url=self.url, max_bytes=self.max_bytes)


def quarters():
    return [Target("master",f"{y}Q{q}") for y in range(2000,2025) for q in range(1,5)]


def supporting_quarters():
    return [Target("support",f"{year}Q{q}") for year in (*range(1995,2000),2025,2026) for q in range(1,5)]


def read_plan(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not {"kind","key"}.issubset(rows.fieldnames or []):
            raise ValueError("Plan needs kind and key columns")
        result = []
        for row in rows:
            entry = Target(row["kind"],row["key"])
            if row.get("url") and entry.url != row["url"]:
                raise ValueError("Plan URL disagrees with SEC allowlist")
            result.append(entry)
    if len(set(result)) != len(result):
        raise ValueError("Duplicate requests in plan")
    return result


def fingerprint(plan):
    return digest(encoded([entry.record() for entry in plan]))


def preserve(path, data):
    """Create-only. Never replace a saved source, even after detected corruption."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as f:
            f.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError("Existing evidence fails integrity check")


def receipt(folder, fields):
    data = encoded(fields)
    preserve(folder / "receipts" / (digest(data)+".json"), data)


def catalog(folder):
    """Verify every receipt and local object. Do not choose between conflicting source versions."""
    versions, issues, audit, checked = {}, [], [], {}
    recorded,corrupt = set(),set()
    for path in sorted((folder / "receipts").glob("*.json")):
        target = None
        try:
            raw = path.read_bytes()
            if digest(raw) != path.stem:
                raise ValueError("Receipt checksum mismatch")
            rec = json.loads(raw)
            target = Target(rec["kind"],rec["key"])
            if target.url != rec["url"]:
                raise ValueError("Receipt URL mismatch")
            audit.append(dict(rec, receipt_sha256=path.stem))
            sha = rec.get("sha256","")
            if sha:
                if not re.fullmatch("[0-9a-f]{64}",sha):
                    raise ValueError("Malformed object digest")
                recorded.add(sha)
            if rec["status"] == "failed":
                issues.append(("retrieval",target.key,rec.get("reason","failed"),sha))
                continue
            if rec["status"] != "saved":
                continue
            if rec["method"] not in ("GET","local") or not sha:
                raise ValueError("Missing acquisition method or hash")
            obj = folder / "objects" / sha
            if sha not in checked:
                if obj.is_symlink() or not obj.is_file() or obj.stat().st_size > target.max_bytes:
                    raise ValueError("Source missing, linked or oversized")
                checked[sha] = digest(obj.read_bytes())
            if checked[sha] != sha or obj.stat().st_size != rec["bytes"]:
                raise ValueError("Source checksum or size mismatch")
            versions.setdefault(target,set()).add(sha)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            if target is not None:
                corrupt.add(target)
            issues.append(("receipt",path.name,str(exc),""))
    for path in sorted((folder / "objects").glob("*")):
        if path.name not in recorded:
            issues.append(("object",path.name,"No acquisition receipt",""))
    selected = {}
    decisions = folder / "selection.csv"
    if decisions.exists():
        try:
            with decisions.open(encoding="utf-8-sig", newline="") as f:
                for row in csv.DictReader(f):
                    item = Target(row["kind"],row["key"])
                    if item in selected or row["sha256"] not in versions.get(item,set()) or not row["reason"].strip():
                        raise ValueError("Invalid or duplicate source version decision")
                    selected[item] = row["sha256"]
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            selected.clear()
            issues.append(("selection",decisions.name,str(exc),""))
    for target, values in versions.items():
        if len(values) == 1:
            selected[target] = next(iter(values))
        elif target not in selected:
            issues.append(("versions",target.key,"Conflicting snapshots require selection.csv",""))
    for target in corrupt:
        selected.pop(target,None)
    return selected, issues, audit


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect from SEC")


def valid_agent(agent):
    return bool(isinstance(agent,str) and re.fullmatch(r"[!-~][ -~]{0,159} [!-~]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",agent)
                and agent.count("@")==1 and len(agent) <= 255)


def acquire(folder,target,*,local):
    """Offline import never uses a network client."""
    if not isinstance(local,Path):
        raise ValueError("Expected a local path")
    return _acquire(folder,target,local=local)


def _acquire(folder, target, *, local=None, opener=None, agent="", plan_hash="", attempt=1, batch_id=""):
    """Archive raw bytes, validate structure and record both accepted and failed acquisitions."""
    from src.data.sec_stage import validate_object
    is_get = local is None
    record = dict(**target.record(), initiated_utc=utc(), method="GET" if is_get else "local",
                  plan_sha256=plan_hash,attempt=attempt,batch_id=batch_id,status="failed",request_id=uuid4().hex)
    try:
        if is_get:
            if not valid_agent(agent) or opener is None or not plan_hash:
                raise ValueError("Live transport requires an approved batch")
            request = Request(target.url,headers={"User-Agent":agent,"Accept-Encoding":"identity"})
            with opener.open(request,timeout=60) as response:
                record.update(http_status=response.status, etag=response.headers.get("ETag",""),
                              last_modified=response.headers.get("Last-Modified",""))
                if response.status != 200 or response.geturl()!=target.url:
                    raise ValueError("Unexpected HTTP status or URL")
                body = response.read(target.max_bytes+1)
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length)!=len(body):
                    raise ValueError("Incomplete HTTP payload")
        else:
            with local.open("rb") as f:
                body = f.read(target.max_bytes+1)
        if not body or len(body)>target.max_bytes:
            raise ValueError("Empty or oversized source")
        sha = digest(body)
        record.update(sha256=sha, bytes=len(body))
        preserve(folder / "objects" / sha,body)
        validate_object(target,body)
        record["status"] = "saved"
        return sha
    except Exception as exc:
        if isinstance(exc,HTTPError):
            record.update(http_status=exc.code, retry_after=exc.headers.get("Retry-After","") if exc.headers else "")
            exc.close()
        record["reason"] = f"{type(exc).__name__}: {exc}" if isinstance(exc, ValueError) else type(exc).__name__
        raise
    finally:
        record["finished_utc"] = utc()
        receipt(folder,record)


def transient(error):
    """Conservative retry allowlist. Stop on access restrictions or an explicit wait instruction."""
    if isinstance(error, HTTPError):
        return error.code in (500,502,503,504) and not (error.headers and error.headers.get("Retry-After"))
    if isinstance(error, URLError):
        error = error.reason
    return isinstance(error,(TimeoutError,ConnectionResetError,ConnectionAbortedError,IncompleteRead))


def execute(folder, plan, *, approved, approved_hash, maximum, agent, opener_factory=build_opener, retries=0):
    """The sole live path. Limit applies to all reviewed entries including any cache hits."""
    if not approved or not plan or len(set(plan)) != len(plan) or approved_hash != fingerprint(plan):
        raise ValueError("Explicit approval and exact preview digest are required")
    if type(maximum) is not int or not len(plan)<=maximum<=LIMIT:
        raise ValueError(f"Choose a reviewed request limit of at most {LIMIT}")
    if type(retries) is not int or not 0 <= retries <= 2:
        raise ValueError("Choose zero, one or two transient retries")
    if not valid_agent(agent):
        raise ValueError("Set NT10K_SEC_USER_AGENT to your name or organization and a working email")
    preserve(folder / "plans" / (approved_hash+".json"),encoded([x.record() for x in plan]))
    lock = folder / "transport.lock"
    with lock.open("x",encoding="ascii") as stream:
        stream.write(utc())
    try:
        selected, issues, _ = catalog(folder)
        if any(i[0] in {"versions","receipt","selection","object"} for i in issues):
            raise ValueError("Resolve local evidence integrity exceptions before downloading")
        opener = opener_factory(NoRedirect())
        batch_id = uuid4().hex
        sent = 0
        for target in plan:
            if target in selected:
                receipt(folder,dict(**target.record(),status="cached",method="cache",request_id=uuid4().hex,
                                    finished_utc=utc(),sha256=selected[target],plan_sha256=approved_hash))
                continue
            for attempt in range(1,retries+2):
                if sent>=maximum:
                    raise RuntimeError("GET budget exhausted. Resume from saved receipts with a reviewed plan.")
                time.sleep(1.1 if attempt==1 else 5 * 2**(attempt-2))
                sent += 1
                try:
                    selected[target] = _acquire(folder,target,opener=opener,agent=agent,plan_hash=approved_hash,
                                                attempt=attempt,batch_id=batch_id)
                    break
                except (OSError,IncompleteRead) as exc:
                    if attempt>retries or sent>=maximum or not transient(exc):
                        raise
        return {target:selected[target] for target in plan}
    finally:
        lock.unlink()
