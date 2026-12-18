from .build import *
from submission import review
from src.features import pilot
from study import report
from TRUST_SCORE_V2 import review as v2
from unittest.mock import patch
from scipy.stats import norm as gaussian
from sklearn.linear_model import LinearRegression
import shutil
def human(q):
    seed=json.loads((ROOT/'config/settings.json').read_text(encoding='utf-8-sig'))['seed']
    f=pilot.read_frame(ROOT,seed);old=review.pilot_frame()
    pool=f[f.partition=='validation'].copy()
    with patch.object(report,'table',lambda x,k:put(x,k,9)):report.power()
    with patch.object(v2,'save',lambda x,k:put(x,k,9)):v2.power()
    for k in ['joint_power','validation_power']:
        pd.testing.assert_frame_equal(tab(k,9),get(k,PRE),check_exact=False)
    groups=pool.group.nunique()
    n=int(tab('joint_power',9).query('prevalence==0.20').groups.iloc[0])
    pool['size']=pool.groupby('group').group.transform('size')
    a=pool.sample(frac=1,random_state=SEED).drop_duplicates('group').sort_values('group').sample(n=n,random_state=SEED+1).copy()
    a['probability']=n/groups/a['size']
    b=pool[~pool.group.isin(a.group)].merge(q,on=KEY,validate='1:1')
    pieces=[]
    for k in sorted(q.filter(regex='^flag_').mean().items(),key=lambda t:t[1]):
        name,prev=k
        if prev>.1:continue
        v=b[b[name]==1].sample(frac=1,random_state=SEED).drop_duplicates('group').head(10).copy()
        if len(v):
            v['stratum']=name
            pieces.append(v);b=b[~b.group.isin(v.group)]
    rare=pd.concat(pieces)
    require(not set(a.group)&set(old.group) and not set(a.group)&set(rare.group),'review separation')
    extra="""
## Independent review protocol

Code only the displayed notice. Protect its contents. Identify an explicit annual object, distinguish registrant action from third-party work, and record any conflicting clause in the note. A future expectation provides no evidence of completed work. For each affirmative criterion provide an exact excerpt and explain the relation. Never infer fulfillment. Cite the negating or conflicting wording in the note when relevant. Use M for indeterminate evidence, U for unusable text, NA for a demonstrably inapplicable criterion and zero only for assessable absence.

The coordinator must obtain a separate independence declaration before accepting each return. Keep the pilot, representative sample and rare-case supplement separate. Reader C completes an independent sheet before seeing disagreements. Adjudication uses a separate resolution file with reasons. Never overwrite the original sheets.
"""
    book=(PRE/'UPDATED_HUMAN_VALIDATION_CODEBOOK.md').read_text(encoding='utf8')+extra
    note(9,'Codebook.md',book)
    rows=[]
    for scope,d in [('pilot',old),('probability',a),('rare',rare)]:
        p=V/'review'/scope;p.mkdir(parents=True,exist_ok=True)
        (p/'returns').mkdir(exist_ok=True)
        save(d[[k for k in [KEY,'blind_id','group','probability','stratum'] if k in d]],'coordinator',p)
        with patch.object(review,'P',p):
            for role in 'ABC':
                with zipfile.ZipFile(PRIOR/f'blinded_{role}.zip') as z:require(z.testzip() is None,'old kit')
                review.kit(d,role,book)
                with zipfile.ZipFile(p/f'blinded_{role}.zip') as z:
                    raw=pd.read_csv(z.open('checks.csv'));require(len(raw)==len(d)*len(review.CHECKS) and raw.rating.isna().all(),'blank forms')
        rows.append(dict(sample=scope,n=len(d),groups=d.group.nunique(),checks=len(review.CHECKS),eligible_groups=groups if scope!='pilot' else None,returns=len(list((p/'returns').glob('*.csv'))),status='pending independent review'))
    put(rows,'review',9)
    planning=[]
    for k,rate in q.filter(regex='^flag_').mean().items():
        for loss in [0,.15]:
            for size,icc in [(1,0),(2,.25)]:
                need=int(np.ceil((gaussian.ppf(1-.05/8)**2*.25/.075**2)*(1+(size-1)*icc)/(1-loss)/max(1e-10,min(rate,1-rate))))
                planning.append(dict(signal=k,screen_prevalence=rate,missing=loss,cluster_size=size,icc=icc,approx_notices=need,fits_reserve=need<=groups))
    put(planning,'planning',9)
    print(rows)
