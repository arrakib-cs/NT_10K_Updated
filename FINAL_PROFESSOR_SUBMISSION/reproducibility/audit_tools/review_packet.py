"""Render inert early filing excerpts for local event adjudication. No reader labels or promotion."""
from pathlib import Path
import html, sys, re, json
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.utils.core import strings, AUDIT, EVENTS, KEY, save, digest,require
from src.data.universe import visible
import pandas as pd

def cover(path):
    with path.open('rb') as f:chunk=f.read(192*1024)
    raw=chunk.partition(b'<DOCUMENT>')[2].partition(b'<TEXT>')[2].partition(b'</TEXT>')[0]
    text=' '.join(visible(raw)[0].split())
    hit=re.search(r'(accelerated\s+filer|smaller\s+reporting\s+company|public\s+float)',text,re.I)
    return text[:1450],(text[max(0,hit.start()-160):hit.end()+650] if hit else '')

def render():
    out=ROOT/'output/restricted_review'
    d=strings(AUDIT/'document_pilot/review_queue.csv')
    docs=strings(AUDIT/'sec/documents.csv').set_index(['cik','accession'],verify_integrity=True)
    forms=strings(AUDIT/'universe/extracted_forms.csv').set_index(['cik','accession'],verify_integrity=True)
    raw=strings(EVENTS).set_index(KEY,verify_integrity=True)
    rows,blocks=[],[]
    esc=html.escape
    for r in d.sort_values(['source_consistent','year','nt']).itertuples():
        src=raw.loc[r.source_record_id]
        require(src.FORM_FKEY.strip().upper()=='NT 10-K','Wrong form population')
        nt,report=[docs.loc[r.cik,acc] for acc in (r.nt,r.annual)]
        for obj,h in ((nt,r.notice_sha256),(report,r.report_sha256)):
            require(obj.source_sha256==h and digest(ROOT/'data/external/sec/objects'/h)==h,'Source mismatch')
        narrative=forms.loc[r.cik,r.nt]
        a=ROOT/'data/external/sec/objects'/r.notice_sha256
        b=ROOT/'data/external/sec/objects'/r.report_sha256
        first,_=cover(a)
        second,excerpt=cover(b)
        decision=dict(source_record_id=r.source_record_id,proposed_cik=r.cik,proposed_notice=r.nt,
            proposed_original=r.annual,proposed_period=src.report_period,notice_sha256=r.notice_sha256,
            annual_sha256=r.report_sha256,review_flags=r.flags,cover_text_candidate=bool(excerpt),
            issuer_evidence='',valid_from='',valid_to='',notice_review='',annual_review='',public_time_evidence='',
            filer_category='',status_evidence='',calendar_evidence='',relief_evidence='',eligibility_evidence='',
            observation_evidence='',revisions='',reviewer='',reviewed_at='',notes='')
        rows.append(decision)
        def document(title,meta,text,accession):
            return f'<h3>{title} · {esc(meta.form)} · {esc(accession)}</h3><p>Filed {esc(meta.filed)} · Period {esc(meta.period)} · Acceptance as printed {esc(meta.accepted_raw or "unknown")}</p><p>{esc(text)}</p><code>{esc(meta.source_sha256)}</code>'
        blocks.append(f'<details><summary>{esc(r.year)} · {esc(src.NAME)} · {esc(r.flags or "Awaiting independent review")}</summary><p>Source row {esc(r.source_record_id)} · supplied firm {esc(src.gvkey)} · candidate CIK {esc(r.cik)} · period {esc(src.report_period)}</p>'+
            document("Notice",nt,first,r.nt)+f'<h3>Part II candidate evidence</h3><p>{esc(narrative.part_ii_evidence or "No readable mark located")}</p><h3>Part III candidate</h3><p>{esc(narrative.part_iii_visible or "Check full document")}</p>'+
            document("Proposed original",report,second,r.annual)+f'<h3>Later cover-page cue for retrospective review only</h3><p>{esc(excerpt or "No cue detected in the prefix. Review the full filing.")}</p></details>')
    out.mkdir(exist_ok=True,parents=True)
    page="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Private · SEC pair review</title><style>body{font:16px/1.5 Segoe UI,sans-serif;color:#183750;max-width:950px;margin:30px auto;padding:0 20px}
details{border-top:1px solid #b7c8cc;padding:12px 6px;overflow-wrap:anywhere}summary{cursor:pointer;color:#00655b}code{font-size:12px}</style>
<h1>Filing-pair review</h1><b>Restricted to event reviewers. Never give this material to narrative coders.</b>
<p>Review exceptions first. The names, excerpts and filing pairs are proposed. Verify identity independently and inspect the full original records in data/external/sec/objects by digest. Excerpts cover up to 192 KiB of each submission. Document text is escaped. Automated cues can lose marks or duplicate headings. A later annual report is strictly for retrospective checks. It cannot supply a prior forecast input.</p>
<p>Copy the blank worksheet for each reviewer, preserve identifiers as text and keep the raw evidence unchanged. Resolve discrepancies using docs/VALIDATED_INPUTS.md and the separate evidence contracts. No automatic decisions are made here.</p>"""
    (out/'index.html').write_text(page+''.join(blocks),encoding='utf8')
    save(pd.DataFrame(rows),out/'blank_review.csv')
    hashes={name:digest(out/name) for name in ('index.html','blank_review.csv')}
    summary=dict(review_rows=len(rows),later_cover_cues=sum(r['cover_text_candidate'] for r in rows),hashes=hashes,
                 source=digest(AUDIT/'document_pilot/review_queue.csv'))
    save(summary,out/'manifest.json')
    return summary

if __name__=='__main__': print(render())

