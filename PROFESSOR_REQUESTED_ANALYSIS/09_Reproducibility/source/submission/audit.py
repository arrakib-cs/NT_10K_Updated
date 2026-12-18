from .forecast import *
from .language import GROUPS
from itertools import combinations
from TRUST_SCORE_V2.history import snapshot
import re
def partial(g,k,j):
    d=g[[k,j,'words','severity','template','ff12','year']].dropna().copy()
    X=pd.get_dummies(d[['words','severity','template','ff12','year']].astype({'ff12':str,'year':str}),drop_first=True,dtype=float)
    X.insert(0,'const',1.)
    y=d[[k,j]].rank().to_numpy(float)
    r=y-X.values@np.linalg.lstsq(X.values,y,rcond=None)[0]
    return np.corrcoef(r.T)[0,1]
def diag(d):
    old=pd.read_csv(OLD/'private/ordinal.csv',dtype={KEY:str})[[KEY,'C','I','C4','state']].rename(columns=lambda k:k if k==KEY else 'old_'+k)
    g=d.merge(old,on=KEY,validate='1:1')
    x=g[g.old_C4.isna()&g.old_I.notna()]
    require(len(x)==1327,'old denominator')
    save(g.groupby(['old_state','state']).agg(n=(KEY,'size'),main=('main','sum'),A1=('A1','count')).reset_index(),'C4_transition')
    save(g.groupby('state').agg(n=(KEY,'size'),main=('main','sum'),median_words=('word_count','median'),A1=('A1','count')).reset_index(),'applicability')
    ownership=[];overlap=[]
    for item,flags in GROUPS.items():
        for k in flags:
            others=[j for j in GROUPS if k in GROUPS[j] and j!=item]
            ownership.append(dict(item=item,signal=k,domain=item[0],also_used_by=','.join(others) or 'none',
                 conceptual_family='cause and specificity' if item in ['C2','I1'] else 'agency and verification' if item in ['C3','I2','I3'] else 'coverage and alignment' if item in ['I4','I5','C4'] else 'filing and limits',
                 flagged=g['flag_'+k].sum(),nominal_domain_weight=.05,policy='retain and disclose' if others else 'retain'))
    save(ownership,'INDICATOR_OWNERSHIP_MATRIX')
    for i,j in combinations(ITEMS,2):
        u=set(GROUPS[i]);v=set(GROUPS[j]);z=g.dropna(subset=[i,j])
        overlap.append(dict(left=i,right=j,shared=','.join(sorted(u&v)),Jaccard=len(u&v)/len(u|v),n=len(z),
                            both_positive=((z[i]>0)&(z[j]>0)).sum(),rank=z[i].corr(z[j],method='spearman')))
    save(overlap,'overlap_matrix')
    g['I_minus5']=g[['I1','I2','I3','I4']].mean(axis=1,skipna=False)
    a=g.dropna(subset=['C','I'])
    save([dict(pairs=len(a),full=a.C.corr(a.I,method='spearman'),drop5=a.C.corr(a.I_minus5,method='spearman'),
          rank_stability=a.I.corr(a.I_minus5,method='spearman'),mean_abs_change=(a.I-a.I_minus5).abs().mean(),
          repeated_checks=sum(any(k in GROUPS[i] for i in ITEMS if i!='I5') for k in GROUPS['I5']))],'I5')
    z=[]
    for tag,r in [('full',g),('main',g[g.main]),('complete',g[g.main].dropna(subset=list('CTI')))]:
        for k in ['old_C','old_I','C','I','T','A1',*ITEMS]:
            v=r[k].dropna()
            z.append(dict(sample=tag,item=k,n=len(v),missing=len(r)-len(v),mean=v.mean(),sd=v.std(),p25=v.quantile(.25),median=v.median(),
                p75=v.quantile(.75),floor=(v==0).mean(),ceiling=(v==1).mean(),levels=v.nunique()))
    save(z,'descriptives')
    cols=['old_C','old_I','C','I','T','A1','words','severity','template','prior_count',*ITEMS]
    save(g[cols].corr(method='spearman').rename_axis('field').reset_index(),'correlations')
    save(g[cols].notna().astype(int).T.dot(g[cols].notna().astype(int)).rename_axis('field').reset_index(),'correlation_n')
    shared=g.dropna(subset=['old_C','old_I','C','I','words'])
    stats=[]
    for keys in [['word_count'],['severity'],['word_count','severity']]:
        sub=shared[shared.groupby(keys)[KEY].transform('size')>=2]
        for i,j in [('C','I'),('old_C','old_I'),('C','severity'),('I','severity'),('C','words'),('I','words')]:
            if j in keys or (j=='words' and 'word_count' in keys):continue
            r=sub[[i,j]].rank()
            q=r-r.groupby([sub[k] for k in keys]).transform('mean')
            stats.append(dict(match='+'.join(keys),n=len(sub),left=i,right=j,raw_matched=r[i].corr(r[j]),within_stratum=q[i].corr(q[j])))
    for i,j in [('C','I'),('old_C','old_I')]:
        stats.append(dict(match='residual length severity template year industry',n=len(shared),left=i,right=j,raw_matched=shared[i].corr(shared[j],method='spearman'),within_stratum=partial(shared,i,j)))
    save(stats,'robustness')
    save([dict(sample=tag,n=len(r),first=(r.prior_count==0).sum(),observed=r['T'].count(),violations=(r.prior_last_date.fillna('')>=r.notice_date).sum(),later_notice_field=(r.latest_notice>r.notice_date).sum())
          for tag,r in [('all',g),('archive',g[g.historical_status=='retained']),('main',g[g.main])]],'history_clocks')
    save([dict(start=year,end=2024,all_notices=(g.year>=year).sum(),archived=((g.year>=year)&(g.historical_status=='retained')).sum(),
             main=((g.year>=year)&g.main).sum(),complete=len(g[(g.year>=year)&g.main].dropna(subset=list('CTI')))) for year in range(2010,2025)],'cohort_audit')
def run():
    with threadpool_limits(1):diag(frame())
if __name__=='__main__':run()

