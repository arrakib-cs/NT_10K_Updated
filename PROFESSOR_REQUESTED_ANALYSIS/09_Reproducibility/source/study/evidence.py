"""S1 retrospective evidence layer. Explicitly quarantine mechanical links."""
from datetime import date
import json,re
import pandas as pd
import numpy as np
from study.collect import ROOT,BASE,STORE,sec,plans,require,digest
from phase_next.evidence import local_time
from src.data.universe import extract,visible
from src.data.sec_stage import parse_document
from src.data.timing import annual_deadlines
from src.data.calendar_review import holidays

OUT=ROOT/'output/study'
P=OUT/'private'
T=OUT/'tables'
A=ROOT/'output/audit'
K=['cik','accession']
def read(path):
    return pd.read_csv(path,keep_default_na=False,dtype=str)
def table(d,name,private=False):
    pd.DataFrame(d).to_csv((P if private else T)/(name+'.csv'),index=False)
def cover(raw):
    # Head of first document only. Save evidence, refuse ambiguous marks.
    b=raw.split(b'<DOCUMENT>',1)[1].split(b'</DOCUMENT>',1)[0].split(b'<TEXT>',1)[1]
    v=' '.join(visible(b[:160000])[0].split())
    v=v[:12000].replace('\u200b','')
    start=re.search(r'large\s+accelerated\s+filer',v,re.I)
    status='unknown'
    if start:
        v=v[max(0,start.start()-100):start.end()+950]
        choices=re.findall(r'(large\s+accelerated|non[-\s]?accelerated|accelerated)\s+filer\s*(?:\(\d\))?\s*(?:\[\s*x\s*\]|\(\s*x\s*\)|\|x\||\u2327|\xfe|☒|☑|√|✓|x\b)',v,re.I)
        if len(choices)==1:
            status={'l':'large','a':'accelerated','n':'regular'}[choices[0][0].lower()]
    return status,v[:1400]
def bound(period,category,calendar):
    if not period or not ('1998-01-01'<=period<'2028-01-01'):return ('','','')
    _,due,by,ext=annual_deadlines(date.fromisoformat(period),category,calendar,eligible=True)
    return tuple(x.isoformat() for x in (due,by,ext))
def check(meta,h):
    identity=all(h[k] and h[k]==meta[k] for k in ('cik','accession','form','period','filed'))
    name=bool(h['primary_document'] and h['primary_document']==meta['primary_document'])
    clock='missing' if not (h['accepted_raw'] and meta['accepted_raw']) else (
        'agrees' if h['accepted_raw']==local_time(meta['accepted_raw']) else 'conflict')
    return dict(core_match=bool(identity),filename_match=name,clock=clock,
                aligned=bool(identity and name and clock=='agrees'))
def candidate(rows,notice):
    if len(rows)!=1:return None
    r=rows[0]
    if not (notice['aligned'] and r['aligned'] and r['period']==notice['period']
        and notice['period']<=notice['filed']<=r['filed'] and r['stamp']>notice['stamp']):
        return None
    return r
def estimates(d,cols):
    records=[]
    for col in cols:
        n=var=den=unknown=0
        for _,g in d.groupby(['era','evidence_stratum']):
            x=g[col].astype(float)
            w=g.weight.astype(float).iloc[0]
            N=len(g)*w
            n+=x.sum()*w;den+=N
            if len(g)>1:var+=N*N*(1-1/w)*x.var()/len(g)
            elif w>1:unknown+=1
        records.append(dict(indicator=col,cases=int(d[col].sum()),n=len(d),frame=round(den),
                            weighted_share=n/den,singleton_strata=unknown,
                            design_se=np.sqrt(var)/den if not unknown else None))
    return records
