"""Prior annual NT opportunities. No row is dropped from the private panel."""
from submission.base import ROOT,EVENTS,KEY,SETS,require,read,digest,write,store,sha,base,S,AUD,OLD,P as PRIOR,pd,np,Path,json
from submission.labels import calendar,date
from src.features.primary import anniversary,history
from collections import Counter
import sys
CODE=ROOT/'professor'
W=ROOT/'output/professor'
P=W/'private';R=W/'tables'
D=ROOT/'PROFESSOR_REQUESTED_ANALYSIS'
folders='Executive_Summary Methodology Datasets Machine_Learning_Results Econometric_Results Tables Figures Final_Research_Report Reproducibility Audit'.split()
EX,METH,DATA,ML,EC,TB,FIG,DOC,REP,AU=dirs=[D/('%02d_'%(i+1)+n) for i,n in enumerate(folders)]
for f in [P,R,*dirs]:f.mkdir(exist_ok=True,parents=True)
CFG=json.loads((CODE/'design.json').read_text())
require(digest(CODE/'design.json')=='5d35d66c4071e2318c9c031c7ecc3f2bf698e03fdaabea506526213b61e1d2ac','design')
SEED=CFG['seed']
def save(x,k,path=R):pd.DataFrame(x).to_csv(path/(k+'.csv'),index=False,lineterminator='\n')
def get(k,path=R):return pd.read_csv(path/(k+'.csv'),float_precision='round_trip')
def fingerprint(d):return sha('|'.join(d[KEY]))
def rate(ok,n):return ok/n if n else np.nan
def reconstruct(g):
    rows=[]
    for firm,v in g.sort_values(['notice_date',KEY]).groupby('gvkey',sort=False,dropna=False):
        past=[]
        for r in v.itertuples():
            origin=date.fromisoformat(r.notice_date)
            valid=bool(firm and r.report_period<=r.notice_date)
            earlier=[q for q in past if valid and q.notice_date<r.notice_date and q.report_period<=q.notice_date and q.report_period<r.report_period]
            freq=Counter(q.report_period for q in earlier)
            dates=Counter(q.provided_actual_date for q in earlier if q.provided_actual_date<r.notice_date)
            nts=Counter(q.accession for q in earlier if q.accession)
            known=[q for q in earlier if q.notice_date<=q.provided_actual_date<r.notice_date and freq[q.report_period]==dates[q.provided_actual_date]==1 and (not q.accession or nts[q.accession]==1)]
            orig=[q for q in known if q.original_supplied and q.schedule_supported and not q.relief_window and not q.SEC_disagree]
            eligible=[q for q in orig if q.main]
            n=len(eligible);wins=sum(1-q.late for q in eligible)
            h=dict(prior_periods=len(freq),prior_duplicate_periods=sum(j>1 for j in freq.values()),prior_unique_observed=len(known),
                ordinary_n=len(orig),ordinary_success=sum(q.days_ordinary<=0 for q in orig),
                prior_n=n,prior_success=wins,prior_failure=n-wins,prior_missing=len(freq)-n,
                prior_immature=len({q.report_period for q in earlier if q.provided_actual_date>=r.notice_date}),
                prior_latest=max((q.provided_actual_date for q in eligible),default=''),
                prior_mean_days=np.mean([q.days_ordinary for q in eligible]) if n else np.nan,
                prior_last_fail=eligible[-1].late if n else np.nan,
                TIMELINESS_OLD=1-min(len(freq),3)/3 if valid else np.nan,TIMELINESS_NEW=rate(wins,n),
                T_VERIFIED=np.nan,T_COMMITMENT=np.nan,verified_n=0,commitment_n=0,overlap_n=n,
                history_state='invalid origin' if not valid else 'no earlier NT' if not freq else 'none usable' if not n else 'partial' if n<len(freq) else 'all visible usable')
            h['T_ORDINARY']=rate(h['ordinary_success'],len(orig))
            for a in [1,3,5]:
                t=[q for q in eligible if date.fromisoformat(q.notice_date)>=anniversary(origin,a)]
                k=sum(1-q.late for q in t)
                h['n_'+str(a)]=len(t);h['wins_'+str(a)]=k;h['T_'+str(a)]=rate(k,len(t))
            weights=np.array([2**(-(origin-date.fromisoformat(q.notice_date)).days/CFG['half_life']) for q in eligible])
            h['decay_n_eff']=weights.sum()**2/(weights@weights) if n else 0
            h['T_decay']=np.average([1-q.late for q in eligible],weights=weights) if n else np.nan
            rows.append({KEY:getattr(r,KEY),**h});past.append(r)
    return pd.DataFrame(rows)
