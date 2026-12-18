from .build import *
from professor.models import ALL,TEXT,inputs,predict,score,join,metrics,EDGES,StandardScaler,TfidfVectorizer,log_loss,threadpool_limits,estimator
from sklearn import metrics as sk
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from scipy.special import logit
from TRUST_SCORE_V2.models import proof
def pr(alg,j,x,z,a):
    if alg=='GB':return GradientBoostingClassifier(random_state=SEED,n_estimators=64,max_depth=[2,3][j],learning_rate=.06,min_samples_leaf=12).fit(x,a.late).predict_proba(z)[:,1]
    return predict(alg,j,x,z,a.late.to_numpy(),a)
def stack(x,z,u,v):return join(x,u),join(z,v)
def scal(x,z):
    s=StandardScaler()
    return s.fit_transform(np.asarray(x).reshape(len(x),-1)),s.transform(np.asarray(z).reshape(len(z),-1))
def learn():
    g=panel();cache=V/'fits';cache.mkdir(exist_ok=True)
    folds=[];ranges=[];tune=[];outer=[];near=[]
    for i,(start,end) in enumerate(CFG['folds']):
        a,b=[x.copy() for x in split(g,start,end,'CTI')]
        ab=prior(a);enrich(a,ab);enrich(b,ab)
        blocks,marks=inputs(a,b,True)
        sim=(blocks['char'][1]@blocks['char'][0].T).toarray().max(1)
        exact=b.text_sha.isin(a.text_sha);known=b.gvkey.isin(a.gvkey)
        key=lambda d:d.gvkey+'|'+d.report_period
        collision=key(b).isin(key(a))
        near.append(dict(origin=start,alpha=ab[0],beta=ab[1],train=len(a),test=len(b),seen=known.sum(),exact=exact.sum(),cosine90=(sim>=.9).sum(),same_period=collision.sum(),**marks))
        folds.append((a,b,blocks,dict(seen=known,unseen=~known,novel=~exact&(sim<.9)&~collision)))
    out=[];meta=[]
    def rec(name,i,a,b,p,j=0):
        require(len(p)==len(b) and np.isfinite(p).all(),'predictions '+name)
        model=name.split('.')
        meta.append(dict(model=name,scope=model[0],algorithm=model[1],family=model[2],spec=model[3],trial=j,origin=CFG['folds'][i][0],**metrics(a,b,p,'late')))
        out.append(pd.DataFrame({KEY:b[KEY],'gvkey':b.gvkey,'model':name,'fold':i,'year':b.year,'y':b.late,'p':p,'mature':b.provided_actual_date}))
    for alg in ALL+['GB']:
        f=cache/(alg+'.csv');m=cache/(alg+'-metrics.csv');t=cache/(alg+'-grid.csv')
        # Per-learner checkpoints are keyed by code, input bytes and protocol.
        sig=sha(''.join(digest(k) for k in (Path(__file__),V/'Final_Analysis_Dataset.csv',F/'src/protocol.md',CODE/'models.py',ROOT/'src/ml/primary.py')))
        flag=cache/(alg+'.ok')
        if flag.exists() and flag.read_text()==sig+digest(f)+digest(m)+digest(t):
            meta.extend(get(m.stem,cache).to_dict('records'));tune.extend(get(t.stem,cache).to_dict('records'))
            out.append(pd.read_csv(f,dtype={KEY:str,'gvkey':str},float_precision='round_trip'));continue
        print('fit',alg,flush=True);ii,jj,kk=len(out),len(meta),len(tune)
        starttime=time.perf_counter()
        grid={}
        for i,(a,b,X,_) in enumerate(folds):
            x,z=X[alg if alg in TEXT else 'base']
            for j in range(1 if alg=='Logit' else 2):
                p=pr(alg,j,x,z,a);grid[i,j]=p
                if i<3:tune.append(dict(algorithm=alg,trial=j,origin=CFG['folds'][i][0],loss=log_loss(b.late,p)))
        def select(i):
            losses=[]
            cut=(pd.Timestamp(CFG['folds'][i][0],1,1)-pd.Timedelta(days=7)).date().isoformat()
            for j in range(1 if alg=='Logit' else 2):
                vals=[]
                for h in range(i):
                    v=folds[h][1];ok=v.provided_actual_date<cut
                    vals.append(log_loss(v.late[ok],grid[h,j][ok]))
                losses.append(np.mean(vals))
            return int(np.argmin(losses))
        j=select(3)
        for i,(a,b,X,sub) in enumerate(folds):
            x,z=X[alg if alg in TEXT else 'base']
            if i:
                jj2=select(i)
                rec(f'nested.{alg}.A.M0',i,a,b,grid[i,jj2],jj2)
                rec(f'nested.{alg}.A.M1',i,a,b,pr(alg,jj2,*stack(x,z,*score(a,b,'M1','A')[:2]),a),jj2)
            saved={}
            for fam in 'AB':
                for k,cols in SETS.items():
                    tag=(fam if len(cols)>1 else 'A',k)
                    if tag not in saved:saved[tag]=grid[i,j] if not cols else pr(alg,j,*stack(x,z,*score(a,b,k,fam)[:2]),a)
                    rec(f'T2.{alg}.{fam}.{k}',i,a,b,saved[tag],j)
            for alt in ['T1','T_V2']:
                for k in ['M1','M6']:rec(f'{alt}.{alg}.A.{k}',i,a,b,pr(alg,j,*stack(x,z,*score(a,b,k,'A',alt)[:2]),a),j)
        for r in tune[kk:]:r.update(selected=r['trial']==j,seconds=time.perf_counter()-starttime)
        save(pd.concat(out[ii:]),f.stem,cache)
        save(meta[jj:],m.stem,cache);save(tune[kk:],t.stem,cache)
        flag.write_text(sig+digest(f)+digest(m)+digest(t))
    put(tune,'grid',10);put(near,'folds',10)
    print('alternative scores',flush=True)
    j=int(pd.DataFrame(tune).query("algorithm=='Ridge' and selected").trial.iloc[0])
    for i,(a,b,X,sub) in enumerate(folds):
        start,end=CFG['folds'][i];x,z=X['base']
        def ridge(n,pair,a=a,b=b):rec(n,i,a,b,pr('Ridge',j,*pair,a),j)
        for alt in ['T1','T_V2','T3','T2']:
            for fam in 'AB':
                for k,cols in SETS.items():
                    u,v,par=score(a,b,k,fam,alt if 'T' in cols else None)
                    if fam=='A' and cols:ranges.append(dict(origin=start,name=alt+'_'+k,**par))
                    if alt=='T2' or (alt in ['T1','T_V2'] and fam=='A' and k in ['M1','M6']):continue
                    ridge(f'{alt}.Ridge.{fam}.{k}',stack(x,z,u,v))
        for name,(u,v,par) in alternatives(a,b).items():
            ranges.append(dict(origin=start,name=name,**par))
            ridge('choice.Ridge.A.'+name,stack(x,z,*scal(u,v)))
        for name,cols in [('context',['C_context','T','I_context']),('I_four',['C','T','I_four']),('T5',['C','T5','I']),('T4',['C','T4','I']),('weak',['C','weak','I']),('strong',['C','strong','I'])]:
            _,_,u,v,par=norm(a,b,cols);ranges.append(dict(origin=start,name=name,**par))
            ridge('choice.Ridge.A.'+name,stack(x,z,*scal(u,v)))
        u,v,_=score(a,b,'M1','A')
        for key,(w,h) in {'B0':(None,None),'B1':(x,z),'B3':X['full'],'B4':stack(x,z,*stack(*X['word'],*X['char'])),'B5':X['Strong'],'B5T':stack(*X['Strong'],*score(a,b,'M6','A')[:2])}.items():
            if key=='B0':
                rec('B0.Ridge.A.M0',i,a,b,np.full(len(b),a.late.mean()));ridge('B0.Ridge.A.M1',(u,v))
            else:
                ridge(key+'.Ridge.A.M0',(w,h));ridge(key+'.Ridge.A.M1',stack(w,h,u,v))
        for k in ['M0','M1']:
            w,h=stack(x,z,*score(a,b,k,'A')[:2]);p=pr('Ridge',j,w,h,a)
            rec('weighted.Ridge.A.'+k,i,a,b,LogisticRegression(C=[.03,.3][j],class_weight='balanced',max_iter=3000).fit(w,a.late).predict_proba(h)[:,1],j)
            for scope,mask in sub.items():
                if b[mask].late.nunique()==2:rec(scope+'.Ridge.A.'+k,i,a,b[mask],p[mask],j)
        for scope in ['group','strict','T_1','T_3','T_5','cold','missing','available','no_prior']:
            for k,parts in SETS.items():
                if scope not in ('available','missing') and k not in ['M0','M1']:continue
                l,r=a.copy(),b.copy();actual=parts
                if scope=='group':
                    group=lambda q:q.gvkey.map(lambda s:int(sha(s+str(SEED))[:8],16)%4==0)
                    l=l[~group(l)].copy();r=r[group(r)].copy()
                if scope=='strict':l=l[l.strict_screen].copy();r=r[r.strict_screen].copy()
                if scope.startswith('T_'):l=l.dropna(subset=[scope]);r=r.dropna(subset=[scope])
                if scope in ['available','cold','missing','no_prior']:
                    l,r=[t.copy() for t in split(g,start,end,parts if scope=='available' else '')]
                    if scope in ['cold','no_prior']:
                        ok=lambda q:(q.prior_n==0) if scope=='cold' else (q.prior_periods==0)
                        l=l[ok(l)].copy();r=r[ok(r)].copy()
                        actual='CI' if k=='M1' else ''
                if r.late.nunique()<2:continue
                from professor.models import BASE
                med=l[BASE].median();require(med.notna().all(),'empty control')
                pair=scal(l[BASE].fillna(med),r[BASE].fillna(med))
                if scope in ['cold','missing','no_prior']:
                    if actual:
                        def imp(d):return np.column_stack([d[list(actual)].fillna(l[list(actual)].median()),d[list(actual)].isna().astype(float)])
                        pair=stack(*pair,*scal(imp(l),imp(r)))
                    ridge(scope+'.Ridge.B.'+('M2' if actual=='CI' else k),pair,l,r)
                else:
                    u2,v2,par=score(l,r,k,'A')
                    if par:ranges.append(dict(origin=start,name=scope+'_'+k,**par))
                    ridge(scope+'.Ridge.A.'+k,stack(*pair,u2,v2),l,r)
                    if scope.startswith('T_') and k=='M1':
                        uu,vv,par=score(l,r,'M1','A',scope);ranges.append(dict(origin=start,name=scope,**par))
                        ridge(scope+'.Ridge.A.window',stack(*pair,uu,vv),l,r)
    put(ranges,'bounds',10)
    put(pd.concat(out),'fold_predictions',0);put(meta,'metrics_raw',0)
if __name__=='__main__':
    with threadpool_limits(1):learn()
