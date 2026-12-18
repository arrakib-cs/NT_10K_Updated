"""Read-only source cross-checks, sampling and gated event joins."""
import re,json,zipfile,hashlib
from datetime import date,datetime
from zoneinfo import ZoneInfo
from decimal import Decimal
from pathlib import Path
from collections import Counter,defaultdict
import pandas as pd
import numpy as np
from src.utils.core import KEY,AUDIT,ROOT,save,require,digest
from src.data.public_facts import FLOW
from src.data.sec_transport import read_plan,fingerprint,Target
from src.data.verification import ordered_stamps
PAIR=['cik','accession']
def read(p):return pd.read_csv(p,dtype=str,keep_default_na=False)
def value_check(r,facts,meta,notice):
    if r.status!='candidate':return 'source_'+r.status
    if not (meta and notice and meta.period==r.period_end and meta.form==r.selected_form and meta.filed==r.selected_filed
            and meta.accepted_raw==r.selected_accepted_raw and notice.form=='NT 10-K' and notice.period==r.notice_period
            and notice.accepted_raw==r.notice_accepted_raw and notice.filed==r.notice_filed):return 'metadata_conflict'
    if not (r.period_end<r.selected_filed<r.notice_filed and r.period_end<r.notice_period and
            ordered_stamps(r.selected_accepted_raw,r.notice_accepted_raw)):return 'clock_conflict'
    if r.unit!='USD' or r.taxonomy!='us-gaap':return 'unit_conflict'
    if r.field in FLOW:
        if not r.start or not 335<=(date.fromisoformat(r.period_end)-date.fromisoformat(r.start)).days+1<=395:return 'duration'
    elif r.start:return 'instant'
    hits=facts.get((r.tag,r.selected_accession,r.period_end,r.start,r.selected_filed,r.selected_form),set())
    if len(hits)!=1 or Decimal(r.value) not in hits:return 'source_values'
    if r.field in {'assets','current_liabilities','equity'} and Decimal(r.value)<=0:return 'denominator_review'
    return 'source_clock_value'
def finance(out,private):
    raw=read(ROOT/'data/interim/05_public_facts.csv')
    idx=read(AUDIT/'sec/filings.csv')
    idx=idx[idx.filed<'2025-01-01']
    meta={(r.cik,r.accession):r for r in idx.itertuples()}
    require(len(meta)==len(idx),'nonunique filing')
    stats=[];good=[]
    with zipfile.ZipFile(ROOT/'data/external/public/edgar/companyfacts.zip') as z:
        for cik,t in raw.groupby('cik',sort=False):
            blob=z.read('CIK'+cik+'.json')
            require(t.member_sha256.eq(hashlib.sha256(blob).hexdigest()).all(),'Member hash')
            record=json.loads(blob)
            require(int(record['cik'])==int(cik),'issuer drift')
            facts=defaultdict(set)
            for tag in t.tag.unique():
                for v in record['facts'].get('us-gaap',{}).get(tag,{}).get('units',{}).get('USD',[]):
                    if v.get('fp')=='FY' and v.get('filed','')<'2025-01-01' and v.get('val') is not None:
                        facts[tag,v.get('accn'),v.get('end'),v.get('start',''),v.get('filed'),v.get('form')].add(Decimal(str(v['val'])))
            for r in t.itertuples():
                state=value_check(r,facts,meta.get((cik,r.selected_accession)),meta.get((cik,r.notice_accession)))
                stats.append((cik,r.notice_accession,r.field,state,r.selected_accession,r.period_end))
                if state=='source_clock_value':good.append((cik,r.notice_accession,r.field,float(r.value)))
    checked=pd.DataFrame(stats,columns=[*PAIR,'field','reason','release','period'])
    require(len(checked)==len(raw) and not checked.duplicated(PAIR+['field']).any(),'fact keys')
    save(checked,private/'checked_fields.csv')
    save(checked.groupby(['field','reason']).size().reset_index(name='rows'),out/'finance_checks.csv')
    f=pd.DataFrame(good,columns=[*PAIR,'field','value']).pivot(index=PAIR,columns='field',values='value')
    f['log_assets']=np.log(f.assets)
    f['roa']=f.net_income/f.assets
    f['debt_assets']=(f.current_debt+f.long_debt)/f.assets
    f['cash_assets']=f.cash_sti/f.assets
    f['current_ratio']=f.current_assets/f.current_liabilities
    fields=['log_assets','roa','debt_assets','cash_assets','current_ratio']
    require(checked.groupby(PAIR).release.nunique().max()==1,'mixed release')
    f['complete5']=f[fields].notna().all(axis=1)
    save(f[fields].describe(percentiles=[.01,.5,.99]).T.rename_axis('measure').reset_index(),out/'finance_ranges.csv')
    save(f.reset_index().add_prefix('screen_').rename(columns={'screen_'+k:k for k in PAIR}),private/'finance.csv')