def norm(a,b,cols):
    # Train reference is always the exact set fitted for this experiment.
    x=a[list(cols)].to_numpy(float);y=b[list(cols)].to_numpy(float)
    require(np.isfinite(x).all(),'incomplete reference')
    lo=x.min(0);hi=x.max(0);require((hi>lo).all(),'constant component')
    u=(x-lo)/(hi-lo);v=(y-lo)/(hi-lo)
    left=u.mean(1).min();right=u.mean(1).max()
    require(right>left,'constant composite')
    t=(v.clip(0,1).mean(1)-left)/(right-left)
    bounds=dict(inputs='|'.join(cols),lo='|'.join(map(str,lo)),hi='|'.join(map(str,hi)),outer_lo=left,outer_hi=right,component_clipped=int(((v<0)|(v>1)).any(1).sum()),outer_clipped=int(((t<0)|(t>1)).sum()))
    return u,v.clip(0,1),(u.mean(1)-left)/(right-left),t.clip(0,1),bounds
def frame():
    g=pd.read_csv(DATA/'Final_Analysis_Dataset.csv',dtype={KEY:str,'gvkey':str,'cik':str},float_precision='round_trip')
    return g.merge(base()[[KEY,'narrative_clean']],on=KEY,validate='1:1').sort_values(['notice_date',KEY]).reset_index(drop=True)
def split(g,start,end,cols=()):
    d=g[g.main].dropna(subset=list(cols))
    cutoff=(pd.Timestamp(start,1,1)-pd.Timedelta(days=CFG['embargo_days'])).date().isoformat()
    a=d[(d.year<start)&(d.provided_actual_date<cutoff)]
    b=d[d.year.between(start,end-1)]
    if start<2020:b=b[b.provided_actual_date<'2019-12-25']
    require(not set(a[KEY])&set(b[KEY]) and a.provided_actual_date.max()<cutoff<b.notice_date.min(),'clock')
    return a,b
def describe(g,cols):
    for k in cols:
        v=g[k].dropna()
        yield dict(variable=k,base=len(g),n=len(v),missing=len(g)-len(v),coverage=len(v)/len(g),mean=v.mean(),sd=v.std(),minimum=v.min(),p25=v.quantile(.25),median=v.median(),p75=v.quantile(.75),maximum=v.max(),floor=v.eq(0).mean(),ceiling=v.eq(1).mean(),**{'d'+str(j):v.quantile(j/10) for j in range(1,10)})
