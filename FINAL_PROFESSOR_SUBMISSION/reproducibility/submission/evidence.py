"""Independent staging route. An operator-provided pin is mandatory. No automatic promotion."""
from .base import *
from .labels import calendar,conditional,roll,term,date,DAY
from TRUST_SCORE_V2.history import instant,snapshot
import re,argparse
FIELDS='issuer period form original_accession original_filed notice_accession notice_filed filer ordinary relief_due extension_eligible extension_end promise_target voluntary_unique continuous_through competing_date available signed_on reviewer second_reviewer identity_hash calendar_hash filing_hash relief_hash eligibility_hash promise_hash coverage_hash'.split()
def validate(rows,proofs):
    out=[];seen=set();accessions=set()
    def dt(x):return date.fromisoformat(x)
    for r in rows:
        require(set(r)==set(FIELDS),'schema')
        require(r['reviewer'].strip() and r['second_reviewer'].strip() and r['reviewer'].strip().casefold()!=r['second_reviewer'].strip().casefold(),'independence')
        issuer=r['issuer'];p=dt(r['period']);k=(issuer,p)
        require(k not in seen and re.fullmatch(r'[0-9]{10}',issuer),'key');seen.add(k)
        require(r['form'] in ('10-K','10-K405','10KSB','10KSB40') and r['filer'] in ('regular','accelerated','large'),'form or filer')
        require(not r['form'].startswith('10KSB') or r['filer']=='regular','small business')
        for field in ('identity','calendar','filing','coverage','eligibility','relief','promise'):
            if field=='promise' and not r['promise_target']:continue
            require(r[field+'_hash'] in proofs,'proof unavailable')
        for key in ['original','notice']:
            acc=r[key+'_accession']
            require(bool(acc)==bool(r[key+'_filed']),'date accession')
            if acc:
                require(re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc) and acc not in accessions and p<dt(r[key+'_filed']),'accession')
                accessions.add(acc)
        require(r['extension_eligible'] in ('yes','no','unknown') and r['voluntary_unique'] in ('yes','no','unknown'),'tri-state')
        require(1999<=p.year<=2024 and (r['filer']!='large' or p>=date(2005,12,15)) and
                (r['filer']=='regular' or p>=date(2002,12,15)),'unsupported historical class')
        due=calendar(p,term(p,r['filer']))[1]
        require(dt(r['ordinary'])==due,'ordinary mismatch')
        effective=dt(r['relief_due']) if r['relief_due'] else due
        require(effective.year<=2026 and effective>=due and roll(effective)==effective,'relief mismatch')
        nt=dt(r['notice_filed']) if r['notice_filed'] else None
        act=dt(r['original_filed']) if r['original_filed'] else None
        end=dt(r['continuous_through'])
        require(end>=p and (not act or act<=end) and (not nt or end>=nt),'coverage')
        if nt and act:require(nt<=act,'sequence')
        if r['extension_eligible']=='yes':
            require(nt and conditional(effective,nt,True)==dt(r['extension_end']),'conditional deadline')
        else:require(not r['extension_end'],'unverified extension')
        if r['voluntary_unique']=='yes':require(nt and dt(r['promise_target'])>=nt,'promise target')
        if r['competing_date']:require(p<dt(r['competing_date'])<=end and not act,'exit chronology')
        available=instant(r['available'])
        require(available.date()<=dt(r['signed_on'])<=date.today(),'review date')
        for dim,bound in [('T1',due),('T2',dt(r['extension_end']) if r['extension_eligible']=='yes' else None),
                       ('T3',dt(r['promise_target']) if r['voluntary_unique']=='yes' else None)]:
            if not bound:continue
            success=bool(act and act<=bound)
            if not success and end<bound:continue
            if r['competing_date'] and dt(r['competing_date'])<=bound:continue
            # Date-only maturity uses the next calendar day. Approval of legal cutoffs is external.
            mature=(act if success else bound)+DAY
            stamp=mature.isoformat()+'T00:00:00-05:00'
            require(instant(stamp)<=available,'premature evidence')
            out.append(dict(issuer=issuer,period=p.isoformat(),dimension=dim,outcome=int(success),signed=True,
                extension_eligible=r['extension_eligible']=='yes',voluntary_unique=r['voluntary_unique']=='yes',
                matured=stamp,available=r['available'],complete_observation=True))
    return out
def run():
    path=P/'review_staging';path.mkdir(exist_ok=True)
    pd.DataFrame(columns=FIELDS).to_csv(path/'obligations_blank.csv',index=False)
    pd.DataFrame(columns=['issuer','period','public_origin','complete','register_hash']).to_csv(path/'origins_blank.csv',index=False)
    x=read(S/'private/history_review_blank.csv')
    require(x.classification.eq('').all(),'new evidence must be released separately')
    save([dict(dimension=k,eligible=0,successes=0,rate=None,unknown_origins=385,overlap_known=False,composite_available=0) for k in ('T1','T2','T3')],'verified_support')
def stage(pin):
    path=P/'review_staging'
    manifest=path/'approved.json'
    require(re.fullmatch('[0-9a-f]{64}',pin) and pin==digest(manifest),'wrong approval pin')
    policy=json.loads(manifest.read_text())
    require(policy['purpose']=='review_only' and policy['independent_signatures_checked'] is True,'no signoff')
    for k in ['obligations.csv','origins.csv']:
        require(digest(path/k)==policy[k],'hash mismatch')
    proofs={digest(p) for p in (path/'proofs').glob('*') if p.is_file() and p.resolve()==p}
    rows=validate(read(path/'obligations.csv').to_dict('records'),proofs)
    origins=read(path/'origins.csv')
    require(not origins.duplicated(['issuer','period','public_origin']).any(),'duplicate origin')
    reports=[]
    for r in origins.itertuples():
        require(r.complete in ('yes','no') and r.register_hash in proofs and instant(r.public_origin).date()>date.fromisoformat(r.period),'origin')
        for s in snapshot(rows,r.issuer,r.public_origin,r.period,r.complete=='yes'):
            reports.append(dict(issuer=r.issuer,period=r.period,origin=r.public_origin,**s))
    require(reports,'no origins')
    pd.DataFrame(reports).to_csv(path/('staged_'+pin+'.csv'),index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pin',required=True);stage(p.parse_args().pin)