def header(path):
    with path.open('rb') as f:s=f.read(240000).decode('latin1').split('<DOCUMENT>')[0]
    def val(name):
        a=re.findall(r'(?im)^\s*'+name+r':[ \t]*([^\r\n]+)',s)
        return a[0].strip() if len(a)==1 else ''
    def d(k):
        v=val(k)
        return v[:4]+'-'+v[4:6]+'-'+v[6:] if len(v)==8 else ''
    stamps=re.findall(r'<ACCEPTANCE-DATETIME>(\d{14})',s)
    return dict(accession=val('ACCESSION NUMBER'),cik=val('CENTRAL INDEX KEY'),form=val('CONFORMED SUBMISSION TYPE'),
        period=d('CONFORMED PERIOD OF REPORT'),filed=d('FILED AS OF DATE'),accepted_raw=stamps[0] if len(stamps)==1 else '')
def local_time(t):
    if not t:return ''
    return datetime.fromisoformat(t).astimezone(ZoneInfo('America/New_York')).strftime('%Y%m%d%H%M%S')
def review(out,private):
    documents=read(AUDIT/'sec/documents.csv')
    metadata=read(AUDIT/'sec/filings.csv')
    idx={(r.cik,r.accession):r for r in metadata.itertuples() if r.filed<'2025-01-01'}
    pairs=read(AUDIT/'document_pilot/review_queue.csv')
    extra=read(ROOT/'output/restricted_review/no_original_review.csv')
    groups={(r.cik,r.nt):'paired_notice' for r in pairs.itertuples()}
    groups.update({(r.cik,r.annual):'paired_report' for r in pairs.itertuples()})
    groups.update({tuple(k.split('/')):'unmatched_notice' for k in extra.key})
    require(len(groups)==len(documents)==198,'document set')
    records=[]
    for r in documents.itertuples():
        p=ROOT/'data/external/sec/objects'/r.source_sha256
        require(digest(p)==r.source_sha256,'Document drift')
        info=header(p)
        key=(r.cik,r.accession)
        raw=idx.get(key)
        values={k:bool(v and raw and v==getattr(raw,k)) for k,v in info.items() if k!='accepted_raw'}
        stamp=info['accepted_raw']
        clock=bool(stamp and raw and local_time(raw.accepted_raw)==stamp)
        records.append(dict(cik=r.cik,accession=r.accession,sha256=r.source_sha256,group=groups[key],
            **values_to_flags(values),timestamp_present=bool(stamp),clock_agrees=clock,all_header=all(values.values()) and clock,
            reviewer='',decision='',source_evidence='',deadline_source='',coverage_end='',exit_proof=''))
    q=pd.DataFrame(records)
    save(q,private/'review_198.csv')
    totals=q.groupby('group')[[c for c in q if q[c].dtype==bool]].sum()
    save(totals.assign(n=q.groupby('group').size()).reset_index(),out/'document_checks.csv')
    valid=q.set_index(PAIR).all_header
    pairs['clocked_pair']=[bool(valid.loc[r.cik,r.nt] and valid.loc[r.cik,r.annual] and
        idx[(r.cik,r.nt)].period==idx[(r.cik,r.annual)].period and
        ordered_stamps(idx[(r.cik,r.nt)].accepted_raw,idx[(r.cik,r.annual)].accepted_raw)) for r in pairs.itertuples()]
    save(pairs.groupby(['source_consistent','clocked_pair']).size().reset_index(name='pairs'),out/'pair_checks.csv')
    return q
