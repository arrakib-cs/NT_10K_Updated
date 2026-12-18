"""Preview approved-scope EDGAR requests, import local originals, or execute an authorized batch."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.data.sec_transport import Target, acquire, execute, fingerprint, quarters, read_plan, supporting_quarters

FOLDER = ROOT / "data/external/sec"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--kind",choices=("master","support","issuer","segment","document"))
    source.add_argument("--plan",type=Path,help="CSV with kind and key columns")
    parser.add_argument("--key",action="append",default=[])
    parser.add_argument("--offset",type=int,default=0)
    parser.add_argument("--limit",type=int)
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--input",type=Path,help="Preserve a local source for one explicit key")
    operation.add_argument("--execute",action="store_true",help="Run a separately approved live batch")
    parser.add_argument("--approve-download",action="store_true")
    parser.add_argument("--plan-sha256",help="Digest of the exact approved batch from preview")
    parser.add_argument("--max-requests",type=int)
    parser.add_argument("--retries",type=int,default=0,choices=(0,1,2),help="Transient failures only, consumes GET budget")
    args = parser.parse_args(argv)
    if args.key and not args.kind:
        parser.error("Use --kind with --key")
    if args.offset<0 or (args.limit is not None and args.limit<1):
        parser.error("Invalid offset or limit")
    if args.plan:
        items = read_plan(args.plan)
    elif args.key:
        items = [Target(args.kind,k) for k in args.key]
    elif args.kind in (None,"master"):
        items = quarters()
    elif args.kind=="support":
        items = supporting_quarters()
    else:
        parser.error("Missing --key for request type")
    plan = items[args.offset:][:args.limit]
    if len(plan)!=len(set(plan)):
        parser.error("Duplicate targets")
    if args.execute:
        results = execute(FOLDER,plan,approved=args.approve_download,approved_hash=args.plan_sha256,
                          maximum=args.max_requests,retries=args.retries,agent=os.environ.get("NT10K_SEC_USER_AGENT",""))
        print("Verified or retrieved",len(results),"sources. Review receipts before staging.")
    elif args.retries or args.approve_download or args.plan_sha256 or args.max_requests is not None:
        parser.error("Live authorization arguments only apply with --execute")
    elif args.input:
        if len(args.key)!=1 or len(plan)!=1:
            parser.error("Use one --kind and one --key to register a local original")
        print("Local evidence SHA-256",acquire(FOLDER,plan[0],local=args.input))
    else:
        print(json.dumps(dict(mode="offline_preview",count=len(plan),plan_sha256=fingerprint(plan),
                              requests=[x.record() for x in plan]),indent=2))


if __name__ == "__main__":
    main()
