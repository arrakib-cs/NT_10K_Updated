"""Verified annual opportunities only. Keep each clock and denominator independent."""
from .common import *
from .language import extract
from datetime import date,datetime,timezone
from scipy.stats import beta
from scipy.optimize import minimize
from scipy.special import betaln
from src.features.primary import anniversary
DIM=['T1','T2','T3']
def instant(x):
    t=datetime.fromisoformat(x)
    require(t.tzinfo is not None,'UTC offset missing')
    return t.astimezone(timezone.utc)
def eligible(rows,issuer,origin,period):
    if not origin or not period:return []
    now=instant(origin)
    good=[]
    for r in rows:
        if r['issuer']!=issuer or r['period']>=period or not r.get('signed') is True:continue
        if not (r.get('available') and r.get('matured') and instant(r['available'])<now and instant(r['matured'])<now):continue
        if r['dimension'] not in DIM or r['outcome'] not in (0,1):continue
        if r['dimension']=='T2' and r.get('extension_eligible') is not True:continue
        if r['dimension']=='T3' and r.get('voluntary_unique') is not True:continue
        if not r.get('complete_observation') is True:continue
        require(instant(r['matured'])<=instant(r['available']),'inconsistent maturity')
        good.append(r)
    require(len(good)==len({(x['dimension'],x['period']) for x in good}),'duplicate opportunities')
    return good
def snapshot(rows,issuer,origin,period,complete=False):
    good=eligible(rows,issuer,origin,period)
    result=[]
    for w in CFG['reporting_windows']:
        now=instant(origin).date() if origin else None
        target=[r for r in good if not w.isdigit() or instant(r['matured']).date()>=anniversary(now,int(w))]
        v=dict(window=w,complete=complete,origin_known=bool(origin),periods=len(set(r['period'] for r in target)),
               shared_periods=sum(sum(r['period']==p for r in target)>1 for p in set(r['period'] for r in target)))
        for k in DIM:
            q=[r for r in target if r['dimension']==k];n=len(q)
            wt=[2**(-(now-instant(r['matured']).date()).days/CFG['decay_days']) if w=='decay' else 1. for r in q]
            total=sum(wt);wins=sum(t['outcome'] for t in q)
            rate=sum(a*b['outcome'] for a,b in zip(wt,q))/total if n else np.nan
            v.update({k:rate,k+'_n':n,k+'_success':wins,k+'_neff':total**2/np.dot(wt,wt) if n else 0,
                k+'_low':beta.ppf(.025,wins+.5,n-wins+.5) if n and w!='decay' else np.nan,
                k+'_high':beta.ppf(.975,wins+.5,n-wins+.5) if n and w!='decay' else np.nan})
        v['T']=np.mean([v[k] for k in DIM]) if complete else np.nan
        result.append(v)
    return result
def learn_prior(rows,training_issuers,cutoff,period,dim):
    """Pool each unique signed training opportunity once per dimension."""
    cells=[]
    for issuer in sorted(set(training_issuers)):
        q=[r for r in eligible(rows,issuer,cutoff,period) if r['dimension']==dim]
        if q:cells.append((sum(r['outcome'] for r in q),len(q)))
    if len(cells)<3 or max(n for s,n in cells)<2:return None
    s,n=np.array(cells).T
    if s.sum() in [0,n.sum()]:return None
    def obj(x):
        a,b=np.exp(x)
        return -np.sum(betaln(a+s,b+n-s)-betaln(a,b))
    fit=minimize(obj,np.zeros(2),bounds=[(-8,10)]*2)
    return np.exp(fit.x) if fit.success and min(fit.x)>-7.99 and max(fit.x)<9.99 else None
def smooth(s,n,prior):
    require(0<=s<=n,'invalid count')
    return (s+prior[0])/(n+sum(prior)) if n and prior is not None else np.nan
def verified_fulfillment(target,actual,approved):
    if not approved or not target or not actual:return None,None
    delta=(date.fromisoformat(actual)-date.fromisoformat(target)).days
    return int(delta<=0),delta