def values_to_flags(v):return {'match_'+k:x for k,x in v.items()}


def draw(universe,size=385):
    """Proportional by five-year era and candidate count. No ranking by success or outcome."""
    d=universe.copy()
    require(d.form.eq('NT 10-K').all() and not d.duplicated(PAIR).any(),'invalid validation frame')
    d['era']=d.notice_year.astype(int)//5*5
    d['evidence_stratum']=np.select([d.original_count=='0',d.original_count=='1'],['none','one'],'multiple_or_unknown')
    keys=['era','evidence_stratum']
    total=d.groupby(keys).size().reset_index(name='population')
    total['ideal']=total.population*size/len(d)
    total['n']=np.maximum(1,np.floor(total.ideal)).astype(int)
    require(len(total)<=size<=len(d),'sampling capacity')
    while total.n.sum()!=size:
        diff=total.ideal-total.n
        if total.n.sum()<size: total.loc[diff[total.n<total.population].idxmax(),'n']+=1
        else:total.loc[diff[total.n>1].idxmin(),'n']-=1
    total['probability']=total.n/total.population
    total['weight']=total.population/total.n
    d['draw_key']=[hashlib.sha256(('S1-20261218|'+c+'/'+a).encode()).hexdigest() for c,a in zip(d.cik,d.accession)]
    d=d.merge(total,on=keys,validate='m:1').sort_values('draw_key')
    s=d[d.groupby(keys).cumcount()<d.n].copy()
    require(len(s)==size,'sample size')
    return s,total

def sample(out,private):
    u=read(AUDIT/'verification/sec_candidates.csv')
    selected,total=draw(u)
    save(total,out/'validation_strata.csv')
    save(selected[PAIR+['era','evidence_stratum','draw_key','probability','weight']],private/'draw.csv')
    candidates=read(AUDIT/'universe/annual_candidates.csv')
    relevant=candidates.merge(selected[PAIR].rename(columns={'accession':'notice_accession'}),on=['cik','notice_accession'],validate='m:1')
    keys=set(selected.cik+'/'+selected.accession)|set(relevant.cik+'/'+relevant.accession)
    cached=read(AUDIT/'sec/documents.csv')
    existing=set(cached.cik+'/'+cached.accession)
    queue=read(AUDIT/'sec/document_requests.csv')
    todo=queue[queue.key.isin(keys-existing)].sort_values('key')
    extra=keys-existing-set(todo.key)
    # Include registered amendments as evidence, without turning them into original filings.
    variants=set(relevant.loc[relevant.form.str.endswith('/A'),'cik']+'/'+relevant.loc[relevant.form.str.endswith('/A'),'accession'])
    supplemental=sorted(extra&variants)
    if supplemental:
        todo=pd.concat([todo,pd.DataFrame([Target('document',k).record() for k in supplemental])],ignore_index=True)
        extra=extra-variants
    save(pd.DataFrame({'unplanned_key':sorted(extra)}),private/'manual_paths.csv')
    sizes={}
    firms={k.split('/')[0] for k in todo.key}
    with zipfile.ZipFile(ROOT/'data/external/public/edgar/submissions.zip') as z:
        for cik in sorted(firms):
            try:obj=json.loads(z.read('CIK'+cik+'.json'))['filings']
            except KeyError:continue
            for block in [obj['recent']]+[json.loads(z.read(q['name'])) for q in obj['files'] if q['name'] in z.NameToInfo]:
                for a,n in zip(block.get('accessionNumber',[]),block.get('size',[])):
                    key=cik+'/'+a
                    if key in keys and isinstance(n,int) and n>0:sizes[key]=n
    todo['listed_bytes']=todo.key.map(sizes)
    directory=private/'batches';directory.mkdir(exist_ok=True)
    batches=[];seq=[];b=0
    def flush():
        nonlocal b,seq
        if not seq:return
        p=directory/f'batch_{len(batches)+1:03}.csv'
        t=pd.DataFrame(seq)
        save(t[['kind','key','url','max_bytes']],p)
        batches.append(dict(batch=p.stem,requests=len(seq),listed_bytes=b,sha256=fingerprint(read_plan(p))))
        seq=[];b=0
    hold=[]
    for row in todo.to_dict('records'):
        n=row['listed_bytes']
        if pd.isna(n) or n>min(int(row['max_bytes']),128*1024**2):
            hold.append(row['key']);continue
        if b+n>128*1024**2 or len(seq)>=40:flush()
        seq.append(row);b+=int(n)
    flush()
    save(pd.DataFrame({'key':hold}),private/'capacity_hold.csv')
    save(pd.DataFrame(batches),out/'batches.csv')
    save(dict(population=len(u),draw=len(selected),originals_and_variants=len(relevant),distinct_targets=len(keys),
              cached=len(keys&existing),manual_paths=len(extra),hold=len(hold),remaining=len(todo),
              listed_bytes=int(todo.listed_bytes.sum()),size_unknown=int(todo.listed_bytes.isna().sum()),
              draw_sha256=digest(private/'draw.csv')),out/'sample.json')
    return selected

