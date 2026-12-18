"""Candidate evidence profiles. This extraction reads no outcome columns."""
from pathlib import Path
import re,json,zipfile,hashlib,html
from bs4 import BeautifulSoup
import numpy as np
import pandas as pd
import statsmodels.api as sm
from src.utils.core import ROOT,AUDIT,KEY,save,require,digest
from src.features.primary import RAW,fit_scores

RULES={
'filing':r'\b(?:fil(?:e|ing|ed)|submit(?:ted|ting)?|furnish)\b',
'forecast':r'\b(?:expect\w*|anticipat\w*|intend\w*|plan\w*|will|undertak\w*|commit\w*)\b',
'negated':r'\b(?:cannot|unable|unlikely|(?:does|do|will|can)\s+not|no assurance|no longer)\b',
'condition':r'\b(?:subject to|depend\w* on|assuming|if|contingent|provided that|upon completion)\b',
'hedge':r'\b(?:may|might|could|believe\w*|hope\w*|estimat\w*|possibly)\b',
'calendar':r'\b(?:by|before|no later than|on or about|on)\s+(?:(?:the|approximately)\s+)?(?:[a-z]{3,9}\s+\d{1,2}(?!\d)|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})\b',
'interval':r'\b(?:within|next|additional)\s+(?:the\s+)?(?:next\s+)?(?:\d{1,3}|fifteen|five|ten|two)(?:\s+(?:calendar|business))?\s+(?:days?|weeks?)\b',
'rule':r'\b(?:12b-?25|extension period|prescribed|grace period)\b',
'actor':r'\b(?:management|audit committee|controller|board|finance team|auditors?|chief financial officer|accountants?)\b',
'action':r'\b(?:investigat|remediat|reconcil|implement|review|evaluat|assess|correct|appoint|hir|engag|resolv|finaliz|test)\w*\b',
'repair':r'\b(?:remediat|reconcil|implement|correct|appoint|hir|engag|resolv)\w*\b',
'issue':r'\b(?:revenue|inventory|goodwill|valuation|impairment|acquisition|leases?|derivatives?|consolidation|internal controls?|restatement|equity|liabilities|receivables?|accruals?|tax(?:es)?|material weakness|debt)\b',
'cause':r'\b(?:due to|as a result|because|caused by|arising from|resulting from|in connection with|related to)\b',
'state':r'\b(?:pending|underway|in progress|outstanding|incomplete|unresolved|still|remaining|completed|awaiting|working on)\b',
'amount':r'(?:\$\s*\d|\d+(?:\.\d+)?\s*(?:percent|million|billion|%))'}
RULES={k:re.compile(v,re.I) for k,v in RULES.items()}
C=['plan_local','calendar_link','relative_link','conditional_plan','denial_local','hedge_local','rule_horizon']
I=['cause_issue','actor_action','action_issue','repair_issue','status_issue','amount_issue']
def extract(text):
    """Keep bounded evidence, distinct contexts and ambiguity flags. No scalar validity assumption."""
    hits=[]
    for m in re.finditer(r'[^.!?;\n]+',text):
        chunk=m.group()
        terms={k:[t.start() for t in v.finditer(chunk)] for k,v in RULES.items()}
        def close(*names):
            return any(all(any(abs(j-i)<=115 for j in terms[k]) for k in names[1:]) for i in terms[names[0]])
        plan=close('filing','forecast')
        denial=close('filing','negated')
        cal=close('filing','calendar','forecast') and not denial
        rel=close('filing','interval','forecast') and not denial
        flags=[plan and not denial,cal,rel,close('filing','forecast','condition'),denial,close('filing','forecast','hedge'),
               (cal or rel) and bool(terms['rule']),close('issue','cause'),close('actor','action'),close('issue','action'),
               close('issue','repair'),close('issue','state'),close('issue','amount')]
        for key,x in zip(C+I,flags):
            if x:hits.append((key,m.start(),m.end()))
    return {k:sum(x[0]==k for x in hits) for k in C+I},hits

def pilot(private,out):
    manual=(ROOT/'docs/HUMAN_VALIDATION_PROTOCOL.md').read_text(encoding='utf8')
    supplement=(ROOT/'docs/MEASUREMENT_MANUAL.md').read_text(encoding='utf8')
    text='## For independent readers'+manual.split('## For independent readers')[1].split('## Locked validation')[0]
    text+='\n## Supplement\n'+supplement.split('## For independent readers')[1].split('## Coordinator only')[0]
    tasks=[]; ids=[]
    for role in ['coder_a','coder_b']:
        src=AUDIT/'pilot'/('pilot_'+role+'.html')
        b=src.read_bytes()
        p=json.loads(BeautifulSoup(b.decode('utf8'),'html.parser').find(id='packet').string)
        require(p['role']==role and not p['review'] and len(p['labels'])==20 and len(p['cases'])==60,'pilot')
        require(all(set(c)=={'id','notice','raw','clean'} for c in p['cases']),'unexpected case fields')
        ids.append({c['id']:c for c in p['cases']})
        dest=private/('pilot_'+role+'.zip')
        with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('01_READ_FIRST.md','# Independent pilot\n\nOpen the local HTML file, use your assigned reader code and complete 20 labels for each of the 60 notices. Save progress locally between sessions. Return only the completed CSV to the authorized coordinator. No outside lookups or collaboration.\n\n'+text)
            z.writestr(src.name,b)
        tasks.append(dict(role=role,cases=60,labels=20,cells=1200,form_sha256=digest(src)))
    require(ids[0]==ids[1] and len(ids[0])==60,'pilot inconsistency')
    save(pd.DataFrame(tasks),out/'pilot.csv')
    (private/'COORDINATOR.md').write_text('# Independent pilot\n\nGive each authorized reader only their own ZIP. Keep both apart until both CSVs are locked. The disclosure assignment is separate from filing review. Do not distribute the audit ZIP or disclose screen hits. Preserve original CSVs. Use docs/HUMAN_VALIDATION_PROTOCOL.md in the project for input validation and adjudication.\n\n'+manual.split('## For the coordinator')[1].split('## Pilot design')[0],encoding='utf8')
    return set(ids[0])

