from .learn import *
from src.features.primary import build_panel
def supplement():
    g=panel();d=build_panel().set_index(KEY).loc[g[KEY]]
    for k in 'CTI':g['earlier_'+k]=d[k+'_raw'].values
    require(np.allclose(g.T_V2,g.earlier_T,equal_nan=True),'legacy T')
    more=[];m=[];bounds=[]
    for i,(start,end) in enumerate(CFG['folds']):
        a,b=[q.copy() for q in split(g,start,end,'CTI')]
        def rec(name,l,r,p):
            sc,alg,fam,k=name.split('.')
            m.append(dict(model=name,scope=sc,algorithm=alg,family=fam,spec=k,trial=0,origin=start,**metrics(l,r,p,'late')))
            more.append(pd.DataFrame({KEY:r[KEY],'gvkey':r.gvkey,'model':name,'fold':i,'year':r.year,'y':r.late,'p':p,'mature':r.provided_actual_date}))
        X,_=inputs(a,b,True)
        sim=(X['char'][1]@X['char'][0].T).toarray().max(1)
        novel=~b.text_sha.isin(a.text_sha)&(sim<.90)
        for k in ['M0','M1']:
            u,v,_=score(a,b,k,'A')
            rec('newtext.Ridge.A.'+k,a,b[novel],pr('Ridge',0,*stack(*X['Strong'],u,v),a)[novel])
        cols=['earlier_'+k for k in 'CTI']
        l=a.dropna(subset=cols).copy();r=b.dropna(subset=cols).copy()
        basepair=inputs(l,r)[0]['base']
        for sc in ['V2full','current_common']:
            for fam in 'AB':
                for k,parts in SETS.items():
                    pair=basepair
                    if parts:
                        names=['earlier_'+c if sc=='V2full' else c for c in parts]
                        u,v,t,w,par=norm(l,r,names)
                        if fam=='A':u,v=t,w;bounds.append(dict(origin=start,scope=sc,spec=k,**par))
                        pair=stack(*pair,*scal(u,v))
                    rec(f'{sc}.Ridge.{fam}.{k}',l,r,pr('Ridge',0,*pair,l))
    put(bounds,'earlier_bounds',10)
    return pd.DataFrame(m),pd.concat(more)
