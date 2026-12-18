"""Compile open review queues without constructing signed answers."""
from .core import *
def run():
    x=read(S/'private/sample_panel.csv')
    require(x.accession.nunique()==len(x) and x.review_status.eq('awaiting_independent_review').all(),'review state changed')
    # Preserve the probability design and blind reviewers to model output.
    keys=['cik','accession','notice_date','period','notice_sha','annual_candidate']
    keep=x[keys].copy()
    keep['review_order']=keep.accession.map(lambda a:sha(str(SEED)+a))
    fields=['issuer_continuity','period_source','original_accession_reviewed','original_public_time','amendment_effect','status_as_of','status_source','rule_version','ordinary_due','closure_source','relief_evidence','notice_deadline','eligibility_evidence','extension_due','verified_original_date','end_of_followup','competing_event','competing_date','reviewer_code','declaration_reference','evidence_sha256','adjudication']
    for k in fields:keep[k]=''
    queue=V/'review'/'legal';queue.mkdir(exist_ok=True)
    # Never edit a return. Only initialize blank forms or compare their content.
    for role in ['A','B']:
        blank=keep.sort_values('review_order',ascending=role=='A').drop(columns=['review_order'])
        path=queue/(role+'_blank.csv')
        if not path.exists():save(blank,path.stem,queue)
        require(read(path).equals(blank.reset_index(drop=True)),'legal form altered')
    put(x.groupby(['era','evidence_stratum'],dropna=False).agg(n=('accession','size'),no_original=('no_original',lambda z:z.eq('True').sum()),pairs=('pair_screen',lambda z:z.eq('True').sum()),complete_history=('complete_coverage',lambda z:z.eq('True').sum()),reviewed=('reviewed',lambda z:z.eq('True').sum())).reset_index(),'review_strata',3)
    for k in ['amendments','sample_flow','history_coverage','asof','roa']:
        put(read(S/'tables'/(k+'.csv')),'S1_'+k,3)
    note(3,'Review_instructions.md',"""# Annual obligations and source review

The 385-probability-sample rows include every difficult or missing case. S1_sample_flow contains design-weighted estimates. Four singleton strata prevent an ordinary design-based variance estimate. Keep the six evaluation leads separate. The S1 tables replay preserved source diagnostics. The new review_strata table counts the audited frame directly.

Have independent reviewers complete separate local copies of the two legal forms. Use the public filing and its original accession, verify the historical issuer and period, inspect the header, amendment chain, original public availability and acceptance time. Cite the precise contemporaneous class evidence and rule, holiday or closure treatment, relief and notification conditions. A mark in Part II alone cannot prove eligibility. Record the decision, source hash, declaration and any conflicting evidence. Reconcile disagreements before any signed ingestion. A lead requires an observation end, event date and exit reason if the original is absent. Do not infer nonfiling from an incomplete search.

Assess each historical annual obligation separately. The supporting register has 379 usable origins. Only 339 have any five-year support. A period with no visible NT does not prove timely compliance. No signed ordinary or extension history is available. The project must resolve these gaps before claiming coverage of ordinary years.

The archived financial diagnostic counts 142 extreme ratio screens above the 1,000 threshold among 414 very small asset cases. Review denominator scale and the source units before winsorization. Require matching consolidated entities, period, units, currency, prior public timestamps, accession versions, restatement flags and verified denominator. Do not substitute revised facts for their historical vintage.
""")
if __name__=='__main__':run()
