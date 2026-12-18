from .evaluate import *
MET=['log_loss','roc_auc','brier','pr_auc','average_precision']
def stats(d,x):
    s=np.std(d,ddof=1)
    lo,hi=np.percentile(d,[2.5,97.5])
    return dict(delta=x,lower=lo,upper=hi,se=s,p=(1+(np.abs(d-x)>=abs(x)-1e-14).sum())/(len(d)+1),valid=len(d),half_gap=abs(np.mean(d[:2000])-np.mean(d[-2000:])))
def run():
    data=predictions()
    m=tab('models',10).set_index('model')
    groups={k:v for k,v in data.groupby('model')}
    primary='T2.Ridge.A.M1'
    baselines=['T2.Ridge.A.'+k for k in SETS if k!='M1']+['T1.Ridge.A.M1','T_V2.Ridge.A.M1','B5.Ridge.A.M0']
    plans={}
    def add(a,b,edge=''):
        if a==b:return
        require(m.at[a,'test_hash']==m.at[b,'test_hash'] and m.at[a,'train_hash']==m.at[b,'train_hash'],'pair '+a+' '+b)
        plans[a,b]=edge
    for (sc,alg,fam),d in m.groupby(['scope','algorithm','family']):
        names=dict(zip(d.spec,d.index))
        if sc=='available':continue
        if len(set(SETS)&set(names))==8:
            for k,l,c in EDGES:add(names[l],names[k],c)
            add(names['M1'],names['M0'],'CTI')
        elif 'M0' in names:
            for k in set(names)-{'M0'}:add(names[k],names['M0'],'inclusion')
            if 'window' in names:add(names['window'],names['M1'],'horizon')
        if sc in ('T1','T_V2','T3'):
            for k in ['M1','M6']:add(f'T2.{alg}.{fam}.{k}',names[k],'version')
        if sc=='choice':
            for k in d.index:add(k,primary,'alternative')
    for fam in 'AB':
        for k in SETS:add('current_common.Ridge.'+fam+'.'+k,'V2full.Ridge.'+fam+'.'+k,'original components')
    for k in baselines:
        if (primary,k) not in plans:add(primary,k,'primary')
    for a in ['B1','B3','B4','B5','B5T','cal','weighted','stack']:
        for k in ['M0','M1']:add(f'{a}.Ridge.A.{k}','T2.Ridge.A.'+k,'information')
    for k in ['M0','M1']:add('T2.Ridge.B.'+k,'T2.Ridge.A.'+k,'representation')
    store={};levels=[];weights={}
    for name in m.index:
        group=m.at[name,'test_hash'];key=(group,m.at[name,'prediction_id'])
        v=groups[name]
        if key not in store:
            if group not in weights:weights[group]=cluster_weights(v.gvkey,4050,SEED)
            sims=bootstrap_scores(v.y.values,v.p.values,weights[group]).iloc[:4000][MET].to_numpy()
            require(len(sims)>=2000,'insufficient bootstrap')
            store[key]=sims
        store[name]=store[key]
        for j,metric in enumerate(MET):
            lo,hi=np.percentile(store[name][:,j],[2.5,97.5])
            levels.append(dict(model=name,metric=metric,value=m.at[name,metric],lower=lo,upper=hi,valid=len(store[name])))
    rows=[];avg=[];acc={}
    for (a,b),edge in plans.items():
        x,y=groups[a],groups[b]
        require(x[KEY].tolist()==y[KEY].tolist() and x.y.tolist()==y.y.tolist(),'unpaired')
        z=m.loc[a]
        dif=store[a]-store[b]
        for j,k in enumerate(MET):
            delta=m.at[a,k]-m.at[b,k]
            pair='|'.join(sorted([m.at[a,'prediction_id'],m.at[b,'prediction_id']]))+'|'+m.at[a,'test_hash']+'|'+k
            rows.append(dict(model=a,reference=b,component=edge,scope=z.scope,algorithm=z.algorithm,family=z.family,metric=k,n=len(x),primary=a==primary and b in baselines,**stats(dif[:,j],delta),pair=pair))
            if edge in list('CTI'):acc.setdefault((z.scope,z.algorithm,z.family,edge,k),[]).append((delta,dif[:,j]))
    for (s,alg,f,c,k),values in acc.items():
        require(len(values)==4,'factorial')
        avg.append(dict(scope=s,algorithm=alg,family=f,component=c,metric=k,**stats(np.mean([v[1] for v in values],axis=0),np.mean([v[0] for v in values]))))
    d=pd.DataFrame(rows)
    u=d.drop_duplicates('pair').set_index('pair')
    d['holm_all']=d.pair.map(pd.Series(multipletests(u.p,method='holm')[1],index=u.index))
    z=d.primary&(d.metric=='log_loss');require(z.sum()==10,'primary family')
    d.loc[z,'holm_primary']=multipletests(d.loc[z,'p'],method='holm')[1]
    put(d,'pairs',12);put(d[d.primary],'primary',12);put(levels,'intervals',12);put(avg,'marginal',12)
    temporal=[]
    for a,b in [(primary,h) for h in baselines]:
        x,y=groups[a],groups[b]
        for year in sorted(x.year.unique()):
            idx=x.year.values!=year
            p,q=[evaluate(v.y.values[idx],v.p.values[idx]) for v in [x,y]]
            temporal.append(dict(model=a,reference=b,omit=year,n=idx.sum(),**{k:p[k]-q[k] for k in MET}))
    put(temporal,'calendar',12)
    print(len(plans),len(d))
if __name__=='__main__':run()
