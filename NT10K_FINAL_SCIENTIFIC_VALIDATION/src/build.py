from .core import *
from submission.labels import term,roll,DAY
from scipy.stats import beta
from scipy.optimize import minimize
from scipy.special import betaln
from TRUST_SCORE_V2.language import GROUPS
from submission.base import T as PRE
def prior(a):
    # Each unique development firm-period enters once. No cumulative histories.
    d=a[~a.duplicated(['gvkey','report_period'],False)&~a.duplicated(['gvkey','provided_actual_date'],False)]
    z=d.groupby('gvkey').late.agg(['count','sum'])
    n=z['count'].values;f=z['sum'].values
    def loss(x):
        u,v=np.exp(x)
        return -(betaln(n-f+u,f+v)-betaln(u,v)).sum()
    fit=minimize(loss,np.log([2.,1.]),method='L-BFGS-B',bounds=[(-6,10)]*2)
    require(fit.success,'EB')
    return tuple(np.exp(fit.x))
def enrich(g,ab):
    for k,m in [('T3',1.),('weak',.5),('strong',2.)]:
        a,b=np.array(ab)*m
        g[k]=((g.prior_success+a)/(g.prior_n+a+b)).where(g.prior_n>0)
    for name,p in [('lower',.025),('upper',.975)]:
        g[name]=np.where(g.prior_n>0,beta.ppf(p,g.prior_success+ab[0],g.prior_failure+ab[1]),np.nan)
    return g
def alternatives(a,b):
    rows={}
    for k in 'ABCDEFG':
        cols=['C',dict(B='T3',F='lower').get(k,'T'),'I']
        x,z,t,s,par=norm(a,b,cols)
        if k=='E':
            for j,c in enumerate(cols):
                r=np.sort(a[c].values)
                for df,m in [(a,x),(b,z)]:m[:,j]=(r.searchsorted(df[c])+r.searchsorted(df[c],side='right'))/(2*len(r))
        def fn(m):
            if k=='C':return np.cbrt(m.prod(1))
            if k=='D':return np.where((m==0).any(1),0,3/(1/np.maximum(m,1e-14)).sum(1))
            if k=='G':return m.min(1)
            return m.mean(1)
        u,v=fn(x),fn(z)
        l,h=u.min(),u.max();require(h>l,'spread')
        w=(v-l)/(h-l)
        par.update(outer_lo=l,outer_hi=h,outer_clipped=int(((w<0)|(w>1)).sum()))
        rows['TS_'+k]=((u-l)/(h-l),w.clip(0,1),par)
    return rows