def run():
    draw=read(BASE/'private/draw.csv')
    expected={t for _,b in plans() for t in b}
    ledger,issues,receipts=sec.catalog(STORE)
    require(set(ledger)<=expected and all(x[0]=='retrieval' for x in issues),'S1 integrity failure')
    table(receipts,'receipts',True)
    quarantined={r['key']:r for r in receipts if r['status']=='failed' and r.get('sha256')}
    table(pd.DataFrame(receipts).groupby(['status','http_status','reason'],dropna=False).size().reset_index(name='attempts'),'transport')
    paths={t.key:STORE/'objects'/h for t,h in ledger.items()}
    for r in read(A/'sec/documents.csv').itertuples():
        paths[r.cik+'/'+r.accession]=ROOT/r.path
    meta=read(A/'sec/filings.csv').set_index(K,verify_integrity=True,drop=False)
    ref=draw[K].rename(columns={'accession':'notice_accession'})
    related=read(A/'universe/annual_candidates.csv').merge(ref,on=['cik','notice_accession'],validate='m:1')
    targets=pd.concat([ref.assign(accession=ref.notice_accession,role='notice'),
                       related[['cik','notice_accession','accession','role']]],ignore_index=True)
    require(len(draw)==385 and len(targets)==847 and not targets.duplicated(K).any(),'Draw changed')
    docs=[]
    for s in targets.to_dict('records'):
        key=s['cik']+'/'+s['accession']
        m=meta.loc[(s['cik'],s['accession'])]
        d=dict(**s,form=m.form,period=m.period,filed=m.filed,stamp='',core_match=False,
               aligned=False,filename_match=False,clock='unavailable',cover_status='unknown',
               receipt='missing',section_status='unavailable',part_ii_box='unknown',candidate_narrative='')
        if key in quarantined:
            rec=quarantined[key];body=(STORE/'objects'/rec['sha256']).read_bytes()
            require(sec.digest(body)==rec['sha256'] and len(body)==rec['bytes'],'quarantine corrupt')
            d.update(receipt='quarantine',document_sha=rec['sha256'],conflict=rec['reason'],
                     first_type=body.partition(b'<DOCUMENT>')[2].partition(b'<TYPE>')[2].splitlines()[0].decode('ascii'))
        elif key in paths:
            path=paths[key];raw=path.read_bytes()
            require(sec.digest(raw)==path.name,'bad bytes')
            t=sec.Target('document',key)
            h=parse_document(t,raw)
            d.update(**check(m,h),stamp=h['accepted_raw'],receipt='present',document_sha=path.name,
                     header_period=h['period'],header_form=h['form'],header_date=h['filed'],metadata_sha=m.source_sha256)
            if s['role'].startswith('notice'):
                require(m.form==('NT 10-K' if s['role']=='notice' else 'NT 10-K/A'),'population')
                ex=extract(t,raw)
                d.update({k:ex[k] for k in ex if k.startswith(('part_','candidate_','section_','transition_','text_'))})
            else:
                d['cover_status'],d['cover_excerpt']=cover(raw)
        docs.append(d)
    docs=pd.DataFrame(docs)
    table(docs,'document_inspection',True)
    table(docs.groupby(['role','form','receipt','core_match','filename_match','clock','aligned']).size().reset_index(name='n'),'document_flow')
    cal=set(holidays())
    rows=[];times=[];amends=[]
    for (c,a),g in docs.groupby(['cik','notice_accession']):
        nt=g[g.role.eq('notice')].iloc[0].to_dict()
        orig=g[g.role.eq('original')].to_dict('records')
        linked=candidate(orig,nt)
        mods=g[g.role.str.endswith('amendment')]
        for mod in mods.to_dict('records'):
            parent=nt if mod['role']=='notice_amendment' else (orig[0] if len(orig)==1 else {})
            amends.append(dict(cik=c,accession=mod['accession'],role=mod['role'],aligned=mod['aligned'],
                sequence='unknown' if not parent else ('earlier' if mod['filed']<parent['filed'] else 'same_or_later'),
                cover_change='unknown' if 'unknown' in [parent.get('cover_status','unknown'),mod['cover_status']]
                 else str(parent['cover_status']!=mod['cover_status']),
                text_change='unknown' if not (mod['candidate_narrative'] and parent.get('candidate_narrative')) else
                    str(parent['candidate_narrative']!=mod['candidate_narrative'])))
        period=nt['period']
        state=linked['cover_status'] if linked else 'unknown'
        scenario=[]
        for cat in ('regular','accelerated','large'):
            due,by,ext=bound(period,cat,cal)
            filed=linked['filed'] if linked else ''
            late=int(filed>ext) if filed and ext else None
            if late is not None:scenario.append(late)
            times.append(dict(cik=c,accession=a,category=cat,due=due,notice_by=by,conditional_end=ext,
                              notice_by_screen=int(nt['filed']<=by) if by else None,
                              after_conditional_end=late,cover_screen=state==cat))
        rows.append(dict(cik=c,accession=a,notice_date=nt['filed'],period=period,
            collected=bool(g.receipt.ne('missing').all()),parseable=bool(g.receipt.eq('present').all()),notice_core=nt['core_match'],notice_aligned=nt['aligned'],
            single=len(orig)==1,no_original=not orig,multiple=len(orig)>1,pair_screen=bool(linked),
            amended=bool(len(mods)),status_candidate=state,has_cover=state!='unknown',
            candidate_actual=linked['filed'] if linked else '',annual_candidate=linked['accession'] if linked else '',
            regulatory_box=nt['part_ii_box'],narrative=nt['candidate_narrative'],part3=bool(nt['candidate_narrative']),
            notice_sha=nt.get('document_sha',''),scenario_sensitive=len(set(scenario))>1,
            relief_triage=nt['filed'].startswith('2020'),reviewed=False,reviewed_actual='',reviewed_deadline=''))
    d=draw.merge(pd.DataFrame(rows),on=K,validate='1:1').merge(read(BASE/'private/sec_history.csv'),on=K,validate='1:1')
    require(len(d)==385,'history join')
    table(d,'sample_panel',True)
    table(times,'calendar',True);table(amends,'revisions',True)
    table(pd.DataFrame(amends).value_counts(['role','aligned','sequence','cover_change','text_change']).reset_index(name='n'),'amendments')
    cols='collected parseable notice_core notice_aligned single no_original multiple pair_screen amended has_cover part3 scenario_sensitive relief_triage reviewed'.split()
    table(estimates(d,cols),'sample_flow')
    table(d.groupby(['era','evidence_stratum'])[cols].sum().reset_index(),'strata')
    table(pd.DataFrame(times).groupby('category').agg(calendars=('notice_by_screen','count'),notice_by=('notice_by_screen','sum'),
          screens=('after_conditional_end','count'),after=('after_conditional_end','sum'),cover_matches=('cover_screen','sum')).reset_index(),'schedules')
    table(d.value_counts(['origin_usable','first_observed','period_gap','complete_coverage','review_status']).reset_index(name='n'),'history_coverage')
    table(d.regulatory_box.value_counts().rename_axis('box').reset_index(name='n'),'regulatory')
    from study.measure import sample_stage
    sample_stage()
    print('S1',len(ledger),len(issues),d[cols].sum().to_dict())
if __name__=='__main__':run()
