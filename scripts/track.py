"""Rebuild the reviewed issue register offline from the brief and audit dispositions.

dispositions.txt is UTF-8 pipe-delimited, one line per issue. Evidence and proposed
corrections transcribe the supplied audit slides. The remaining columns document a
review of the reconstruction. Update that review when evidence changes. Never infer
scientific resolution from the existence of a script or an output file.
"""
import csv
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
FIELDS = (
    "issue_id category original_problem original_evidence affected_files affected_variables "
    "proposed_correction implemented_correction validation_method validation_result status "
    "remaining_limitation additional_data_required responsible_party"
).split()
STATUSES = {
    "NOT_STARTED", "IN_PROGRESS", "IMPLEMENTED_UNVERIFIED", "FIXED_AND_VERIFIED",
    "PARTIALLY_RESOLVED", "BLOCKED_DATA_REQUIRED", "BLOCKED_HUMAN_VALIDATION",
    "BLOCKED_RESEARCH_DECISION", "NOT_APPLICABLE",
}


def build():
    brief = (DOCS / "RESEARCH_BRIEF.md").read_text(encoding="utf-8-sig")
    section = brief.split("## 9. Complete audit issue tracking", 1)[1].split("## 10.", 1)[0]
    issues = []
    category = None
    for line in section.splitlines():
        if line.startswith("### "):
            category = line[4:].strip()
        match = re.fullmatch(r"(\d{2})\. (.+)", line)
        if match:
            issues.append(dict(issue_id=match[1], category=category, original_problem=match[2]))
    ids = [f"{i:02d}" for i in range(1, 57)]
    if [row["issue_id"] for row in issues] != ids:
        raise ValueError("The brief must identify all 56 issues in order")

    with (DOCS / "dispositions.txt").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="|", strict=True)
        if reader.fieldnames != [x for x in FIELDS if x not in {"category", "original_problem"}]:
            raise ValueError("Unexpected review schema")
        reviews = list(reader)
    if [row["issue_id"] for row in reviews] != ids:
        raise ValueError("One disposition per issue in order is required")

    rows = []
    for issue, review in zip(issues, reviews, strict=True):
        row = {**issue, **review}
        if (set(row) != set(FIELDS) or not all(v and v.strip() for v in row.values())
                or row["status"] not in STATUSES):
            raise ValueError(f"Invalid disposition for {issue['issue_id']}")
        rows.append(row)
    with (DOCS/"review56.csv").open(encoding="utf-8-sig",newline="") as f:
        notes=list(csv.DictReader(f))
    if [r["issue_id"] for r in notes]!=ids:
        raise ValueError("Missing independent review")
    extra=["root_cause","scientific_consequence","cross_check","evidence_path","evidence_scope"]
    for row,review in zip(rows,notes,strict=True):
        row.update(root_cause=review['root_cause'],scientific_consequence=review['disposition_basis'],
            cross_check=review['independent_check'],evidence_path=review['evidence_path'],
            evidence_scope="Prior review. See baseline snapshot for archive-only claims. Recheck current evidence against the run manifest.")
        i=int(row['issue_id'])
        if i in [1,2,3,4,5,25,27,49,51,55]:
            row['implemented_correction']+=' Independent SEC, eligibility and financial coverage are reconciled in output/audit/verification.'
        if i in [10,11,12,14,15,16,45,46,47,56]:
            row['implemented_correction']+=' See output/audit/measurement for timing, evidence, weighting and precision checks.'
        if i in [17,33,34,35,36,37,39,40,43,48]:
            row['implemented_correction']+=' See the embargoed exploratory comparison and P2 proposal in config/extension.json.'
        if i in [18,19,20,21,24,50]:
            row['implemented_correction']+=' Added partial fit, temporal placebo and a separate Holm family in independent/design_diagnostics.csv.'
        if i in [41,42,44]:
            row['implemented_correction']+=' See docs/literature_comparison.csv for the focused source review.'
        if i in [35,37,39]:
            # This gate is mandatory at the end of a successful run. Its
            # evidence is current only if 19_certify has actually succeeded.
            evidence={35:"Common forecast IDs, firm, label and notice date alignment and identical model denominators checked across each reported cohort.",
                      37:"Forest impurity contributions are nonnegative and sum to one. Signed permutation differences are exported in a separate column.",
                      39:"The actual registry distinguishes L1 from L2 penalties. Predicted probabilities differ on identical IDs."}
            row.update(status="FIXED_AND_VERIFIED",validation_result=evidence[i],
                       evidence_scope="Computational correction only. Valid only in a successful pipeline after 19_certify.",
                       evidence_path="output/audit/independent/certification.json")
        if i==48:
            row.update(proposed_correction='P2 B4 minus B3 log loss on a locked verified cohort. B5 and B6 are secondary.',
                       affected_variables='P2 B0 through B6, exploratory H, HS, HSN',
                       validation_result='No strict cohort. Pre-upgrade comparisons use a different information ladder.',
                       remaining_limitation='There are no independently validated attributes for the P2 comparison.',
                       scientific_consequence='Combining algorithm and information changes prevents attribution of predictive differences.')
        if i==4:
            row['validation_result']='Original selection reproduces 7,393. Check verification/attrition.csv for independent index and follow-up counts.'
        if i==5:
            row['validation_result']='The original crosswalk lacks CIKs. See verification/coverage.csv for separate candidate and reviewed coverage.'
        if i in [4,54]:
            row['scientific_consequence']='The matched extract and the independent notice index use different sampling units. Neither alone identifies issuer incidence.'
        if i in (3,10,11,12,14,15,16,31,35,41,45,46,47,48):
            row['implemented_correction']+=' Equal-weight M1, strictly earlier mature proxy history, separate component and overlap checks. Market-file score version audited separately.'
            row['validation_result']+=' See output/audit/primary for archive arithmetic, matched comparisons and within-firm feedback diagnostics. No verified Trust claim.'
        if i==44:
            row['validation_result']='Focused source comparison supplemented the broader reading register. Numeric external benchmarks were not imported.'
        if row['status'] not in {'FIXED_AND_VERIFIED','PARTIALLY_RESOLVED','BLOCKED_HUMAN_VALIDATION','BLOCKED_RESEARCH_DECISION','BLOCKED_DATA_REQUIRED'}:
            raise ValueError('Invalid final status')
    with (DOCS / "RESEARCH_AUDIT_TRACKER.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS+extra, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} reviewed issues from {len(set(r['category'] for r in rows))} categories")


if __name__ == "__main__":
    build()
