"""Outcome-free stress tests and eligibility gates."""
from .common import *
from .language import GROUPS,SEVERITY
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from src.features import pilot
def overlap():
    q=pd.read_csv(P/'ordinal.csv',dtype={KEY:str}).dropna(subset=['C','I'])
    sides={side:[k for i,checks in GROUPS.items() if i.startswith(side) for k in checks] for side in 'CI'}
    shared=set(sides['C'])&set(sides['I'])
    h=read(P/'spans.csv')
    b=pd.crosstab(h[KEY],h.signal).gt(0).reindex(index=q[KEY],fill_value=False)
    for k,items in GROUPS.items():
        require(np.allclose(b.reindex(columns=items,fill_value=False).mean(axis=1),q[k]),'item reconstruction '+k)
    raw=read(EVENTS).set_index(KEY).loc[q[KEY]]
    x=pd.DataFrame(dict(length=pd.to_numeric(raw.word_count).rank(pct=True),template=q.template.to_numpy(),
        severity=q[SEVERITY].max(axis=1).to_numpy(),year=raw.notice_year,industry=raw.ff12))
    design=pd.get_dummies(x,columns=['year','industry'],drop_first=True,dtype=float)
    design.insert(0,'const',1.)
    rows=[]
    for label,drop in [('full',set()),('omit identical flags',shared),('omit direct reuse and related task cues',shared|{'specific_issue','specific_cause','cause_consequence','linked_pair','condition_object','checkable','actor','responsible_stage','same_actor','ordered_work'})]:
        t=np.column_stack([b.reindex(columns=[z for z in sides[k] if z not in drop],fill_value=False).mean(axis=1) for k in 'CI'])
        if not drop:require(np.allclose(q[['C','I']],t),'aggregate reconstruction')
        ranks=np.column_stack([rankdata(v) for v in t.T])
        res=ranks-design.to_numpy()@np.linalg.lstsq(design.to_numpy(),ranks,rcond=None)[0]
        rows.append(dict(diagnostic=label,n=len(q),excluded='|'.join(sorted(drop)),spearman=np.corrcoef(ranks.T)[0,1],
                       residual_rank_corr=np.corrcoef(res.T)[0,1]))
    save(rows,'overlap')
    # Exact row-level bounds if one item unavailable. These are bounds only.
    a=pd.read_csv(P/'ordinal.csv')
    q=a[a.C.isna()&a.I.notna()]
    low=q[['C1','C2','C3','C5']].sum(axis=1)/5
    save([dict(unknown_c4=len(q),mean_lower=low.mean(),mean_upper=low.mean()+.2,
                full_readable_lower=(a.C.sum()+low.sum())/a.I.count(),full_readable_upper=(a.C.sum()+low.sum()+len(q)*.2)/a.I.count())],'missing_bounds')
def supervised(train,test,labels,cutoff,signed=False):
    """Research-only adapter. Requires separate adjudicated development labels."""
    require(signed is True and len(labels)>0 and train.group.isin(test.group).sum()==0,'label or group gate')
    require(train.blind_id.is_unique and test.blind_id.is_unique and labels.blind_id.is_unique,'duplicate')
    require(set(labels.blind_id)==set(train.blind_id) and train.partition.eq('development').all(),'independent training required')
    require(train.notice_date.lt(cutoff).all() and test.notice_date.ge(cutoff).all() and labels.released.lt(cutoff).all(),'timing')
    y=labels.set_index('blind_id').loc[train.blind_id].value
    require(set(y)=={0,1},'binary labels required')
    vec=TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True)
    model=LogisticRegression(C=.1,max_iter=1500).fit(vec.fit_transform(train.narrative_clean),y)
    return model.predict_proba(vec.transform(test.narrative_clean))[:,1]
def transformer_gate(metadata,earliest):
    return bool(metadata.get('audited') is True and metadata.get('overlap_excluded') is True
        and metadata.get('corpus_end') and metadata['corpus_end']<earliest and metadata.get('released')
        and metadata['released']<earliest and len(metadata.get('weights_sha256',''))==64)
def reserve():
    # Deterministic group draw, no labels or outcomes. Do not export any cases to readers.
    seed=json.loads((ROOT/'config/settings.json').read_text(encoding='utf-8-sig'))['seed']
    f=pilot.read_frame(ROOT,seed)
    f=f[f.partition=='validation'][['blind_id','group','year']]
    rng=np.random.default_rng(CFG['seed'])
    order=rng.permutation(sorted(f.group.unique()))
    groups={g:sorted(v.blind_id) for g,v in f.groupby('group')}
    chosen=pd.DataFrame([dict(group=g,blind_id=rng.choice(groups[g]),rank=i+1,group_size=len(groups[g])) for i,g in enumerate(order)])
    require(len(chosen)==2027 and chosen.blind_id.is_unique,'holdout')
    save(chosen,'reserve_order',True)
    store(T/'heldout_plan.json',dict(state='PROPOSAL_ONLY_NO_LABELS',seed=CFG['seed'],order_sha=digest(P/'reserve_order.csv'),
            groups=len(chosen),examples=[300,400,500],unit='connected group then one uniform notice',allocation='Lock sample size and method after pilot. Do not access labels or outcomes.'))
def run():
    overlap();reserve()
if __name__=='__main__':run()

