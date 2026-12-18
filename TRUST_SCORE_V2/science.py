"""Formative measurement diagnostics and exploratory regressions on existing historical proxies."""
from .common import *
from src.features.primary import build_panel
from src.econometrics.primary import design,eligible,score,fit,contrast,LAGS,RAW,TARGET
from threadpoolctl import threadpool_limits
from statsmodels.stats.multitest import multipletests
from .language import SEVERITY
from .models import transform
from scipy.stats import rankdata
def summarize(v):
    x=v.dropna()
    return dict(eligible=len(v),n=len(x),missing=len(v)-len(x),levels=x.nunique(),floor=x.eq(0).mean(),ceiling=x.eq(1).mean(),
                mean=x.mean(),sd=x.std(),minimum=x.min(),p25=x.quantile(.25),median=x.median(),p75=x.quantile(.75),maximum=x.max())
def diagnostics(d,q):
    c=d[[KEY,'notice_year','ff12','gvkey','C_raw','I_raw','T_raw','word_count','previous_jaccard','cross_firm_share',
        'lm_negative_share','lm_uncertainty_share','boilerplate_count','lm_positive_share','C_plan','I_owner','filing_expectation',
        'filing_negation','filing_conditional','T_n_all','repeated_text_retrospective']].merge(q,on=KEY,validate='1:1')
    c=c.merge(read(N/'private/contexts.csv')[[KEY,'plan_local','cause_issue','actor_action']],on=KEY,validate='1:1')
    c.ff12=c.ff12.replace('','unknown')
    for k in c.columns.difference([KEY,'gvkey','ff12','state','input_sha']):c[k]=pd.to_numeric(c[k],errors='coerce')
    c['log_words']=np.log1p(c.word_count)
    c['severity']=c[SEVERITY].max(axis=1)
    c['era']=(c.notice_year//5)*5
    c['support']=pd.cut(c.T_n_all,[-1,0,1,4,1e6],labels=['zero','one','two to four','five or more'])
    c['duplicated']=c.input_sha.duplicated(False).astype(float).where(c.I.notna())
    c['length_bin']=pd.qcut(c.word_count,4,labels=False,duplicates='drop')
    compare=['C_raw','C','I_raw','I']
    measures=compare+['T_raw',*ITEMS]
    matched=c.dropna(subset=compare)
    save([dict(scope=name,item=k,**summarize(a[k])) for name,a in [('available',c),('language_matched',matched)] for k in measures],'diagnostics')
    save([dict(split=k,level=str(j),item=i,**summarize(g[i])) for k in ['ff12','era','support','severity','length_bin','duplicated','template'] for j,g in c.groupby(k,observed=True) for i in compare],'subgroups')
    covariates=['log_words','severity',*SEVERITY,'previous_jaccard','cross_firm_share','duplicated','template',
        'lm_positive_share','lm_negative_share','lm_uncertainty_share','T_n_all','plan_local','cause_issue','actor_action']
    x=c[measures+covariates]
    save(x.corr(method='spearman').rename_axis('item').reset_index(),'spearman')
    save(x.notna().astype(int).T.dot(x.notna().astype(int)).rename_axis('item').reset_index(),'correlation_n')
    methods=[]
    for k,old,new in [('plans','C_plan','claim'),('actors','I_owner','owner_act'),('context plans','plan_local','claim'),
                      ('context actors','actor_action','owner_act'),('context cause','cause_issue','causal_issue'),
                      ('conditionality','filing_conditional','condition'),('dictionary uncertainty','lm_uncertainty_share','condition')]:
        a=c[[old,new]].dropna().gt(0)
        methods.append(dict(field=k,first=old,second=new,n=len(a),first_positive=a[old].sum(),second_positive=a[new].sum(),
                            both=(a[old]&a[new]).sum(),disagree=(a[old]!=a[new]).sum()))
    save(methods,'screen_comparison')
    # Leave-one-item-out checks never substitute an incomplete scale in the main analysis.
    pert=[]
    for side in 'CI':
        for i in range(1,6):
            item=side+str(i)
            sub=c.loc[c[side].notna()]
            alt=sub[[side+str(j) for j in range(1,6) if j!=i]].mean(axis=1)
            pert.append(dict(omitted=item,n=len(sub),rank_corr=alt.corr(sub[side],method='spearman'),mae=(alt-sub[side]).abs().mean()))
    save(pert,'item_sensitivity')
    # No reconstructed T score when unavailable.
    z=pd.read_csv(P/'forecasts.csv')
    save([dict(model=k,**summarize(g.score)) for k,g in z.groupby('model') if not k.endswith('M0')],'evaluation_scores')
    archived=pd.read_csv(ROOT/'output/historical/archived_score_deciles.csv')
    save(archived,'archived_deciles')
    primary=read(A/'ml_metrics.csv')
    save(primary[primary.family=='extra'],'text_sensitivity')
    save(read(N/'tables/reversal_models.csv'),'dynamic')
    save(read(S/'tables/ppml.csv'),'V2_PPML')
    save(read(S/'tables/omissions.csv'),'omissions')
    core=read(A/'econ_estimates.csv')
    save(core[(core.category=='core')&(core.family=='composite')],'V2_econometrics')
    save(read(S/'tables/joint_power.csv'),'joint_power')
    save(read(S/'tables/asof.csv'),'historical_support')
    save(read(N/'tables/balanced_history.csv'),'history_sensitivity')
    return c
def econ(d,c):
    a=eligible(d).dropna(subset=RAW+LAGS)
    base=score(a)
    rep=base[base.gvkey.duplicated(False)]
    check=[]
    for mode in ['pooled','within']:
        x=design(rep,True,within=mode=='within',extras=['M1'])
        y=rep[TARGET]
        if mode=='within':
            x=x-x.groupby(rep.gvkey).transform('mean');y=y-y.groupby(rep.gvkey).transform('mean')
        b=np.linalg.lstsq(x.to_numpy(),y.to_numpy(),rcond=None)[0][-1]
        want=-.23507637776841223 if mode=='pooled' else .543644571892919
        require(abs(b-want)<1e-9,'reversal reproduction')
        check.append(dict(model=mode,n=len(y),estimate=b,abs_error=abs(b-want)))
    save(check,'reversal_recomputed')
    # Separate comparison of narrative-only M2, with common T as a control.
    g=base.merge(c[[KEY,'C','I','severity','template']].rename(columns={'C':'newC','I':'newI'}),on=KEY,validate='1:1')
    g['available']=g.newC.notna()&g.newI.notna()
    save(g.groupby('available').agg(n=(KEY,'size'),firms=('gvkey','nunique'),proxy=(TARGET,'mean'),words=('word_count','median'),
                mean_T=('T','mean'),severity=('severity','mean')).reset_index(),'selection')
    # Econometric unit is the raw mean of two bounded scales, not a forecast transformation.
    g=g[g.available].copy()
    g['V2_CI']=(g.C_raw+g.I_raw)/2
    g['V3_CI']=(g.newC+g.newI)/2
    rows=[]
    for model,target in [('LPM',TARGET),('logit',TARGET),('within',TARGET),('OLS','provided_delay'),('PPML','provided_delay')]:
        s=g[g.gvkey.duplicated(False)] if model=='within' else g
        for adjusted in [False,True]:
            for v in ['V2_CI','V3_CI']:
                x=design(s,True,within=model=='within',extras=[v,'T']+(['log_words','severity','template'] if adjusted else []))
                m,V,df=fit(s[target],x,s.gvkey,s.notice_year,model)
                q=contrast(m.params,V,df,(x.columns==v).astype(float))
                iqr=s[v].quantile(.75)-s[v].quantile(.25)
                delta=q['estimate']*iqr
                if model=='PPML':delta=np.expm1(delta)
                elif model=='logit':
                    from scipy.special import expit
                    lin=x.to_numpy()@m.params.to_numpy()
                    delta=np.mean(expit(lin+delta)-expit(lin))
                rows.append(dict(model=model,target=target,term=v,adjusted=adjusted,n=len(s),firms=df+1,iqr=iqr,iqr_change=delta,
                     **{k:q[k] for k in ('estimate','se','lower','upper','p')}))
    res=pd.DataFrame(rows);res['holm']=multipletests(res.p,method='holm')[1]
    save(res,'narrative_econometrics')
def run(d,q):
    with threadpool_limits(1):econ(d,diagnostics(d,q))
if __name__=='__main__':run(build_panel(),pd.read_csv(P/'ordinal.csv',dtype={KEY:str}))

