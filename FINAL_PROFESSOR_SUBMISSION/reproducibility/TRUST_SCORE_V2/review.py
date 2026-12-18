"""Offline-only rating kits. No labels or keys exported to the independent release."""
from .common import *
from src.features import pilot
import html,zipfile,io
from scipy.stats import binom,beta
BINARY=['Plan','Explicit','Conditional','Denial','Actor','Remedy','Specific','Severity']
ALL=ITEMS+BINARY
UNKNOWN={'M','NA','U'}
def agreement(a,b,levels=5):
    """Two complete readers. Ordinal alpha uses pooled cumulative midpoint distances."""
    a=np.asarray(a,int);b=np.asarray(b,int)
    if not len(a):return {k:np.nan for k in ('agreement','kappa','linear_kappa','ordinal_alpha','precision','recall','f1')}
    m=np.bincount(a*levels+b,minlength=levels**2).reshape(levels,levels)
    n=m.sum()
    independent=np.outer(m.sum(0),m.sum(1))/n
    counts=m.sum(0)+m.sum(1);mid=counts.cumsum()-counts/2
    def coef(d,expected):
        den=(d*expected).sum()
        return 1-(m*d).sum()/den if den else np.nan
    dist=np.abs(np.subtract.outer(np.arange(levels),np.arange(levels)))
    alpha=coef(np.subtract.outer(mid,mid)**2,np.outer(counts,counts)/(2*(2*n-1)))
    # positive threshold is at least half, or one for dichotomous fields
    x=a>=levels//2;y=b>=levels//2
    tp=(x&y).sum()
    return dict(agreement=np.trace(m)/n,kappa=coef(dist>0,independent),linear_kappa=coef(dist,independent),
                ordinal_alpha=alpha,precision=tp/x.sum() if x.sum() else np.nan,recall=tp/y.sum() if y.sum() else np.nan,
                f1=2*tp/(x.sum()+y.sum()) if x.sum()+y.sum() else np.nan)
def estimates(a,b,ordinal,draws):
    levels=5 if ordinal else 2
    a=np.asarray(a);b=np.asarray(b)
    stat=agreement(a,b,levels)
    if len(a)<2:return {**stat,'n':len(a)}
    rand=np.random.default_rng(CFG['seed'])
    boot=pd.DataFrame([agreement(a[i],b[i],levels) for i in rand.integers(len(a),size=(draws,len(a)))])
    return {**stat,'n':len(a),**{k+s:v for s,q in [('_low',.025),('_high',.975)] for k,v in boot.quantile(q).items()},
               **{k+'_draws':v for k,v in boot.count().items()}}
def kit(frame,role,dest):
    p=frame.sort_values('blind_id').sample(frac=1,random_state=CFG['seed']+ord(role))
    rows=[];page=['<!doctype html><meta charset="utf-8"><title>Independent reading</title><style>body{max-width:760px;margin:3em auto;font:19px/1.55 Georgia}article{border-top:2px solid #16435e;padding:12px}p{white-space:pre-wrap}</style><h1>Annual notices</h1>']
    for r in p.itertuples():
        page.append(f'<article><h2>{html.escape(r.blind_id)}</h2><time>{html.escape(r.notice_date)}</time><p>{html.escape(r.narrative_clean)}</p></article>')
        rows.extend(dict(case=r.blind_id,item=k,rating='',evidence='',notes='',reader_code='') for k in ALL)
    files={'readings.html':''.join(page).encode(),'ratings.csv':pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),
           'codebook.md':(D/'TRUST_SCORE_V2_CODEBOOK.md').read_bytes(),'instructions.txt':(
        'Read codebook.md first. Open readings.html locally. Fill ratings.csv as text. Preserve all rows and identifiers. Use your anonymous reader code on every line. Copy verbatim evidence into the evidence field for positive ratings. Give notes for M, NA or U. Do not research companies, access other kits or exchange answers. Return only your CSV to the coordinator. '+('As the independent third reviewer rate all rows before seeing any disagreement report.' if role=='C' else '')).encode()}
    with zipfile.ZipFile(dest,'w') as z:
        for k,b in files.items():z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
def validate(df,frame):
    texts=frame.set_index('blind_id').narrative_clean.to_dict()
    require(set(df)=={'case','item','rating','evidence','notes','reader_code'},'sheet columns')
    require(len(df)==len(frame)*len(ALL) and set(zip(df.case,df['item']))=={(k,j) for k in texts for j in ALL},'incomplete sheet')
    require(df.reader_code.str.strip().ne('').all() and df.reader_code.nunique()==1,'reader code')
    for r in df.itertuples():
        if r.rating in UNKNOWN:
            require(bool(r.notes.strip()),'reason required')
        else:
            require(float(r.rating) in (CFG['grid'] if r.item in ITEMS else [0,1]),'scale')
            if float(r.rating)>0:require(r.evidence.strip() and r.evidence in texts[r.case],'excerpt')
    return df.set_index(['case','item']).sort_index()
