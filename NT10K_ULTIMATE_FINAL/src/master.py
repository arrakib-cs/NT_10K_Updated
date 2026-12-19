from .common import *
def pct(x,p):
    a=np.sort(x.dropna());q=len(a)*p
    return np.mean([a[int(np.ceil(q))-1],a[int(q)]])
def industry(s):
    with zipfile.ZipFile(P/'Siccodes12.zip') as z:t=z.read(z.namelist()[0]).decode('latin1')
    names='|Consumer Nondurables|Consumer Durables|Manufacturing|Energy|Chemicals|Business Equipment|Telecommunications|Utilities|Wholesale, Retail & Services|Healthcare|Finance|Other'.split('|')
    y=pd.Series('Other',index=s.index)
    for l in t.splitlines():
        k=re.match(r'^\s*(\d{1,2})\s+\w+',l)
        if k:name=names[int(k[1])]
        r=re.search(r'(\d{4})-(\d{4})',l)
        if r:y[s.between(int(r[1]),int(r[2]))]=name
    return y.where(s.between(100,9999))
def run():
    a=read(RAW);assert a.shape==(19039,95)
    n=a[a.FORM_FKEY.str.strip().str.upper()=='NT 10-K'].copy()
    n.index=(n.index+1).astype(str);n.index.name=KEY
    g=panel().set_index(KEY).loc[n.index]
    assert g.index.is_unique and (num(n.gvkey)==num(g.gvkey)).all()
    h=read(PROF);q=read(D/'data_with_trust_score.csv')
    hs=read(H/'historical_samples.csv')
    assert not h.duplicated(['gvkey','year']).any() and not hs.duplicated(['gvkey','year']).any()
    link=h[['gvkey','year']].merge(hs,on=['gvkey','year'],validate='1:1',how='left')
    ids=link[KEY];h.index=ids
    q=q.set_index(['gvkey','year']).loc[pd.MultiIndex.from_frame(h[['gvkey','year']])].reset_index();q.index=ids
    assert ids.is_unique and set(ids)==set(g[g.historical_status=='retained'].index)
    r=n.loc[ids]
    assert (r.FILE_DATE==h.FILE_DATE).all() and (r.PE_DATE_NUM==h.PE_DATE_NUM).all()
    mismatch=r.ne(h[n.columns])
    checks=[]
    for k in n:
        d=mismatch[k];x=num(r[k]);y=num(h[k])
        equiv=d&x.notna()&y.notna()&np.isclose(x,y,rtol=1e-12,atol=1e-12)
        checks.append(dict(field=k,annual=len(n),master_equal=len(n),archive=len(h),exact=(~d).sum(),numeric_near=equiv.sum(),other_difference=(d&~equiv).sum(),raw_blank=n[k].eq('').sum(),archived_blank=h[k].eq('').sum()))
    m=n.join(h.add_prefix('prof__')).join(q.add_prefix('processed__'))
    m=m.join(g.rename(columns={k:'science__'+k for k in g if k in m}))
    signs=read(ROOT/'output/submission/private/signals.csv').set_index(KEY)
    m=m.join(signs.add_prefix('rubric__'))
    d=csv(PROF);d.index=ids
    shutil.copyfile(PROF,P/'Professor_Original_Replication.csv')
    ss=csv(D/'data_with_trust_score.csv')
    calc=mm(ss[['CREDIBILITY','TIMELINESS','INTEGRITY']].apply(mm).mean(axis=1))
    assert np.allclose(calc,ss.Trust_Score_EW) and np.allclose(mm(d[['CREDIBILITY','TIMELINESS','INTEGRITY']].apply(mm).mean(axis=1)),d.Trust_Score_EW)
    v=d.delay_days
    y=pd.DataFrame(dict(Y1=d.delay_dum,Y2=v.gt(v.median()).astype(int),Y3=v.gt(v.quantile(.75)).astype(int),Y4=v.gt(30).astype(int),Y5=v,Y6=np.log1p(v.clip(lower=0)),severe_q3_proxy=d.exceed_ext,extreme30=d.long_delay_30d),index=d.index)
    for f,t in zip(['Y1','Y2','Y3','Y4','Y5','Y6'],[v.gt(0),d.long_delay,d.exceed_ext,d.long_delay_30d,d.DelayDays,d.ln_delay]):assert np.allclose(y[f],t)
    m=m.join(y)
    m['Y7']=g.late;m['Y8']=g.extension_miss;m['Y9']=np.nan
    for j in [.5,.75]:
        z=num(n.DelayDays)[g.matched_split=='development'].quantile(j)
        m['development_gt_'+str(int(j*100))]=num(n.DelayDays).gt(z)
    save([dict(outcome=k,n=m[k].count(),mean=m[k].mean(),median=m[k].median() if m[k].count() else None,positive=m[k].eq(1).sum() if k not in ('Y5','Y6','Y8','Y9') else None,threshold={ 'Y2':v.median(),'Y3':v.quantile(.75),'Y4':30}.get(k)) for k in ['Y'+str(i) for i in range(1,10)]],'outcomes',4)
    save(pd.DataFrame(dict(archive_Q3=d.exceed_ext,nominal=g.old.loc[ids],rolled=g.late.loc[ids],inferred=g.inferred_late.loc[ids],status=g.class_6.loc[ids])).value_counts(dropna=False).reset_index(name='n'),'joint_transitions',4)
    mask=d[controls+['delay_dum','exceed_ext','long_delay_30d','delay_days','Trust_Score_EW']].notna().all(axis=1)
    sic=num(n.SIC_CODE_FKEY)
    fl=pd.DataFrame(dict(annual=True,in_period=num(n.year).between(2000,2024),undisclosed=~n.IS_ACCEL_FILER.isin(['0','1']),transition=num(n.TEN_K_TRANS_REPORT).ne(0),no_cusip=n.CUSIP_NUMBER.str.strip().eq(''),finance_sic=sic.between(6000,6999),missing_sic=sic.isna(),duplicate_year=n.duplicated(['gvkey','year'],False),changed_security=n.groupby('gvkey').cusip8.transform('nunique')>1,changed_name=n.groupby('gvkey').NAME.transform('nunique')>1,shared_cusip=n.groupby('cusip8').gvkey.transform('nunique')>1,archive=n.index.isin(ids),professor=n.index.isin(d[mask].index),six=n.index.isin(d[d['at'].gt(0)].dropna(subset=['at','ROA1','leverage2at','tobQ','firm_age','big4']).index),mapped_industry=n.index.isin(q[q.ff12.ne('')&d['at'].gt(0)].dropna(subset=[]).index)&n.index.isin(d.dropna(subset=['at','ROA1','leverage2at','tobQ','firm_age','big4']).index)),index=n.index)
    fl['prof_sic']=fl.professor&~fl.missing_sic
    fl['prof_without_finance']=fl.prof_sic&~fl.finance_sic
    fl['strict_prof']=fl.prof_without_finance&fl.in_period&~(fl.undisclosed|fl.transition|fl.no_cusip)
    fl['screened']=g.main;fl['matched']=g.complete
    for k in ['development','evaluation']:fl[k]=g.matched_split.eq(k)
    fl['prof_exclusions']=d[controls].isna().apply(lambda z:compact(z[z].index),axis=1)
    fl['archive_mismatches']=mismatch.sum(axis=1)
    fl['archive_row']=pd.Series(np.arange(1,len(h)+1),index=ids)
    save(fl.reset_index(),'identity_ledger')
    save([dict(flag=k,n=t.sum(),firms=n[t].gvkey.nunique(),missing_sic=sic[t].isna().sum(),start=num(n[t].year).min(),end=num(n[t].year).max()) for k,t in fl.select_dtypes('bool').items()],'reconciliation',3)
    m=m.join(fl.add_prefix('flag__'))
    m['ff12_original']=n.ff12;m['ff12_candidate']=industry(sic);m['ff12_verified']=np.nan
    m['ff12_missing']=m.ff12_candidate.isna();m['ff12_mapping_source']='French SIC12 on supplied SIC. Vintage unresolved'
    save(m.groupby(['ff12_original','ff12_candidate'],dropna=False).agg(n=('gvkey','size'),professor=('flag__professor','sum')).reset_index(),'industry',5)
    stats=[]
    for k in controls:
        for label,x in [('all raw',d[k]),('complete raw',d[k][mask])]:
            x=x.dropna()
            for rule in (['none','Stata style','linear'] if k in fin else ['none']):
                l,u=(pct(x,.01),pct(x,.99)) if rule=='Stata style' else x.quantile([.01,.99]) if rule=='linear' else (x.min(),x.max())
                val=x.clip(l,u)
                if rule=='Stata style':m[k+'_W_'+label.split()[0]]=val
                if label=='all raw' and rule=='Stata style':m[k+'_before_drop']=val[mask.reindex(val.index)]
                for pop,z in [('fitted sample',val),('complete cases',val[mask.reindex(val.index)])]:
                    stats.append(dict(field=k,reference=label,rule=rule,reported=pop,n=len(z),lo=l,hi=u,mean=z.mean(),std=z.std(),median=z.median(),changed=(x.loc[z.index]!=z).sum(),diff_archived_w=(~np.isclose(z,d.loc[z.index,k+'_w'],atol=1e-10,rtol=1e-10)).sum() if k in fin else None))
    save(stats,'winsor',5)
    save(d[controls+['Trust_Score_EW','delay_days','delay_dum','exceed_ext']][mask].corr().rename_axis('field').reset_index(),'historical_correlations',3)
    save(d[mask][['delay_days','delay_dum','long_delay','long_delay_30d','exceed_ext','Trust_Score_EW','CREDIBILITY','TIMELINESS','INTEGRITY','CONSISTENCY','TRANSPARENCY']].describe().T.rename_axis('field').reset_index(),'descriptives',3)
    save(d.groupby(['sprate'],dropna=False).size().reset_index(name='n'),'rating_codes',5)
    txt=g.narrative_clean.fillna('')
    trans=signs[['flag_specific_cause','flag_owner_act','flag_testable_time']].astype(int).reindex(n.index)
    trans.columns=['specific_reason','responsible_action','time_signal']
    trans['annual_target']=(g.state.eq('observed')&trans.time_signal.eq(1)).astype(int)
    trans['past_reference']=txt.str.contains(r'\b(?:previous|prior|last|preceding)\s+(?:annual|fiscal|year|filing|report|form)',case=False).astype(int)
    trans['disclosure']=trans[['specific_reason','responsible_action','annual_target','past_reference']].mean(axis=1).where(g.I.notna()&g.C.notna())
    from sklearn.feature_extraction.text import HashingVectorizer
    X=HashingVectorizer(n_features=2**19,alternate_sign=False,ngram_range=(1,2)).transform(txt)
    pos=dict(zip(g.index,range(len(g))))
    for _,z in g.sort_values('notice_date').groupby('gvkey'):
        for k,r0 in z.iterrows():
            if not txt[k].strip() or r0.report_period>r0.notice_date:continue
            e=z[(z.notice_date<r0.notice_date)&(z.report_period<r0.report_period)&(z.report_period<=z.notice_date)&z.narrative_clean.notna()]
            if len(e) and e.notice_date.eq(e.notice_date.max()).sum()==1:
                b=e.index[-1]
                trans.loc[k,'prior_text_date']=e.loc[b,'notice_date'];trans.loc[k,'continuity']=X[pos[k]].multiply(X[pos[b]]).sum()
    m=m.join(trans)
    vint=read(ROOT/'output/study/private/vintage_review.csv')
    vet=vint[(vint.selected_filed<vint.notice_filed)&vint.prior_year.eq('True')&vint.amended.eq('False')&vint.revision.eq('False')&vint.selected_form.eq('10-K')&vint.selected_accession.eq(vint.original_accession)&vint.unit.eq('USD')&vint.selected_filed.ne('')&(vint.period_end<vint.notice_period)]
    for k in ['assets','net_income']:
        refs=set(zip(*[vet.loc[vet.field.eq(k),j] for j in ['accession','notice_period','notice_filed']]))
        m['public_candidate_'+k]=[x in refs for x in zip(m.accession,m.report_period,m.notice_date)]
    m['pit_authorized']=False
    m['screen_failures']=pd.DataFrame({'annual':~g.original_supplied,'term':~g.schedule_supported,'early':g.days_ordinary<0,'relief':g.relief_window,'SEC':g.SEC_disagree,'notice':~g.notice_timely,'box':~g.assumed_B,'C':g.C.isna(),'I':g.I.isna(),'T':g['T'].isna()}).apply(lambda z:compact(z[z].index),axis=1)
    assert m.screen_failures.eq('').equals(g.complete)
    assert set(fl.index[fl.mapped_industry])==set(link.loc[link.six_plus_sic_industry=='True',KEY])
    m['extra_pair_header']=m.index.isin(read(P/'header_review.csv').query("aligned=='True'").groupby(KEY).size().loc[lambda x:x==2].index)
    save(m.groupby(['main','missing_C','extra_pair_header']).size().reset_index(name='n'),'evidence_integration',4)
    save(m[trans.columns.drop('prior_text_date').tolist()+['C','I','TS_PRIMARY','complexity','severity','words']].describe().T.rename_axis('field').reset_index(),'transparency',10)
    save(m[['disclosure','continuity','C','I','TS_PRIMARY','complexity','severity','words']].corr().rename_axis('field').reset_index(),'language_links',10)
    save(m.reset_index(),'NT10K_Master_All_Variables')
    disk=read(P/'NT10K_Master_All_Variables.csv').set_index(KEY)
    for row in checks:row['master_equal']=disk[row['field']].eq(n[row['field']]).sum()
    assert disk[n.columns].equals(n)
    save(checks,'preservation',2)
    parquet(m.reset_index(),'NT10K_Master_All_Variables')
    t=m[g.main].reset_index()
    save(t,'NT10K_Final_Scientific_Analysis');parquet(t,'NT10K_Final_Scientific_Analysis')
    for k in ['Trust_Score_Components','Historical_Timeliness_Evidence','Corrected_Outcome_Labels','Feature_Availability_Ledger','Final_Model_Predictions']:shutil.copyfile(V/(k+'.csv'),P/(k+'.csv'))
    dd=tab('Dictionary',16).set_index('variable').definition.to_dict()
    defs=[]
    for k in m:
        origin='raw' if k in n else 'archive' if k.startswith('prof__') else 'processed' if k.startswith('processed__') else 'P1 checks' if k.startswith('rubric__') else 'V2' if k.removeprefix('science__') in g else 'master.py'
        defs.append(dict(field=k,source=origin,source_field=k.split('__')[-1],type=str(m[k].dtype),missing=(m[k].isna()|m[k].eq('')).sum(),definition=dd.get(k.removeprefix('science__'),k.split('__')[-1].replace('_',' ')),derivation={'raw':'literal parsed source cell','archive':'verbatim by retained source key','processed':'verbatim by retained firm-year','P1 checks':'submission language rules','V2':'V2 build and dictionary','master.py':'see data guide and named construction'}[origin]))
    for k in ['Variable_Definitions','Data_Provenance_Ledger']:save(defs,k)
    save(defs,'field_map',2)
    print(load('reconciliation').iloc[:,0:4].to_string(index=False))
if __name__=='__main__':run()
