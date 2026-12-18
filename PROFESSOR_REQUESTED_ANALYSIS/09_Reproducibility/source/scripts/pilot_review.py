"""Compare pilot header pairs and source text. Preserve disagreements for manual review."""
from pathlib import Path
import hashlib,json,re,sys
from collections import Counter
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.utils.core import AUDIT,EVENTS,KEY,ROOT,strings,require,save,digest
from src.data.sec_transport import read_plan,fingerprint
from src.data.sec_stage import parse_document

def tokens(text: str) -> set:
    words=re.findall(r'\w+',text.casefold())
    return set(zip(words,words[1:],words[2:]))

def compare(a: str, b: str):
    left,right=tokens(a),tokens(b)
    if not left or not right: return None
    return len(left&right)/len(left|right)

def review():
    out=AUDIT/'document_pilot'
    folder=AUDIT/'bridge'
    plan=read_plan(folder/'document_sample.csv')
    require(len(plan)%2==0 and fingerprint(plan)==json.loads((folder/'summary.json').read_text())['plan_sha256'],'Pilot plan mismatch')
    data=strings(EVENTS).set_index(KEY,verify_integrity=True)
    candidates=strings(AUDIT/'verification/sec_candidates.csv').set_index(['cik','accession'],verify_integrity=True)
    leads=strings(folder/'candidate_pairs.csv').set_index(KEY,verify_integrity=True)
    docs=strings(AUDIT/'sec/documents.csv').set_index(['cik','accession'],verify_integrity=True)
    texts=strings(AUDIT/'universe/extracted_forms.csv').set_index(['cik','accession'],verify_integrity=True)
    rows=[]
    for nt,annual in zip(plan[::2],plan[1::2],strict=True):
        i,j=tuple(nt.key.split('/')),tuple(annual.key.split('/'))
        require(i[0]==j[0] and nt.kind==annual.kind=='document','Invalid pair')
        ev=candidates.loc[i]
        key=ev.screened_source_id
        source=data.loc[key]
        require(source.FORM_FKEY.strip().upper()=='NT 10-K' and ev.form=='NT 10-K'
                and leads.loc[key,'nt']==i[1] and leads.loc[key,'annual']==j[1],'Pilot link changed')
        rec=dict(cik=i[0],nt=i[1],annual=j[1],source_record_id=key,year=source.notice_date[:4],
                 metadata_pair=ev.metadata_pair=='True',original_agrees=ev.original_accession==j[1],
                 flags=ev['flags'],source_consistent=ev.documents_aligned=='True' and ev.original_accession==j[1],
                 candidate_days=ev.candidate_resolution_days if ev.original_accession==j[1] else '',
                 narrative_jaccard=None,section='unavailable',part_ii='unknown',transition='unknown')
        for role,index,item in [('notice',i,nt),('report',j,annual)]:
            rec[role+'_available']=index in docs.index
            if index not in docs.index: continue
            row=docs.loc[index]
            raw=(ROOT/'data/external/sec/objects'/row.source_sha256).read_bytes()
            require(hashlib.sha256(raw).hexdigest()==row.source_sha256,'Changed pilot object')
            parsed=parse_document(item,raw)
            require(all(parsed[k]==row[k] for k in parsed if k not in ('cik','accession')),'Changed pilot header')
            rec[role+'_sha256']=row.source_sha256
            rec[role+'_period_match']=row.period==source.report_period and bool(row.period)
            rec[role+'_date_match']=row.filed==(source.notice_date if role=='notice' else source.provided_actual_date)
            rec[role+'_form_match']=row.form==('NT 10-K' if role=='notice' else source.AC_FORM_FKEY)
            rec[role+'_acceptance']=row.accepted_raw
            if role=='notice' and i in texts.index:
                t=texts.loc[i]
                require(row.source_sha256==t.source_sha256,'Different filing source')
                rec.update(section=t.section_status,part_ii=t.part_ii_box,transition=t.transition_box,
                           narrative_jaccard=compare(source.narrative_clean,t.candidate_narrative))
        rec['header_pair']=rec['notice_available'] and rec['report_available']
        rec['all_source_fields_agree']=rec['header_pair'] and all(rec.get(k,False)
            for k in ['notice_period_match','report_period_match','notice_form_match','report_form_match',
                      'notice_date_match','report_date_match'])
        rows.append(rec)
    result=pd.DataFrame(rows)
    require(len(rows)>0 and result.nt.is_unique and result.annual.is_unique,'Invalid pilot units')
    save(result,out/'review_queue.csv')
    tab=result.groupby('year').agg(planned=('nt','size'),received=('header_pair','sum'),
        agreed=('all_source_fields_agree','sum'),aligned=('source_consistent','sum')).reset_index()
    save(tab,out/'yearly.csv')
    jac=pd.to_numeric(result.narrative_jaccard,errors='coerce').dropna()
    stats=dict(pairs=len(rows),**{c:int(result[c].sum()) for c in ['notice_available','report_available',
          'metadata_pair','original_agrees','header_pair','all_source_fields_agree','source_consistent']},
          part_ii=dict(Counter(result.part_ii)),section=dict(Counter(result.section)),compared=len(jac),
          median_word_trigram_jaccard=float(jac.median()) if len(jac) else None,
          exact_shingle_sets=int(jac.eq(1).sum()),plan_sha256=fingerprint(plan),
          flags=dict(Counter(k for s in result['flags'] for k in s.split('|') if k)),
          status='NONRANDOM_LEADS_FOR_MANUAL_REVIEW',independent_adjudications_from_script=0)
    save(stats,out/'summary.json')
    print(stats)

if __name__=='__main__':review()