def run():
    g=panel();q=pd.read_csv(PRIOR/'signals.csv',dtype={KEY:str}).set_index(KEY).loc[g[KEY]].reset_index()
    spans=read(PRIOR/'spans.csv');text=g.set_index(KEY).narrative_clean.fillna('').to_dict()
    require(all(text[k][int(a):int(b)]==e for k,_,a,b,e,_ in spans.itertuples(index=False,name=None)),'literal span')
    active=spans[spans.active=='True'].groupby('flag')[KEY].nunique()
    rows=[]
    for k,items in GROUPS.items():
        for c in items:
            owners=[j for j,w in GROUPS.items() if c in w]
            rows.append(dict(item=k,indicator=c,owners=' '.join(owners),duplicates=len(owners)-1,cross_domain=len({j[0] for j in owners})>1,domain_weight=.05,positive=q['flag_'+c].sum(),with_span=active.get(c,0)))
    put(rows,'ownership',4)
    for tag,i in [('C',6),('I',7)]:
        put(list(describe(q,[k for k in GROUPS if k[0]==tag]+[tag])),'items',i)
    flags=q.filter(regex='^flag_')
    put(flags.corr().rename_axis('signal').reset_index(),'association',8)
    put(q[list(GROUPS)].corr().rename_axis('item').reset_index(),'items',8)
    s=g[g.complete].copy()
    cols='C T I C_context I_context I_four words complexity severity template late prior_n'.split()
    for kind in ['pearson','spearman']:
        put(s[cols].corr(method=kind).rename_axis('variable').reset_index(),kind,8)
    x=s[['words','complexity','severity','template']].copy()
    x=pd.concat([x,pd.get_dummies(s[['year','ff12']].astype(str),drop_first=True,dtype=float)],axis=1)
    y=s[['C','T','I','C_context','I_context','I_four','late']]
    err=y-LinearRegression().fit(x,y).predict(x)
    put(err.corr().rename_axis('variable').reset_index(),'partial',8)
    raw=pd.concat([x,s[list('CTI')]],axis=1);v=[]
    for k in ['C','T','I','words','complexity','severity','template']:
        score=LinearRegression().fit(raw.drop(columns=k),raw[k]).score(raw.drop(columns=k),raw[k])
        v.append(dict(item=k,VIF=1/(1-score),r2=score))
    put(v,'vif',8)
    for key in ['ADVERSARIAL_TEST_RESULTS','robustness','C4_transition','commitments','SEC_language','applicability','I5','link_sensitivity']:
        put(read(PRE/(key+'.csv')),key,8)
    put(read(S/'tables/vintages.csv'),'vintages',2)
    put(read(PRE/'SEC_coverage.csv'),'candidates',3)
    u=read(V/'new_headers.csv')
    pairs=u[u.aligned=='True'].groupby(KEY).role.nunique().eq(2)
    g['more']=g[KEY].isin(pairs[pairs].index)
    g['pair_support']=g.sec_pair|g.more
    put(g.groupby(['main','complete','pair_support','more']).agg(n=(KEY,'size'),rolled=('late','sum'),signed=('extension_miss','count')).reset_index(),'evidence_link',3)
    put(g[[KEY,'pair_support','more','sec_pair','main','complete','class_6']],'document_link',0)
    human(q)
if __name__=='__main__':run()