def run():
    g=frame();d=base().set_index(KEY).loc[g[KEY]].reset_index()
    for c in ['notice_date','report_period','provided_actual_date','gvkey','provided_deadline']:require((d[c]==g[c]).all(),c)
    require((d.narrative_clean.map(sha)==g.text_sha).all(),'text')
    g.narrative_clean=d.narrative_clean
    # Read identifiers with zero padding preserved.
    src=read(DATA/'Final_Analysis_Dataset.csv').set_index(KEY).loc[g[KEY]]
    for c in ['cik','accession','original_accession','gvkey']:g[c]=src[c].values
    for r in g.itertuples():
        p=date.fromisoformat(r.report_period);n=p+int(r.DeadlineDays)*DAY
        due=roll(n);limit=roll(due+DAY);end=roll(due+15*DAY)
        require(str(n)==r.nominal==r.provided_deadline and str(due)==r.ordinary and str(limit)==r.notice_limit and str(end)==r.conditional_end,'calendar')
        require(int(r.provided_actual_date>str(end))==r.late and int(r.provided_actual_date>str(n+15*DAY))==r.old,'labels')
    g['dup_period']=g.duplicated(['gvkey','report_period'],False)
    g['dup_actual']=g.duplicated(['gvkey','provided_actual_date'],False)
    g['dup_notice']=g.duplicated(['gvkey','notice_date'],False)
    g['dup_acc']=g.accession.ne('')&g.accession.duplicated(False)
    g['multi_cik']=g.gvkey.isin(g[g.cik!=''].groupby('gvkey').cik.nunique().loc[lambda x:x>1].index)
    g['multi_firm']=g.cik.ne('')&g.groupby('cik').gvkey.transform('nunique').gt(1)
    g['class_6']=np.select([g.provided_actual_date.isna()|g.provided_actual_date.eq(''),~g.main,g.late.eq(1)],['F','E','D'],'C')
    g['rule_id']=np.select([g.report_period<'2003-12-15',g.report_period<'2004-12-15',g.report_period<'2006-12-15'],['90 scenario','33-8128','postponed 33-8507 and 2005 revisions'],'2005 revisions plus later status review')
    g['strict_screen']=g.main&~(g.dup_period|g.dup_actual|g.dup_acc|g.multi_firm|g.multi_cik|g.notice_early)&(g.aligned==True)
    g['schedule_basis']='supplied days only'
    g['end_of_followup']=None
    g['annual_class']=d.annual_class
    g['source_financial_period']=d.financial_period
    g['safe_prior']=g.original_supplied&g.schedule_supported&~g.relief_window&(g.days_ordinary>=0)&g.notice_timely&g.assumed_B
    for k,col in [('T0','TIMELINESS_ARCHIVE'),('T1','TIMELINESS_OLD'),('T2','T'),('T4','T_decay'),('C_PRIMARY','C'),('I_PRIMARY','I')]:g[k]=g[col]
    for k in ['T6','T7','T8']:g[k]=np.nan
    checks=[];hist=[]
    for _,v in g.groupby('gvkey'):
        candidates=list(v.itertuples())
        for r in candidates:
            prior_rows=[u for u in candidates if u.report_period<r.report_period<=r.notice_date and u.report_period<=u.notice_date<r.notice_date]
            a=Counter(u.report_period for u in prior_rows);b=Counter(u.provided_actual_date for u in prior_rows if u.provided_actual_date<r.notice_date)
            c=Counter(u.accession for u in prior_rows if u.accession)
            scores=[];asof=[];weights=[];dec=[]
            for u in prior_rows:
                new=u.provided_actual_date>=r.notice_date
                unique=a[u.report_period]==1 and (not u.accession or c[u.accession]==1) and not new and b[u.provided_actual_date]==1
                ok=unique and u.main
                if unique and u.safe_prior:asof.append(1-u.late)
                age=(date.fromisoformat(r.notice_date)-date.fromisoformat(u.notice_date)).days
                if ok:
                    scores.append(int(u.provided_actual_date<=u.conditional_end));weights.append(2**(-age/1095));dec.append(np.exp(-max(0,u.days_conditional)/15))
                hist.append(dict(source_record_id=getattr(r,KEY),earlier=getattr(u,KEY),origin=r.notice_date,prior_notice=u.notice_date,period=u.report_period,mature_on=None if new else u.provided_actual_date,unique_mature=unique,used=ok,success=scores[-1] if ok else None,weight=weights[-1] if ok else None,discount=dec[-1] if ok else None))
            require(len(a)==r.prior_periods and len(scores)==r.prior_n and sum(scores)==r.prior_success,'history reconciliation')
            if weights:require(abs(r.T4-np.average(scores,weights=weights))<1e-12,'decay')
            checks.append((r.Index,np.mean(dec) if dec else np.nan,np.mean(asof) if asof else np.nan))
    g[['T5','T_asof']]=pd.DataFrame(checks).set_index(0).sort_index().values
    put(hist,'Historical_Timeliness_Evidence',0)
    q=pd.read_csv(PRIOR/'signals.csv',dtype={KEY:str}).set_index(KEY).loc[g[KEY]].reset_index()
    for c,items in GROUPS.items():
        y=q[['flag_'+k for k in items]].sum(axis=1)/4
        require(np.allclose(y[q[c].notna()],q[c].dropna()),'checks '+c)
    for c in 'CI':require(np.allclose(g[c],q[[k for k in GROUPS if k[0]==c]].mean(axis=1,skipna=False),equal_nan=True),'P1')
    g['C_context']=q[['flag_specific_issue','flag_detail_anchor','flag_quantified_issue','flag_checkable','flag_ordered_work','flag_condition_object']].mean(axis=1).where(g.C.notna())
    g['I_context']=q[['flag_causal_issue','flag_owner_object','flag_assigned_repair','flag_repair_status','flag_remaining_step','flag_open']].mean(axis=1).where(g.I.notna())
    g['I_four']=q[['I1','I2','I3','I4']].mean(axis=1,skipna=False)
    g['C_app']=q.A1
    g['complexity']=g.narrative_clean.str.count('[,;:]')/g.word_count.clip(lower=1)*100
    train,_=split(g,2020,2025,'CTI');ab=prior(train);enrich(g,ab)
    idx=g.complete
    for k,(u,v,par) in alternatives(g[idx],g[idx]).items():g.loc[idx,k]=u
    require(np.allclose(g.M1[idx],g.TS_A[idx]),'primary')
    g['TS_PRIMARY']=g.M1
    g['support']=pd.cut(g.prior_n,[-1,0,1,2,4,9,np.inf],labels=['0','1','2','3–4','5–9','10+']).astype(str)
    put(g,'Final_Analysis_Dataset',0)
    sys.path.insert(0,str(W/'deps'))
    import pyarrow as pa,pyarrow.parquet as pq
    file=V/'Final_Analysis_Dataset.parquet';table=pa.Table.from_pandas(g,preserve_index=False)
    pq.write_table(table,file);require(pq.read_table(file).equals(table),'parquet')
    put(g.loc[:,[KEY,*g.columns[1:50],'annual_class','rule_id','schedule_basis','class_6','end_of_followup','strict_screen','original_accession','original_form','annual_amendments','aligned','dup_notice','dup_period','dup_actual','dup_acc','multi_cik','multi_firm']],'Corrected_Outcome_Labels',0)
    summary(g,q)
    print(g.groupby('class_6').size(),ab)