def compare(a,b):
    rows=[]
    for k in ALL:
        x=a.xs(k,level='item').rating;y=b.xs(k,level='item').rating
        require(x.index.equals(y.index),'unpaired')
        valid=~(x.isin(UNKNOWN)|y.isin(UNKNOWN))
        scale=4 if k in ITEMS else 1
        rows.append(dict(item=k,unknown=int((~valid).sum()),**estimates(x[valid].astype(float)*scale,y[valid].astype(float)*scale,k in ITEMS,CFG['annotation_draws'])))
    return rows
def power():
    # Worst case two-sided exact interval over all possible successes.
    rows=[]
    for n in [300,400,500,1000,1588,2027]:
        for rate in [.02,.05,.10,.2,.5]:
            for size,rho in [(1,0),(2,.25),(3,.5)]:
                eff=int(n/(1+(size-1)*rho))
                k=int(rate*eff);j=np.arange(k+1)
                width=np.nan_to_num(beta.ppf(.975,j+1,k-j),nan=1)-np.nan_to_num(beta.ppf(.025,j,k-j+1))
                rows.append(dict(notices=n,cluster_size=size,assumed_icc=rho,effective=eff,prevalence=rate,
                 expected_positive_floor=k,p_at_least_30=binom.sf(29,eff,rate),max_marginal_half_width=max(width)/2,
                 p_both_classes_287=max(0,binom.cdf(eff-287,eff,rate)-binom.cdf(286,eff,rate))))
    save(rows,'validation_power')
def run():
    seed=json.loads((ROOT/'config/settings.json').read_text(encoding='utf-8-sig'))['seed']
    pool=pilot.read_frame(ROOT,seed)
    frame,_,_=pilot.calibration_sample(pool[pool.partition=='pilot'],seed)
    hold=pool[pool.partition=='validation']
    require(len(frame)==frame.group.nunique()==60 and set(frame.blind_id)==set(read(ROOT/'output/audit/pilot/coordinator.csv').blind_id) and set(frame.group).isdisjoint(hold.group),'pilot')
    require(hold.group.nunique()==2027,'holdout drift')
    for role in 'ABC':kit(frame,role,P/f'reader_{role}.zip')
    folder=P/'returns';folder.mkdir(exist_ok=True)
    signed={}
    for role in 'ABC':
        path=folder/(role+'.csv')
        if path.exists():signed[role]=validate(read(path),frame)
    require(len(set(d.reader_code.iloc[0].strip().casefold() for d in signed.values()))==len(signed),'same reader')
    if {'A','B'}<=signed.keys():
        a,b=signed['A'],signed['B']
        save(compare(a,b),'agreement',True)
        def normalized(s):return s.map(lambda x:x if x in UNKNOWN else str(float(x)))
        conflict=normalized(a.rating)!=normalized(b.rating)
        report=pd.DataFrame({'A':a.rating,'B':b.rating,'conflict':conflict})
        if 'C' in signed:
            report['third']=signed['C'].rating
            report['adjudicated']='';report['resolution_note']=''
        save(report.reset_index(),'coordinator_disagreements',True)
        final=folder/'resolution.csv'
        if final.exists():
            require(len(signed)==3,'third reader required')
            gold=validate(read(final),frame)
            require(gold.notes[conflict | normalized(gold.rating).ne(normalized(a.rating))].str.strip().ne('').all(),'missing resolution note')
            q=read(P/'ordinal.csv')
            auto=frame[[KEY,'blind_id']].merge(q,on=KEY,validate='1:1').set_index('blind_id')
            for k,col in zip(BINARY,['claim','explicit','condition','neg','owner_act','repair','specific','severe']):
                if col=='neg':auto[k]=frame.set_index('blind_id').filing_negation
                elif col=='specific':auto[k]=auto.C2.apply(lambda v:'' if not v else int(float(v)>=.5))
                elif col=='severe':auto[k]=auto[['control','fraud','distress','audit_problem','bad_news','complexity']].replace('',np.nan).astype(float).max(axis=1).fillna('M')
                else:auto[k]=auto[col]
            auto=auto[ALL].replace('','M').stack().rename('rating').to_frame().sort_index()
            auto.index.names=['case','item']
            save(compare(auto,gold),'pilot_screen_accuracy',True)
    power()
    store(T/'reader_status.json',dict(assigned=len(frame),sheets=len(signed),reserved=len(hold),groups=hold.group.nunique(),release=False))
if __name__=='__main__':run()

