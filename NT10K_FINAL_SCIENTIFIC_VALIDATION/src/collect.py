from .core import *
from src.data import sec_transport as sec
from src.data.sec_stage import parse_document
from study.evidence import cover
C=V/'supplement'
def run():
    g=frame()
    old=read(S/'private/document_inspection.csv')
    stores=[ROOT/'data/evidence_S1/objects',ROOT/'data/external/sec/objects']
    for h in old.document_sha.unique():
        require(any((p/h).is_file() and digest(p/h)==h for p in stores),'document hash')
    put(old.groupby(['role','receipt','aligned','core_match']).size().reset_index(name='documents'),'evidence',3)
    # Select before reading outcomes. Never use realized closeness to a boundary.
    d=g[(g.matched_split=='evaluation')&g.SEC_lead&(g.aligned==True)&~g.sec_pair].copy()
    d['rank_key']=d[KEY].map(lambda x:sha('annual-v1/'+x))
    sample=d.sort_values('rank_key').drop_duplicates('gvkey').head(6)
    put(sample[[KEY,'cik','accession','original_accession','rank_key']],'supplement_plan',0)
    plan=[sec.Target('document',r.cik+'/'+ac) for r in sample.itertuples() for ac in [r.accession,r.original_accession]]
    require(len(plan)==len(set(plan))==12,'scope')
    C.mkdir(exist_ok=True)
    cached={t:sec.digest((p/h).read_bytes()) for p in stores for t,h in []}
    for p in stores:
        for f in (p.parent/'receipts').glob('*.json'):
            r=json.loads(f.read_bytes())
            if r['kind']=='document' and r.get('sha256'):
                t=sec.Target('document',r['key'])
                if t in plan:
                    require(digest(p/r['sha256'])==r['sha256'],'cache')
                    cached[t]=p/r['sha256']
    pending=[t for t in plan if t not in cached]
    agent=os.environ.get('NT10K_SEC_USER_AGENT','')
    status='cache only'
    found,issues,receipts=sec.catalog(C)
    require(all(i[0]=='retrieval' for i in issues),'supplement integrity')
    if any(t not in found for t in pending) and not (C/'stop.txt').exists():
        if sec.valid_agent(agent):
            try:sec.execute(C,pending,approved=True,approved_hash=sec.fingerprint(pending),maximum=16,agent=agent,retries=1)
            except (OSError,RuntimeError,ValueError) as e:
                status=type(e).__name__+' '+str(getattr(e,'code',''))
                print(status,str(e)[:160])
                if getattr(e,'code',None) in (403,429,401) or isinstance(e,ValueError):(C/'stop.txt').write_text(status)
        else:status='no runtime identity'
    found,issues,receipts=sec.catalog(C)
    require(all(i[0]=='retrieval' for i in issues),'supplement integrity')
    cached.update({t:C/'objects'/h for t,h in found.items()})
    rows=[]
    for j,t in enumerate(plan):
        r=sample.iloc[j//2];annual=j%2
        row=dict(source_record_id=r[KEY],url=t.url,role='original' if annual else 'notice',received=t in cached)
        if t in cached:
            body=cached[t].read_bytes();h=parse_document(t,body)
            row.update(sha256=sec.digest(body),candidate_class=cover(body)[0] if annual else 'pending',**h)
            row['aligned']=h['period']==r.report_period and h['filed']==(r.provided_actual_date if annual else r.notice_date) and h['form']==(r.original_form if annual else 'NT 10-K') and h['cik']==r.cik and t.key.endswith(h['accession'])
        rows.append(row)
    put(rows,'new_headers',0)
    put(pd.DataFrame(rows).fillna('missing').groupby([k for k in ['role','received','aligned','candidate_class'] if k in pd.DataFrame(rows)]).size().reset_index(name='n'),'additional',3)
    summary=dict(verified_bytes_objects=len(old),frame=len(d),plan_sha256=sec.fingerprint(plan),received=len(cached),attempts=len(receipts),state='retrieved' if len(cached)==len(plan) else (C/'stop.txt').read_text() if (C/'stop.txt').exists() else status)
    put([summary],'collection',3);print(summary)
if __name__=='__main__':run()