def run(panel,out,private):
    ids=pilot(private,out)
    records=[];evidence=[]
    for key,txt in zip(panel[KEY],panel.narrative_clean):
        hit,spans=extract(txt)
        records.append(hit)
        evidence.extend((key,k,i,j) for k,i,j in spans)
    context=pd.DataFrame(records,index=panel.index,dtype=float)
    valid=panel.narrative_status.eq('ok')
    context.loc[~valid,:]=np.nan
    save(pd.DataFrame(evidence,columns=[KEY,'cue','start','end']),private/'context_offsets.csv')
    v=panel[['C_raw','I_raw','C_plan','C_horizon','I_reason','I_owner','I_status','hedged_plan','severe_issue']].copy()
    v['log_words']=np.log1p(pd.to_numeric(panel.word_count))
    v=v.join(context)
    v['C_breadth']=context[C[:3]].clip(upper=1).mean(axis=1)
    v['I_breadth']=context[I].clip(upper=1).mean(axis=1)
    v=v[valid]
    save(v.corr(method='spearman').rename_axis('item').reset_index(),out/'measurement_correlations.csv')
    stats=[]
    for name,s in v.items():
        stats.append(dict(item=name,n=s.count(),zero=int(s.eq(0).sum()),zero_share=s.eq(0).mean(),one_share=s.eq(1).mean(),
                       multiple=s.gt(1).sum(),mean=s.mean(),sd=s.std(),values=s.nunique()))
    save(pd.DataFrame(stats),out/'measurement_support.csv')
    for g,t in [('length',pd.qcut(v.log_words,4,duplicates='drop',labels=False)+1),('severity',v.severe_issue)]:
        save(v.groupby(t.rename(g)).mean().assign(n=v.groupby(t).size()).reset_index(),out/('by_'+g+'.csv'))
    rows=[]
    for name in ['C_raw','I_raw','C_breadth','I_breadth']:
        g=panel.loc[v.index,'gvkey']
        x=sm.add_constant(v[['log_words','severe_issue']].astype(float))
        mod=sm.OLS(v[name],x).fit(cov_type='cluster',cov_kwds={'groups':g},use_t=True)
        for k in x.columns[1:]:
            rows.append(dict(item=name,control=k,n=len(v),firms=g.nunique(),slope=mod.params[k],se=mod.bse[k],
                             low=mod.conf_int().loc[k,0],high=mod.conf_int().loc[k,1],r2=mod.rsquared))
    save(pd.DataFrame(rows),out/'measurement_dependence.csv')
    flags=pd.DataFrame({
      'plan_without_local_link':v.C_plan.eq(1)&v.plan_local.eq(0),
      'horizon_without_local_anchor':v.C_horizon.eq(1)&(v.calendar_link+v.relative_link).eq(0),
      'denial_in_positive_plan':v.C_plan.eq(1)&v.denial_local.gt(0),
      'calendar_or_interval_without_horizon':v.C_horizon.eq(0)&(v.calendar_link+v.relative_link).gt(0),
      'actor_without_nearby_action':v.I_owner.eq(1)&v.actor_action.eq(0),
      'zero_I_with_issue_action':v.I_raw.eq(0)&v.action_issue.gt(0),
      'zero_C_with_local_plan':v.C_raw.eq(0)&v.plan_local.gt(0)},index=v.index)
    keys=pd.read_csv(AUDIT/'pilot/coordinator.csv',dtype=str)
    is_pilot=panel.loc[v.index,KEY].isin(keys[keys.blind_id.isin(ids)][KEY])
    save(pd.DataFrame([dict(screen=k,n=len(v),hits=int(flags[k].sum()),pilot_usable=int(is_pilot.sum()),
            pilot_hits=int(flags.loc[is_pilot,k].sum()),validated_errors=None) for k in flags]),out/'context_flags.csv')
    save(panel.loc[v.index,[KEY]].join(flags),private/'review_after_blinding.csv')
    save(panel[[KEY]].join(context),private/'contexts.csv')
    return panel[[KEY]].join(context)


def label_audit(context,panel,out):
    # The master reviewed human table is limited to admissible held-out adjudications.
    human=pd.read_csv(AUDIT/'pilot/human.csv',dtype=str,keep_default_na=False)
    require(human[KEY].is_unique and set(human[KEY])<=set(context[KEY]),'human linkage')
    mapping={'plan_local':'filing_expectation','calendar_link':'filing_dated','relative_link':'filing_relative',
       'conditional_plan':'filing_conditional','denial_local':'filing_negation','actor_action':'named_actor',
       'status_issue':'milestone','amount_issue':'specific_detail'}
    joined=context.merge(human,on=KEY,validate='1:1')
    counts=[]
    for k,v in mapping.items():
        y=joined['human_'+v]
        mask=y.isin(['1','0']) & joined[k].notna()
        r=joined.loc[mask,k].astype(float).gt(0)
        target=y[mask].eq('1')
        counts.append(dict(candidate=k,related_label=v,adjudicated=len(y),comparable=len(target),
             both_positive=int((r&target).sum()) if len(target) else None,
             candidate_only=int((r&~target).sum()) if len(target) else None,
             reader_only=int((~r&target).sum()) if len(target) else None,
             neither=int((~r&~target).sum()) if len(target) else None))
    save(pd.DataFrame(counts),out/'human_comparison.csv')
    return len(human)

