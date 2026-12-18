"""Notice-first record linkage, with explicit distinction between leads and evidence."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import re
import unicodedata
import pandas as pd

from src.data.evidence import ACC, FORMS, HEX, bundle, cik, day, instant, templates
from src.utils.core import ROOT, AUDIT, INTERIM, KEY, digest, require, save, strings

SEC=AUDIT/'sec'
OUT=AUDIT/'linkage'
HINTS=ROOT/'data/reference/sec_historical_name_candidates.csv'
HINT_HASH='fa81c0d4f7d283916650d2fc53955b7e6b3145fd29789e044df32f378e7827f9'
PROOFS={'dated_regulatory_link','licensed_dated_crosswalk','issuer_document_chain'}
TRANSITIONS={'10-KT','10-KT405','10KT405','10-KT/A','10-KT405/A'}
ANNUALS=FORMS|TRANSITIONS|{f+'/A' for f in FORMS}
NOTICES={'NT 10-K','NT 10-K/A'}


def norm(value):
    return ' '.join(unicodedata.normalize('NFKC',str(value)).casefold().split())


def dated_proof(d,ids,names):
    current=[r for r in ids if r.valid_from<=d.notice_date<=r.valid_to]
    if len(current)!=1:
        return None,'no_dated_identity' if not current else 'overlapping_identity'
    m=current[0]
    if m.proof_kind not in PROOFS or norm(m.source_name)!=norm(d.NAME):
        return None,'identity_evidence_conflict'
    # Both the specific SEC name and any discrepancy with the raw name are reviewed.
    history=[n for n in names.get(m.cik,[]) if (not n.from_date or n.from_date<=d.notice_date)
             and (not n.to_date or d.notice_date<=n.to_date)]
    dated=[n for n in history if n.from_date or n.to_date]
    if {norm(n.name) for n in (dated or history)}!={norm(m.sec_name)}:
        return None,'name_history_unconfirmed'
    return m,'dated_mapping_and_name_evidence'


def reference_leads(d):
    if not HINTS.is_file():
        return {},{'status':'optional historical leads absent'}
    require(digest(HINTS)==HINT_HASH,'Review new lead source before use')
    leads=strings(HINTS)
    dates=set(zip(d.gvkey,d.notice_date))
    hits={}
    rows=[]
    for r in leads.itertuples():
        if norm(r.SEC_FORM)!='nt 10-k':
            continue
        issuer=cik(r.SEC_CIK_CANDIDATE)
        url=re.fullmatch(r'https://www\.sec\.gov/Archives/edgar/data/(\d+)/(\d{10}-\d{2}-\d{6})\.txt',r.SEC_DOCUMENT_URL)
        ok=bool(url and cik(url[1])==issuer)
        key=(r.gvkey,r.SEC_NT_DATE)
        if ok and key in dates:
            hits.setdefault(key,set()).add(issuer)
        rows.append([r.gvkey,issuer,r.SEC_NT_DATE,ok,key in dates,r.STATUS,'lead_only'])
    frame=pd.DataFrame(rows,columns=['gvkey','candidate_cik','filed','path_consistent','local_firm_day','archive_status','use'])
    save(frame,OUT/'historical_leads.csv')
    return hits,dict(source_sha256=HINT_HASH,records=len(frame),firms=frame.gvkey.nunique(),
        candidate_ciks=frame.candidate_cik.nunique(),exact_firm_days=len(hits),consistent_paths=int(frame.path_consistent.sum()))


def by(rows,key):
    groups={}
    for r in rows.itertuples(index=False):
        groups.setdefault(getattr(r,key),[]).append(r)
    return groups


def chronology(f):
    try:
        stamp=instant(f.accepted_raw)
        filing=day(f.filed)
        local=stamp.astimezone(ZoneInfo('America/New_York'))
        require(filing-timedelta(days=7)<=local.date()<=filing and stamp<=datetime.now(timezone.utc),
                'Acceptance date conflict')
        return stamp
    except (TypeError,ValueError):
        return None


def reconcile(d,identities,filings,names,universe,decisions,hints=None):
    require(d[KEY].is_unique and d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'Invalid candidate population')
    require(set(decisions[KEY])<=set(d[KEY]),'Orphan decision')
    require(set(identities.gvkey)<=set(d.gvkey),'Mapping outside candidate population')
    require(universe.form.eq('NT 10-K').all(),'Only annual notices in index comparison')
    hints=hints or {}
    links=by(identities,'gvkey')
    versions=by(names,'cik')
    accepted={r.source_record_id:r for r in decisions.itertuples()}
    for x in filings.itertuples():
        require(cik(x.cik)==x.cik and ACC.fullmatch(x.accession),'Malformed staged accession or CIK')
        day(x.filed)
        if x.period: day(x.period)
    staged=by(filings,'cik')
    counts=Counter(filings.accession)
    reverse=by(identities,'cik')
    index=by(universe,'accession')
    repeated=d.duplicated(['gvkey','report_period'],keep=False)
    business=Counter(zip(d.gvkey,d.notice_date,d.report_period))
    hints_by_day=by(universe,'filed')
    records=[]
    for row,repeat in zip(d.itertuples(index=False),repeated,strict=True):
        rid=row.source_record_id
        key=(row.gvkey,row.notice_date)
        pool=hints_by_day.get(row.notice_date,[])
        lead={r.cik for r in pool if norm(r.name)==norm(row.NAME)}
        lead.update(hints.get(key,set()))
        rec=dict(source_record_id=rid,confidence='unlinked',exception='',verified_cik='',notice_accession='',
                 annual_accession='',notice_accepted_utc='',annual_accepted_utc='',actual_filing_date='',
                 inferred_annual_form='',candidate_notices='',candidate_originals='',unverified_ciks='|'.join(sorted(lead)),
                 notice_amendments=0,annual_amendments=0,transitions=0,duplicate_local=int(repeat),
                 duplicate_sec=0,original_match='not_evaluated',mapping_cik='',identity_valid_to='',reviewer='',identity_reviewer='')
        source_flags=[]
        if repeat: source_flags.append('repeated_firm_period')
        if business[(*key,row.report_period)]>1: source_flags.append('repeated_notice_key')
        if row.AC_FORM_FKEY.endswith('/A'): source_flags.append('amended_report')
        if row.AC_FORM_FKEY in TRANSITIONS: source_flags.append('transition_report')
        if row.AC_FORM_FKEY in FORMS-{'10-K'}: source_flags.append('historical_form')
        if not row.provided_actual_date: source_flags.append('missing_actual')
        elif row.provided_actual_date<row.notice_date: source_flags.append('actual_before_notice')
        elif row.provided_actual_date==row.notice_date: source_flags.append('same_day_review_clock')
        if row.report_period>row.notice_date: source_flags.append('period_after_notice')
        rec.update(source_match_flags='|'.join(source_flags),identity_proof_sha256='',name_proof_sha256='',
                   decision_proof_sha256='',notice_document_sha256='',annual_document_sha256='')
        records.append(rec)
        link,status=dated_proof(row,links.get(row.gvkey,[]),versions)
        if not link:
            rec.update(exception=status,confidence='lead_only' if lead else 'unlinked')
            continue
        if any(other.gvkey!=row.gvkey and other.valid_from<=row.notice_date<=other.valid_to for other in reverse[link.cik]):
            rec.update(confidence='conflict',exception='concurrent_issuer_links')
            continue
        # Stop at the first discontinuity in either mapping direction, even a short overlap.
        stop=day(link.valid_to)
        for other in links[row.gvkey]+reverse[link.cik]:
            if row.notice_date<other.valid_from<=link.valid_to:
                stop=min(stop,day(other.valid_from)-timedelta(days=1))
        rec.update(mapping_cik=link.cik,identity_valid_to=stop.isoformat(),
                   identity_reviewer=link.reviewer,identity_proof_sha256=getattr(link,'proof_sha256',''),
                   name_proof_sha256=getattr(link,'name_proof_sha256',''),confidence='issuer_only')
        fs=staged.get(link.cik,[])
        group=[f for f in fs if f.period==row.report_period and f.period]
        notices=[f for f in group if f.form=='NT 10-K']
        same=[f for f in notices if f.filed==row.notice_date]
        annual=[f for f in group if f.form in FORMS]
        rec.update(candidate_notices='|'.join(sorted(f.accession for f in same)),
            candidate_originals='|'.join(sorted(f.accession for f in annual)),
            notice_amendments=sum(f.form=='NT 10-K/A' for f in group),
            annual_amendments=sum(f.form in ANNUALS and f.form.endswith('/A') for f in group),
            transitions=sum(f.form in TRANSITIONS for f in group),duplicate_sec=int(len(notices)>1))
        if not same:
            rec.update(exception='missing_period_or_notice')
            continue
        if any(not x.period and x.form in ANNUALS|NOTICES and
               (x.filed==row.provided_actual_date or row.report_period<=x.filed<=link.valid_to) for x in fs):
            rec.update(exception='relevant_period_missing')
            continue
        if not annual and rec['annual_amendments']:
            rec.update(exception='orphan_annual_amendment')
            continue
        if business[(*key,row.report_period)]>1 or repeat or len(notices)>1 or len(annual)>1 or rec['transitions']:
            rec.update(exception='duplicate_or_transition_review',confidence='conflict')
            continue
        nt=same[0]
        ix=index.get(nt.accession,[])
        if len(ix)!=1 or ix[0].cik!=nt.cik or ix[0].filed!=nt.filed or counts[nt.accession]!=1 or nt.document_status=='duplicate_accession':
            rec.update(exception='index_or_accession_conflict')
            continue
        if day(row.report_period)>day(row.notice_date) or not chronology(nt):
            rec.update(exception='notice_timing_conflict')
            continue
        if str(nt.history_complete).lower()!='true':
            rec.update(exception='incomplete_history')
            continue
        f=annual[0] if annual else None
        if f:
            stamp=chronology(f)
            if (not stamp or stamp<=chronology(nt) or f.filed<nt.filed or counts[f.accession]!=1
                or f.document_status=='duplicate_accession' or not link.valid_from<=f.filed<=rec['identity_valid_to']):
                rec.update(exception='annual_order_identity_or_accession_conflict',original_match='review')
                continue
            rec['original_match']='agrees' if (f.form==row.AC_FORM_FKEY and f.filed==row.provided_actual_date) else 'disagrees'
            rec['inferred_annual_form']=f.form
        rec.update(confidence='metadata_only',exception='pending_document_review' if f else 'unresolved_annual')
        review=accepted.get(rid)
        if not review:
            continue
        require(review.decision==('original' if f else 'open') and review.notice_accession==nt.accession
                and review.annual_accession==(f.accession if f else ''),'Review does not identify the unique originals')
        if 'reviewed_at' in decisions.attrs:
            asof=decisions.attrs['reviewed_at']
            require(chronology(nt)<=asof and (not f or stamp<=asof),'Review predates filing evidence')
        for source in [nt]+([f] if f else []):
            local=chronology(source).astimezone(ZoneInfo('America/New_York'))
            require(source.document_status=='matched' and
                    local.strftime('%Y%m%d%H%M%S')==source.document_accepted_raw,
                    'Header acceptance disagrees or is missing, review source clock')
        require(HEX.fullmatch(nt.document_sha256) and review.notice_sha256==nt.document_sha256 and
                review.annual_sha256==(f.document_sha256 if f else '') and
                (not f or HEX.fullmatch(f.document_sha256)), 'Unverified document fingerprint')
        rec.update(verified_cik=nt.cik,notice_accession=nt.accession,notice_accepted_utc=chronology(nt).isoformat(),
                   reviewer=review.reviewer,decision_proof_sha256=getattr(review,'proof_sha256',''),
                   notice_document_sha256=review.notice_sha256,annual_document_sha256=review.annual_sha256,
                   confidence='verified_open',exception='unresolved_annual')
        if f:
            rec.update(annual_accession=f.accession,annual_accepted_utc=stamp.isoformat(),actual_filing_date=f.filed,
                    confidence='verified_original',exception='source_match_corrected' if rec['original_match']=='disagrees' else '')
    result=pd.DataFrame(records)
    require(set(accepted)==set(result.loc[result.verified_cik.ne(''),KEY]),'Unresolved or contradictory adjudication')
    used=pd.concat([result.notice_accession,result.annual_accession])
    require(used[used.ne('')].is_unique,'Reused accession')
    return result


def annual_history(path):
    """Stream all SEC rows for duplicate checks and keep only annual context in memory."""
    cols=['cik','form','period','filed','accession','accepted_raw','history_complete',
          'document_status','document_sha256','document_accepted_raw']
    retained=[]
    seen=set()
    duplicates=set()
    with pd.read_csv(path,dtype=str,usecols=cols,keep_default_na=False,chunksize=50000) as chunks:
        for part in chunks:
            for accession in part.accession:
                if accession in seen: duplicates.add(accession)
                seen.add(accession)
            block=part.loc[part.form.isin(ANNUALS|NOTICES)]
            if len(block): retained.append(block)
    filings=pd.concat(retained,ignore_index=True) if retained else pd.DataFrame(columns=cols)
    filings.loc[filings.accession.isin(duplicates),'document_status']='duplicate_accession'
    return filings


def run():
    templates()
    records=bundle()
    d=strings(INTERIM/'01_nt10k_inventory.csv')
    filings=annual_history(SEC/'filings.csv')
    names,index=[strings(SEC/(f+'.csv')) for f in ['names','universe']]
    hints,evidence=reference_leads(d)
    links=reconcile(d,records['identity'],filings,names,index,records['decisions'],hints)
    save(links,INTERIM/'03_linkage.csv')
    m=d[[KEY,'gvkey','NAME','notice_date','report_period','AC_FORM_FKEY','provided_actual_date']].merge(
          links,on=KEY,validate='1:1')
    save(m.loc[m.exception.ne('')|m.source_match_flags.ne('')],OUT/'exceptions.csv')
    save(m.loc[m.source_match_flags.ne('')],OUT/'vendor_match_review.csv')
    # An unmatched index entry is not proof of omission unless the universe and identity are known.
    known=set(links.notice_accession)-{''}
    index['in_freeze_verified']=index.accession.isin(known)
    index['duplicate_accession']=index.accession.duplicated(keep=False)
    scope=index.loc[~index.in_freeze_verified].copy()
    pairs=set(zip(m.mapping_cik,m.notice_date))
    notice=[x for x in filings.itertuples() if x.form=='NT 10-K']
    details={(x.cik,x.accession):x for x in notice}
    originals=set((x.cik,x.period) for x in filings.itertuples() if x.form in FORMS and x.period)
    def classify(r):
        x=details.get((r.cik,r.accession))
        if r.duplicate_accession or not x or not x.period or x.filed!=r.filed or str(x.history_complete).lower()!='true':
            return 'incomplete_source'
        if (r.cik,r.filed) in pairs: return 'local_event_requires_review'
        return 'possible_omission_no_original_seen' if (r.cik,x.period) not in originals else 'possible_omission_original_seen'
    scope['status']=[classify(r) for r in scope.itertuples()]
    save(scope,OUT/'unmatched_universe.csv')
    # One record per observed firm, date interval and exact source name. No inferred valid-through dates.
    queue=m.groupby(['gvkey','NAME'],as_index=False).agg(first_observed=('notice_date','min'),
        last_observed=('notice_date','max'),candidates=(KEY,'size'),mapped=('mapping_cik',lambda s:s.ne('').sum()),
        hints=('unverified_ciks',lambda a:'|'.join(sorted(set('|'.join(a).split('|'))-{''}))))
    save(queue,OUT/'identity_review.csv')
    summary=dict(candidates=len(m),firms=m.gvkey.nunique(),names=len(queue),firms_with_name_changes=int(queue.gvkey.duplicated(keep=False).groupby(queue.gvkey).any().sum()),
        historical_leads=evidence,confidence=links.confidence.value_counts().to_dict(),exceptions=links.exception.value_counts().to_dict(),
        verified=int(links.notice_accession.ne('').sum()),originals=int(links.annual_accession.ne('').sum()),
        source_flags=dict(Counter(flag for flags in links.source_match_flags for flag in flags.split('|') if flag)),
        source_review=int(links.source_match_flags.ne('').sum()),
        mismatched=int(links.original_match.eq('disagrees').sum()),index_notices=len(index),unmatched_index=len(scope),
        unlinked_scope='indeterminate until full intake' if index.empty else 'review unmatched index candidates')
    save(summary,OUT/'summary.json')
    print(summary)