def summary(g,q):
    cols='C I T C_app I_four C_context I_context T0 T1 T2 T3 T4 T5 T6 T7 T8 weak strong lower upper T_1 T_3 T_5 T_asof T_V2 TRUST_SCORE_OLD TRUST_ARCHIVE_CONTROL TRUST_V2_CONTROL TS_PRIMARY TS_A TS_B TS_C TS_D TS_E TS_F TS_G'.split()
    put(g[[KEY,*cols,*list(SETS),'prior_n','prior_success','prior_missing','history_state','decay_n_eff','support']],'Trust_Score_Components',0)
    put([dict(scope=name,**r) for name,d in [('source',g),('screen',g[g.main]),('matched',g[g.complete])] for r in describe(d,cols)],'distribution',5)
    put([dict(by=k,group=h,**r) for k in ['year','ff12','support'] for h,v in g[g.complete].groupby(k,dropna=False) for r in describe(v,cols[:19]+['TS_PRIMARY'])],'stability',5)
    put(g[g.complete].groupby('support').agg(n=(KEY,'size'),issuers=('gvkey','nunique'),support=('prior_n','sum'),wins=('prior_success','sum'),ess=('decay_n_eff','mean'),ceiling=('T2',lambda z:z.eq(1).sum()),mean=('T2','mean'),smoothed=('T3','mean'),lower=('lower','mean'),upper=('upper','mean')).rename_axis('band').reset_index(),'coverage',5)
    put([dict(scope=k,nominal=i,rolled=j,inference_scenario=l,classification=h,n=len(v)) for k,d in [('source',g),('archive',g[g.historical_status=='retained']),('screen',g[g.main]),('matched',g[g.complete])] for (i,j,l,h),v in d.groupby(['old','late','inferred_late','class_6'])],'transitions',2)
    flow=[];m=g[KEY].notna()
    for k,mask in [('Source',m),('Annual sequence',g.original_supplied),('Supported term',g.schedule_supported),('After ordinary or same day',g.days_ordinary>=0),('Outside relief window',~g.relief_window),('No SEC date clash',~g.SEC_disagree),('Notice by limit',g.notice_timely),('Box B assumed',g.assumed_B),('C observed',~g.missing_C),('I observed',~g.missing_I),('T observed',~g.missing_T)]:
        before=m.sum();m=m&mask
        flow.append(dict(step=k,lost=before-m.sum(),n=m.sum(),firms=g[m].gvkey.nunique(),positive=g[m].late.sum()))
        if k=='Box B assumed':require((m==g.main).all(),'screen')
    require((m==g.complete).all(),'flow')
    put(flow,'flow',2)
    put([dict(by=k,group=h,complete=j,n=len(v),firms=v.gvkey.nunique(),rolled=v.late.mean(),words=v.word_count.mean(),prior=v.prior_n.mean(),severity=v.severity.mean(),missing_C=v.C.isna().sum(),missing_I=v.I.isna().sum(),missing_T=v['T'].isna().sum()) for k in ['year','ff12','history_state','state','main'] for (h,j),v in g.groupby([k,'complete'],dropna=False)],'attrition',2)
    put([dict(test=k,count=int(v.sum())) for k,v in {**{c:g[c] for c in 'dup_period dup_actual dup_notice dup_acc multi_cik multi_firm SEC_disagree regime_sensitive relief_window notice_early strict_screen'.split()},'date inversion':(g.provided_actual_date<g.notice_date)|(g.notice_date<g.report_period),'missing notice':g.accession.eq(''),'missing SEC original':g.original_accession.eq(''),'SEC aligned':g.aligned==True,'changed as-of history':~np.isclose(g.T2,g.T_asof,equal_nan=True),'annual amendment lead':g.annual_amendments.fillna(0).gt(0),'archive inferred':g.inferred_days.notna()&(g.historical_status=='retained'),'archive changed nominal to inference':(g.old!=g.inferred_late)&(g.historical_status=='retained'),'signed':g.extension_miss.notna()}.items()],'identity',2)
    x=read(AUD/'verification/sec_candidates.csv')
    put(x.groupby(['metadata_pair','verified_original','reviewed_followup','candidate_financial','reviewed_pit'],dropna=False).size().reset_index(name='n'),'sec_universe',3)
    f=read(PRE/'financial_audit.csv');raw=base()
    for k in f.variable:
        if k in raw:
            y=pd.to_numeric(raw[k],errors='coerce')
            f.loc[f.variable==k,['minimum','p01','median','p99','maximum','absolute_gt_100']]=[y.min(),y.quantile(.01),y.median(),y.quantile(.99),y.max(),(y.abs()>100).sum()]
    f['availability']='No verified public vintage or release timestamp'
    put(f,'finances',2)
    defs=dict(T0='Stored count proxy, quarantined',T1='Prior distinct NT count penalty',T2='Proportion of usable prior periods meeting provisional end',T3='Beta posterior mean',T4='Success weighted by notice age',T5='Mean exponential excess-day discount',T6='Signed ordinary compliance',T7='Signed extension compliance',T8='Signed fulfillment',T_asof='No retrospective SEC disagreement filter',lower='Conditional posterior 2.5% endpoint',upper='Conditional posterior 97.5% endpoint',weak='Half prior concentration',strong='Twice prior concentration',support='N band',complexity='Comma semicolon and colon count per 100 words',C_context='Six factual context flags',I_context='Six acknowledgment and response flags',I_four='I without I5',C_app='P1 applicability sensitivity',class_6='A/B signed C/D provisional success/failure E insufficient F unresolved follow-up',strict_screen='Aligned unique identity and date sensitivity',safe_prior='Historical screening before SEC disagreement filter',end_of_followup='No verified observation cutoff',source_financial_period='Supplied linked date only')
    defs.update(dict(zip(['TS_'+k for k in 'ABCDEFG'],['Arithmetic','Smoothed T','Geometric','Harmonic','Midrank','Lower endpoint T','Minimum'])))
    ledger=get('feature_ledger')
    add=[dict(variable=c,definition=defs.get(c,c.replace('_',' ')),source='build.py and P1',clock='descriptive only, reconstruct before use',missing=g[c].isna().sum(),use='see fold design',limitation='unsigned') for c in g if c not in ledger.variable.values]
    z=pd.concat([ledger,pd.DataFrame(add)],ignore_index=True)
    put(z,'Feature_Availability_Ledger',0);put(z[z.variable.isin(g.columns)],'Dictionary',16)
if __name__=='__main__':run()