def integrate(links,checks,selected,context,panel,out,private):
    from src.features.primary import fit_scores
    facts=read(private/'finance.csv')
    # No legal or financial field may be promoted by the candidate bridge.
    v=read(ROOT/'data/processed/10_validated.csv')
    adjudicated=read(AUDIT/'verification/verified_events.csv')
    require(adjudicated[KEY].is_unique and set(adjudicated[KEY])<=set(v[KEY]),'reviewed subset')
    v=v.merge(adjudicated[[KEY,'public_origin_status','extension_miss']],on=KEY,how='left',validate='1:1',suffixes=('','_review'))
    require(v.FORM_FKEY.str.upper().str.strip().eq('NT 10-K').all() and v[KEY].is_unique,'reviewed population')
    origins=read(AUDIT/'verification/sec_candidates.csv')
    origins=origins[PAIR+['verified_notice','verified_original','strict_prediction','reviewed_deadline','reviewed_pit','reviewed_followup']]
    sec=read(private/'sec_history.csv').merge(origins,on=PAIR,validate='1:1').merge(
        facts,on=PAIR,how='left',validate='1:1').merge(checks[PAIR+['all_header']],on=PAIR,how='left',validate='1:1')
    sec=sec.merge(selected[PAIR+['weight']],on=PAIR,how='left',validate='1:1')
    save(sec,private/'event_evidence.csv')
    mapped=links[[KEY,*PAIR]].dropna(subset=PAIR)
    mapped=mapped[mapped.cik.ne('')].merge(sec,on=PAIR,validate='1:1')
    # The master reviewed ledger owns every approved field. Screen columns have a separate namespace.
    strict=v.merge(origins.rename(columns={'cik':'verified_cik','accession':'notice_accession'}),
                   on=['verified_cik','notice_accession'],how='left',validate='m:1',suffixes=('','_registry'))
    strict=strict.merge(mapped.set_index(KEY).add_prefix('lead_'),left_on=KEY,right_index=True,how='left',validate='1:1')
    strict=strict.merge(context,on=KEY,how='left',validate='1:1')
    scores,_=fit_scores(panel,panel)
    scores[KEY]=panel[KEY]
    strict=strict.merge(scores[[KEY,'M1','C','T','I']].rename(columns={k:'descriptive_'+k for k in ['M1','C','T','I']}),on=KEY,validate='1:1')
    require(len(strict)==len(panel)==7460 and len(sec)==41073,'population loss')
    save(strict,private/'analysis_panel.csv')
    mask=strict.strict_prediction.eq('True') & strict.eligible_strict_prediction.isin(['1','True'])
    require(not mask.any(),'New reviewed evidence requires separate scientific sign-off before opening a cohort')
    save(dict(annual=len(strict),sec=len(sec),leads=len(mapped),checked5=int(sec.screen_complete5.eq('True').sum()),
         mapped5=int(strict.lead_screen_complete5.eq('True').sum()),mapped5_m1=int((strict.descriptive_M1.notna()&strict.lead_screen_complete5.eq('True')).sum()),
         reviewed=int(mask.sum()),confirmed_m1=0,public_forecasts=0),out/'integration.json')

