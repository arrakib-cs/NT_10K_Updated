"""Reconstruct evidence visible at the 385 origins. Never turn missing proof into a timely year."""
from study.evidence import read,table,ROOT,BASE,P,T,A,K,pd,np,require
from phase_next.history import snapshot,stamp,REG
from study.integrate import reviewed_history
from src.utils.core import KEY
def run():
    panel=read(P/'S1_evidence.csv')
    files=read(A/'sec/filings.csv')
    files=files[files.cik.isin(panel.cik)&files.form.isin(REG|{'NT 10-K'})]
    issuers={k:list(g.itertuples()) for k,g in files.groupby('cik')}
    meta={(f.cik,f.accession):f for group in issuers.values() for f in group}
    work=[];checks=[]
    for r in panel.itertuples():
        origin=meta[r.cik,r.accession]
        require(origin.form=='NT 10-K','contamination')
        h=snapshot(origin,issuers[r.cik])
        require(all(str(h[k])==str(getattr(r,k)) for k in ('observed_periods','period_gap','first_observed','no_notice','with_notice','unresolved','ambiguous')),'history drift')
        cutoff=min(origin.filed,origin.accepted_raw[:10]) if h['origin_usable'] else ''
        for f in issuers[r.cik]:
            if not stamp(f) or stamp(f)>=cutoff or not f.period or f.period>=origin.period or f.period>f.filed:continue
            work.append(dict(draw_key=r.draw_key,cik=f.cik,period=f.period,form=f.form,accession=f.accession,
                filed=f.filed,accepted=f.accepted_raw,cutoff=cutoff,meta_sha=f.source_sha256,
                obligation_proof='',regime='',effective_due='',relief_proof='',extension_proof='',continuous_through='',
                classification='',maturity='',reviewer='',signed_on=''))
        # The immutable validated bundle contains no independently approved historical obligations.
        review=reviewed_history(cutoff,origin.period,[]) if cutoff else {}
        for w in ('1','3','5','decay','all'):
            checks.append(dict(draw_key=r.draw_key,window=w,origin=bool(cutoff),observed_count=h['filed_n_'+w],
                        support_share=h['no_nt_share_'+w],reviewed_reliability=review.get(w)))
    ledger=pd.DataFrame(work)
    require((ledger.filed<ledger.cutoff).all() and (ledger.accepted.str[:10]<ledger.cutoff).all(),'leak')
    table(ledger,'history_review_blank',True)
    a=pd.DataFrame(checks)
    table(a,'asof_windows',True)
    table(a.groupby('window').agg(origins=('origin','sum'),n=('support_share','count'),mean_no_notice=('support_share','mean'),
         reviewed=('reviewed_reliability','count')).reset_index(),'asof')
    # Reconcile only lead rows with source text. Use the outcome-free link map, never join on a target.
    local=read(P/'local_commitments.csv')
    s=read(P/'joined_analysis.csv')
    b=s[s.draw_key!=''][[KEY,'draw_key']].merge(local,on=KEY,validate='1:1').merge(panel,on='draw_key',validate='1:1',suffixes=('_local','_S1'))
    rows=[]
    for left,right in [('PART2_B_CHECK','regulatory_box'),('horizon_local','horizon_S1'),('forecast_local','forecast_S1'),('severity_local','severity_S1'),('provided_actual_date','candidate_actual')]:
        x=b[left];y=b[right]
        if right=='regulatory_box':y=y.map({'checked':'1','unchecked':'0'}).fillna('')
        valid=x.ne('') & y.ne('')
        rows.append(dict(field=right,leads=len(x),comparable=int(valid.sum()),agree=int((valid&x.eq(y)).sum()),
                         disagree=int((valid&x.ne(y)).sum()),unknown=int((~valid).sum())))
    table(rows,'lead_checks')
    table(b,'lead_discrepancies',True)
if __name__=='__main__':run()
