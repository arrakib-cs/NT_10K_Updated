from .common import *
from src.data import sec_transport as sec
from src.data.sec_stage import parse_document
from study.evidence import cover
def run():
    g=panel()
    old=read(ROOT/'output/study/private/document_inspection.csv')
    stores=[ROOT/'data/evidence_S1',ROOT/'data/external/sec',V/'supplement']
    cache={}
    for p in stores:
        for r in (p/'receipts').glob('*.json'):
            d=json.loads(r.read_bytes())
            if d['kind']=='document' and d.get('sha256'):cache[d['key']]=p/'objects'/d['sha256']
    for h in [*old.document_sha.unique(),*read(V/'new_headers.csv').sha256]:
        assert any((p/'objects'/h).is_file() and digest(p/'objects'/h)==h for p in stores)
    c=P/'sec'
    c.mkdir(exist_ok=True)
    d=g[g.main&g.missing_C&g.aligned.eq(True)&~g.sec_pair&(g.year<2020)&g.SEC_lead].copy()
    d['rank_key']=d[KEY].map(lambda k:hashlib.sha256(('C-recovery-v1/'+k).encode()).hexdigest())
    s=d.sort_values('rank_key').drop_duplicates('gvkey').head(4)
    save(s[[KEY,'cik','accession','original_accession','rank_key']],'sec_plan')
    plan=[sec.Target('document',r.cik+'/'+ac) for r in s.itertuples() for ac in [r.accession,r.original_accession]]
    pending=[t for t in plan if t.key not in cache]
    agent=os.environ.get('NT10K_SEC_USER_AGENT','')
    found,issues,receipts=sec.catalog(c)
    state='offline cache'
    if any(t not in found for t in pending) and sec.valid_agent(agent) and not (c/'stop.txt').exists():
        try:sec.execute(c,pending,approved=True,approved_hash=sec.fingerprint(pending),maximum=12,agent=agent,retries=1)
        except (OSError,RuntimeError,ValueError) as e:
            state=type(e).__name__+' '+str(getattr(e,'code',''))
            print(state)
            if getattr(e,'code',None) in (403,429,401) or isinstance(e,ValueError):(c/'stop.txt').write_text(state)
    found,issues,receipts=sec.catalog(c)
    assert all(i[0]=='retrieval' for i in issues)
    cache.update({t.key:c/'objects'/h for t,h in found.items()})
    rows=[]
    for j,t in enumerate(plan):
        r=s.iloc[j//2];annual=j%2
        a=dict(source_record_id=r[KEY],role='annual' if annual else 'notice',received=t.key in cache,aligned=False)
        if a['received']:
            p=cache[t.key];h=parse_document(t,p.read_bytes())
            assert digest(p)==p.name
            a.update(h,sha256=p.name,cover_status=cover(p.read_bytes())[0] if annual else 'pending')
            a['aligned']=h['period']==r.report_period and h['filed']==(r.provided_actual_date if annual else r.notice_date) and h['form']==(r.original_form if annual else 'NT 10-K') and h['cik']==r.cik and t.key.endswith(h['accession'])
        rows.append(a)
    save(rows,'header_review')
    save([dict(original=len(old),additional=len(read(V/'new_headers.csv')),frame=len(d),draw=len(s),planned=len(plan),received=sum(r['received'] for r in rows),aligned=sum(r['aligned'] for r in rows),signed=0,state='received' if all(r['received'] for r in rows) else state,plan_sha256=sec.fingerprint(plan))],'collection_update',4)
    print(load('collection_update').to_string(index=False))
if __name__=='__main__':run()