def run():
    d=read(S/'private/document_inspection.csv')
    panel=read(S/'private/sample_panel.csv')
    meta=read(ROOT/'output/audit/sec/filings.csv').set_index(['cik','accession'],verify_integrity=True)
    require(len(d)==847 and len(panel)==385 and panel.reviewed.eq('False').all(),'S1 revision required')
    require(not read(S/'private/history_review_blank.csv').classification.ne('').any(),'review evidence changed')
    out=[];spans=[];history=[];ratings=[]
    for r in panel.itertuples():
        g=d[(d.cik==r.cik)&(d.notice_accession==r.accession)]
        a=g[g.role.str.startswith('notice')]
        require(a.form.isin(['NT 10-K','NT 10-K/A']).all() and a.role.eq('notice').sum()==1,'wrong population')
        stamp=meta.loc[(r.cik,r.accession)].accepted_raw
        h=snapshot([],r.cik,stamp,r.period)
        history.extend([dict(draw_key=r.draw_key,**row) for row in h])
        for item in a.itertuples():
            text=item.candidate_narrative
            grade,evidence,statements=extract(text,item.filed)
            ratings.append(dict(draw_key=r.draw_key,role=item.role,**grade))
            spans.extend((item.accession,*s) for s in evidence)
            multiple=len(statements)>1
            for j,event in enumerate([dict(kind='Part_II',quote=item.part_ii_evidence)]+(statements or [dict(kind='no_detected_claim' if text else 'unusable',quote='')])):
                proposed=event.get('candidate_date','')
                # Never resolve a revision, negation or ambiguous statement by arbitrary ordering.
                comparable=bool(proposed and r.candidate_actual and len(a)==1 and not multiple and
                     event['kind'] in ('expectation','explicit') and not event.get('conditional') and not event.get('rule_wording'))
                delta=(date.fromisoformat(r.candidate_actual)-date.fromisoformat(proposed)).days if comparable else None
                out.append(dict(cik=r.cik,notice_accession=r.accession,source_accession=item.accession,
                    sequence=j,role=item.role,document_sha=item.document_sha,section_sha=sha(text if j else item.part_ii_evidence),
                    period=r.period,notice_filed=r.notice_date,notice_acceptance_metadata=stamp,public_time='',
                    source_filed=item.filed,source_accepted=meta.loc[(r.cik,item.accession)].accepted_raw,
                    raw_clock=item.stamp,statutory_due='',extension_end='',extension_eligible='unknown',
                    regulatory_box=item.part_ii_box,has_notice_amendment=len(a)>1,chain_amended=r.amended,
                    multiple=multiple,revision_status='review_required' if len(a)>1 else 'no_notice_amendment_located',
                    candidate_original=r.annual_candidate,candidate_actual=r.candidate_actual,
                    provisional_days=delta,provisional_by_target=int(delta<=0) if delta is not None else None,
                    verified_actual='',verified_fulfilled='',verified_days='',unresolved=True,
                    prior_matured_n=h[3]['T3_n'],prior_fulfillment=h[3]['T3'],**event))
    x=pd.DataFrame(out)
    require(not x.duplicated(['cik','source_accession','sequence']).any(),'claim key')
    save(x,'commitments',True);save(history,'history',True);save(ratings,'S1_ratings',True)
    save(pd.DataFrame(spans,columns=['accession','signal','start','end','quote']),'S1_spans',True)
    save(x.groupby(['role','kind']).agg(rows=('kind','size'),distinct_notices=('notice_accession','nunique'),
        dated=('candidate_date',lambda t:t.fillna('').ne('').sum()),comparable=('provisional_days','count'),
        by_target=('provisional_by_target','sum'),unresolved=('unresolved','sum')).reset_index(),'commitment_flow')
    save(pd.DataFrame(history).groupby('window').agg(n=('window','size'),complete=('complete','sum'),observed_T1=('T1','count'),
        observed_T2=('T2','count'),observed_T3=('T3','count'),overlap=('shared_periods','sum'),T=('T','count')).reset_index(),'history_coverage')
    save(pd.DataFrame(ratings).query("role=='notice'")[ITEMS+['C','I']].describe().T.rename_axis('item').reset_index(),'S1_support')
if __name__=='__main__':run()