def run():
    d=base()
    require(len(d)==7460 and d[KEY].is_unique and d[KEY].ne('').all(),'source')
    raw=read(PRIOR/'labels.csv')
    x=pd.read_csv(PRIOR/'labels.csv',dtype={KEY:str,'gvkey':str,'accession':str,'cik':str})
    for k in ['gvkey','cik','accession']:x[k]=raw[k]
    x=x.rename(columns={'T':'T_P1'})
    fields=['ff12','word_count','PART2_A_CHECK','PART2_B_CHECK','PART2_C_CHECK','PART4_3_CHECK','nt_count']
    q=pd.read_csv(PRIOR/'signals.csv',dtype={KEY:str})
    g=x.merge(d[[KEY,*fields]],on=KEY,validate='1:1').merge(q[[KEY,'C','I','severity','template','state','text_sha']],on=KEY,validate='1:1')
    a=d.set_index(KEY).loc[g[KEY]]
    for col in ['notice_date','report_period','gvkey','provided_actual_date','provided_deadline']:require((a[col].values==g[col].values).all(),'date join '+col)
    require((a.narrative_clean.map(sha).values==g.text_sha.values).all(),'language provenance')
    for f in fields[1:]:g[f]=pd.to_numeric(g[f],errors='coerce')
    for r in g.itertuples():
        nom,due,by,end=calendar(date.fromisoformat(r.report_period),int(r.DeadlineDays))
        require(str(nom)==r.nominal and str(due)==r.ordinary and str(end)==r.conditional_end and int(r.provided_actual_date>str(end))==r.late and r.old==int((date.fromisoformat(r.provided_actual_date)-nom).days>15),'label arithmetic')
    sec=read(AUD/'verification/sec_candidates.csv')
    require(not sec.duplicated(['cik','accession']).any() and sec.form.eq('NT 10-K').all(),'SEC keys')
    linked=g[g.accession.ne('')].merge(sec[['cik','accession','period','filed','original_accession','original_form','annual_amendments']],on=['cik','accession'],validate='m:1')
    require(linked.accession.nunique()==len(linked)==g.accession.ne('').sum(),'candidate keys')
    linked['aligned']=(linked.notice_date==linked.filed)&(linked.period==linked.report_period)
    g=g.merge(linked[[KEY,'aligned','original_accession','original_form','annual_amendments']],on=KEY,how='left',validate='1:1')
    inspect=read(S/'private/document_inspection.csv')
    require(len(inspect)==847 and inspect.document_sha.str.fullmatch('[a-f0-9]{64}').all(),'SEC documents')
    save(inspect.groupby(['role','core_match','aligned']).size().reset_index(name='n'),'documents')
    g=g.merge(reconstruct(g),on=KEY,validate='1:1').merge(history(d)[[KEY,'T_raw']].rename(columns={'T_raw':'T_V2'}),on=KEY,validate='1:1')
    g['TIMELINESS_ARCHIVE']=1-(g.nt_count-1).clip(0,3)/3
    g['T']=g.TIMELINESS_NEW
    g['year']=g.notice_date.str[:4].astype(int);g['month']=g.notice_date.str[5:7].astype(int)
    g['words']=np.log1p(g.word_count)
    g['complete']=g.main&g[['C','I','T','TIMELINESS_OLD']].notna().all(axis=1)
    g['has_history']=g.prior_n.gt(0);g['validated']=False
    g['T_change']=g['T']-g.TIMELINESS_OLD
    g['missing_C']=g.C.isna();g['missing_I']=g.I.isna();g['missing_T']=g['T'].isna()
    g['score_source']='P1 checklists and supplied earlier annual NT outcomes'
    require(g.prior_latest.lt(g.notice_date).all() and (g.prior_n==g.prior_success+g.prior_failure).all(),'history')
    g=g.sort_values(['notice_date',KEY]).reset_index(drop=True)
    bounds=[]
    g['M0']=np.nan
    # Common retrospective ranges for old/new. Available-case ranges for reduced configurations.
    for k,cols in [(k,list(t)) for k,t in SETS.items() if t]+[('TRUST_SCORE_OLD',['C','TIMELINESS_OLD','I']),('TRUST_ARCHIVE_CONTROL',['C','TIMELINESS_ARCHIVE','I']),('TRUST_V2_CONTROL',['C','T_V2','I'])]:
        ref=g[g.complete] if len(cols)==3 else g[g.main].dropna(subset=cols)
        ref=ref.dropna(subset=cols)
        _,v,_,g[k],par=norm(ref,g,cols)
        if k=='M1':g[['C_norm','T_norm','I_norm']]=v
        if k=='TRUST_SCORE_OLD':g['T_old_norm']=v[:,1]
        bounds.append(dict(model=k,n=len(ref),**par))
    g['TRUST_SCORE_NEW']=g.M1;g['score_change']=g.M1-g.TRUST_SCORE_OLD
    g['matched_split']=np.select([g.complete&(g.year<2020)&g.provided_actual_date.lt('2019-12-25'),g.complete&(g.year>=2020)],['development','evaluation'],'outside')
    save(bounds,'retrospective_bounds')
    require(g[KEY].is_unique and len(g)==7460 and g.extension_miss.isna().all(),'panel gate')
    save(g,'Final_Analysis_Dataset',DATA)
    for k,cols in [('Old_vs_New_Timeliness','TIMELINESS_ARCHIVE TIMELINESS_OLD TIMELINESS_NEW T_change T_1 T_3 T_5 T_decay T_V2 T_P1 prior_n prior_success prior_failure prior_missing prior_latest'),('Old_vs_New_Trust_Score','TRUST_ARCHIVE_CONTROL TRUST_SCORE_OLD TRUST_SCORE_NEW score_change'),('Trust_Score_Components','C T I C_norm T_norm I_norm T_old_norm M0 M1 M2 M3 M4 M5 M6 M7')]:
        save(g[[KEY,'gvkey','notice_date','report_period','main','complete',*cols.split()]],k,DATA)
    sys.path.insert(0,str(W/'deps'))
    import pyarrow as pa,pyarrow.parquet as pq
    require(pa.__version__=='18.1.0','Parquet build')
    f=DATA/'Final_Analysis_Dataset.parquet';table=pa.Table.from_pandas(g,preserve_index=False)
    pq.write_table(table,f);require(pq.read_table(f).equals(table),'parquet')
    v=g[g.complete];u=g[g.main]
    measures=['TIMELINESS_ARCHIVE','TIMELINESS_OLD','TIMELINESS_NEW','T_1','T_3','T_5','T_decay','T_V2','T_P1','T_ORDINARY','T_VERIFIED','T_COMMITMENT','C','I','TRUST_ARCHIVE_CONTROL','TRUST_SCORE_OLD','TRUST_SCORE_NEW','TRUST_V2_CONTROL','T_change','score_change',*list(SETS)[1:]]
    save([dict(scope=tag,**z) for tag,r in [('matched',v),('screen',u),('source',g)] for z in describe(r,measures)],'summary')
    for k in ['year','ff12','gvkey']:
        z=v.groupby(k,dropna=False).agg(n=(KEY,'size'),old_T=('TIMELINESS_OLD','mean'),new_T=('T','mean'),delta_T=('T_change','mean'),old_score=('TRUST_SCORE_OLD','mean'),new_score=('M1','mean'),delta_score=('score_change','mean')).reset_index()
        save(z,k+'_differences',DATA if k=='gvkey' else R)
        if k=='gvkey':save(z.drop(columns=k).describe().rename_axis('statistic').reset_index(),'issuer_summary')
    for meth in ['pearson','spearman']:
        save(v[measures].corr(method=meth).rename_axis('variable').reset_index(),meth)
    save(v[measures].notna().astype(int).T.dot(v[measures].notna().astype(int)).rename_axis('variable').reset_index(),'correlation_n')
    save(g.groupby(['main','history_state']).agg(n=(KEY,'size'),opportunities=('prior_n','sum'),success=('prior_success','sum'),failure=('prior_failure','sum'),missing=('prior_missing','sum'),ordinary=('ordinary_n','sum'),ordinary_success=('ordinary_success','sum'),overlap=('overlap_n','sum')).reset_index(),'coverage')
    a,b=split(g,2020,2025,'CTI')
    save([dict(scope=k,n=len(z),issuers=z.gvkey.nunique(),nominal=z.old.sum(),rolled=z.late.sum(),T_known=z['T'].count(),C_known=z.C.count(),I_known=z.I.count(),prior_n=z.prior_n.sum(),wins=z.prior_success.sum(),losses=z.prior_failure.sum()) for k,z in [('Source',g),('Archive',g[g.historical_status=='retained']),('SEC leads',g[g.accession.ne('')]),('Aligned period and date',g[g.aligned==True]),('Metadata pair',g[g.SEC_lead]),('Document pair',g[g.sec_pair]),('Screen',u),('Matched',v),('Train',a),('Test',b)]],'flow')
    save([dict(check=k,n=int(val)) for k,val in {'duplicate source ID':g[KEY].duplicated().sum(),'duplicate firm period rows':g.duplicated(['gvkey','report_period'],False).sum(),'shared annual date rows':g.duplicated(['gvkey','provided_actual_date'],False).sum(),'firms linked to multiple candidate CIKs':(linked.groupby('gvkey').cik.nunique()>1).sum(),'candidate CIKs linked to multiple firms':(linked.groupby('cik').gvkey.nunique()>1).sum(),'no candidate accession':g.accession.eq('').sum(),'stored count penalty differs on matched':(~np.isclose(v.TIMELINESS_ARCHIVE,v.TIMELINESS_OLD)).sum(),'new differs from P1 including missing':(~np.isclose(g['T'],g.T_P1,equal_nan=True)).sum(),'signed outcomes':g.extension_miss.count(),'prior date violations':(g.prior_latest>=g.notice_date).sum(),'first observed with new score':((g.prior_periods==0)&g['T'].notna()).sum()}.items()],'input_checks')
    print(get('flow').to_string(index=False))
if __name__=='__main__':run()

