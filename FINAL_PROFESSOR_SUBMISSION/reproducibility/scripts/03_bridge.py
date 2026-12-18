"""Separate population counts and high-specificity two-filing leads. Never promote an identity."""
from collections import Counter, defaultdict
from pathlib import Path
import re, sys, json
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.data.linkage import norm
from src.utils.core import AUDIT, INTERIM, TABLES, KEY, require, strings, save
from src.data.sec_transport import Target, fingerprint
from src.data.evidence import FORMS

def clean(x):
    return re.sub(r'[^a-z0-9]','',norm(x))


def screen(data,index,annual,events):
    nts=defaultdict(list)
    yearends=defaultdict(list)
    detail={(r.cik,r.accession):r for r in events.itertuples()}
    for r in index.itertuples():
        nts[r.filed].append(r)
    for r in annual.itertuples():
        if r.form in FORMS:yearends[r.cik,r.filed,r.form].append(r)
    links=[]
    for r in data.itertuples():
        candidates=[i for i in nts[r.notice_date] if clean(i.name) and clean(i.name)==clean(r.NAME)]
        pairs=[(i,a) for i in candidates for a in yearends.get((i.cik,r.provided_actual_date,r.AC_FORM_FKEY),())]
        rec=dict(source_record_id=r.source_record_id,gvkey=r.gvkey,notice_date=r.notice_date,
            observed_name_date_hits=len(candidates),pair_count=len(pairs),candidate_cik='',nt='',annual='',
            source_period=r.report_period,sec_period='',original_metadata='',status='no_same_name_date',
            contradictory_firm=False,competing_firm=False,reused_accession=False)
        if len(candidates):rec.update(status='name_date_only')
        if len(pairs)>1:rec.update(status='multiple_pairs')
        if len(pairs)==1:
            i,a=pairs[0]
            m=detail.get((i.cik,i.accession))
            status='two_index_lead'
            if m and m.period:
                if m.period!=r.report_period: status='period_conflict'
                elif m.original_accession and m.original_accession!=a.accession:status='different_original'
                elif m.original_accession==a.accession and m.accepted_utc and m.original_accepted_utc:
                    status='two_index_period_clock_lead' if m.original_accepted_utc>m.accepted_utc else 'clock_conflict'
                else:status='period_only_lead'
            rec.update(status=status,candidate_cik=i.cik,nt=i.accession,annual=a.accession,
                sec_period=m.period if m else '',original_metadata=m.original_accession if m else '')
        links.append(rec)
    d=pd.DataFrame(links)
    paired=d[d.pair_count.eq(1)]
    d.loc[paired.index,'contradictory_firm']=paired.groupby('gvkey').candidate_cik.transform('nunique').gt(1)
    d.loc[paired.index,'competing_firm']=paired.groupby('candidate_cik').gvkey.transform('nunique').gt(1)
    d.loc[paired.index,'reused_accession']=paired.nt.duplicated(keep=False)|paired.annual.duplicated(keep=False)
    return d


def run():
    section=AUDIT/'universe'
    dest=AUDIT/'bridge'
    data=strings(INTERIM/'01_nt10k_inventory.csv')
    ix=strings(AUDIT/'sec/universe.csv')
    events=strings(section/'events.csv')
    annual=strings(section/'annual_index.csv')
    require(ix.form.eq('NT 10-K').all() and data.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'Wrong population')
    ledger=screen(data,ix,annual,events)
    require(ledger[KEY].tolist()==data[KEY].tolist(),'Key loss')
    save(ledger,dest/'candidate_pairs.csv')
    clean_pairs=ledger[ledger.status.str.endswith('lead')&~ledger[['reused_accession','contradictory_firm','competing_firm']].any(axis=1)]
    incident=ix.drop_duplicates(['cik','accession']).copy()
    incident['year']=incident.filed.str[:4]
    accepted_keys=set(zip(clean_pairs.candidate_cik,clean_pairs.nt))
    incident['two_file_candidate']=[k in accepted_keys for k in zip(incident.cik,incident.accession)]
    require(incident.two_file_candidate.sum()==len(clean_pairs),'Issuer-accession reuse')
    annual_counts=[]
    for y in range(2000,2025):
        src=data.notice_date.str[:4].eq(str(y))
        cohort=incident.loc[incident.year.eq(str(y))]
        annual_counts.append(dict(year=y,supplied=int(src.sum()),indexed_keys=len(cohort),issuers=cohort.cik.nunique(),
            two_file_candidates=int(cohort.two_file_candidate.sum()),other_indexed=int((~cohort.two_file_candidate).sum())))
    save(pd.DataFrame(annual_counts),TABLES/'03_public_population.csv')
    save(incident.loc[~incident.two_file_candidate],dest/'other_indexed.csv')
    # Two per calendar year sorted by a deterministic hash. No confirmation of identity is implied.
    from hashlib import sha256
    pick=clean_pairs.copy()
    pick['sample_key']=pick.nt.map(lambda x:sha256(('104729'+x).encode()).hexdigest())
    take=pick.sort_values('sample_key').groupby(pick.notice_date.str[:4]).head(2)
    plan=[]
    for r in take.itertuples():
        plan.extend(Target('document',r.candidate_cik+'/'+key) for key in [r.nt,r.annual])
    save(pd.DataFrame([x.record() for x in plan],columns=['kind','key','url','max_bytes']),dest/'document_sample.csv')
    summary=dict(indexed_keys=len(incident),issuers=incident.cik.nunique(),source_rows=len(ledger),statuses=ledger.status.value_counts().to_dict(),
        unique_screen=len(clean_pairs),firm_leads=clean_pairs.gvkey.nunique(),other_indexed=int((~incident.two_file_candidate).sum()),
        verified=0,sample_targets=len(plan),plan_sha256=fingerprint(plan),warning='Source-conditioned leads only. No automated issuer decisions, nonfiling or omission claims.')
    save(summary,dest/'summary.json')
    print(summary)

if __name__=='__main__':run()
