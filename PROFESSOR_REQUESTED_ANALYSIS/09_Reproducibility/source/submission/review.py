"""Coordinator-only blinded sheets and case-bootstrap intervals."""
from .base import *
from TRUST_SCORE_V2.language import GROUPS
from TRUST_SCORE_V2.review import BINARY,agreement,UNKNOWN
from src.features import pilot
import zipfile,html,csv
CHECKS=[i+'.'+k for i,ks in GROUPS.items() for k in ks]+BINARY
def kit(frame,role,book):
    page=['<!doctype html><meta charset="utf-8"><title>Independent disclosure reading</title><style>body{margin:45px auto;max-width:730px;font:18px/1.55 Georgia}article{border-top:1px solid #48617b}p{white-space:pre-wrap}</style><h1>Annual notices</h1>']
    rows=[]
    for r in frame.sort_values('blind_id').sample(frac=1,random_state=104729+ord(role)).itertuples():
        page.append(f'<article><h3>{html.escape(r.blind_id)} &nbsp; {html.escape(r.notice_date)}</h3><p>{html.escape(r.narrative_clean)}</p></article>')
        for k in CHECKS:rows.append(dict(case=r.blind_id,check=k,rating='',excerpt='',note='',reader_code=''))
    files={'notices.html':''.join(page).encode(),'checks.csv':pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'manual.md':book.encode()}
    with zipfile.ZipFile(P/f'blinded_{role}.zip','w') as z:
        for k,b in files.items():z.writestr(zipfile.ZipInfo(k),b,compress_type=zipfile.ZIP_DEFLATED)
def validate(df,frame):
    text=frame.set_index('blind_id').narrative_clean.to_dict()
    require(set(df)=={'case','check','rating','excerpt','note','reader_code'} and df.reader_code.nunique()==1 and df.reader_code.iloc[0].strip(),'reader')
    require(len(df)==len(frame)*len(CHECKS) and set(zip(df.case,df.check))=={(c,k) for c in text for k in CHECKS},'coverage')
    for r in df.itertuples():
        require(r.rating in UNKNOWN|{'0','1'},'rating')
        if r.rating in UNKNOWN:require(r.note.strip(),'reason')
        if r.rating=='1':require(r.excerpt.strip() and r.excerpt in text[r.case],'individual excerpt')
    wide=df.pivot(index='case',columns='check',values='rating').apply(pd.to_numeric,errors='coerce')
    for i,keys in GROUPS.items():wide[i]=wide[[i+'.'+k for k in keys]].sum(axis=1,min_count=4)
    return wide
def metrics(a,b,levels=2):
    a=np.asarray(a,int);b=np.asarray(b,int)
    z=agreement(a,b,levels)
    x=a>=levels//2;y=b>=levels//2
    tp=int((x&y).sum());fp=int((x&~y).sum());fn=int((~x&y).sum());tn=int((~x&~y).sum())
    return dict(**z,sensitivity=z['recall'],specificity=tn/(tn+fp) if tn+fp else np.nan,tp=tp,fp=fp,fn=fn,tn=tn)
def compare(x,y,name):
    require(x.index.equals(y.index) and set(x)==set(y),'paired cases')
    rows=[];cells=[]
    for k in x:
        ok=x[k].notna()&y[k].notna()
        a=x.loc[ok,k].to_numpy(int);b=y.loc[ok,k].to_numpy(int)
        lev=5 if k in ITEMS else 2
        stats=metrics(a,b,lev)
        for i in range(lev):
            for j in range(lev):cells.append(dict(check=k,predicted=i,reference=j,n=int(((a==i)&(b==j)).sum())))
        if len(a)>1:
            sims=pd.DataFrame([metrics(a[ix],b[ix],lev) for ix in np.random.default_rng(104729).integers(len(a),size=(1000,len(a)))])
            for v in sims:
                stats[v+'_valid']=sims[v].count()
                stats[v+'_low'],stats[v+'_high']=sims[v].quantile([.025,.975])
        rows.append(dict(check=k,paired=len(a),unknown=len(ok)-len(a),**stats))
    save(rows,name+'_agreement',True);save(cells,name+'_confusion',True)
def pilot_frame():
    seed=json.loads((ROOT/'config/settings.json').read_text(encoding='utf-8-sig'))['seed']
    f=pilot.read_frame(ROOT,seed)
    a,_,_=pilot.calibration_sample(f[f.partition=='pilot'],seed)
    require(len(a)==a.group.nunique()==60 and set(a.blind_id)==set(read(AUD/'pilot/coordinator.csv').blind_id),'pilot')
    return a
def run():
    frame=pilot_frame()
    manual=(OLD/'docs/TRUST_SCORE_V2_CODEBOOK.md').read_text(encoding='utf8').split('## Separate historical')[0]
    labels='\n'.join('- '+k+' in order — '+', '.join(v) for k,v in GROUPS.items())
    book="""# Independent reading instructions, corrected edition

These instructions supersede the scoring entry format in the reference anchors below. Complete every checks.csv row. Each item has four checks, in the order of its four criteria. Enter one of 1, 0, M, NA or U per check. Enter a separate exact contiguous excerpt for EVERY positive criterion, sufficient to demonstrate that criterion. Copy text exactly as displayed. Use the same span twice only when it supports both checks independently. For a relationship include the subject, action and object and explain any cross-sentence link in note. Keep unknown, demonstrably inapplicable and unreadable evidence distinct and explain each exception. A score requires all four checks. The coordinator calculates the sum divided by four. Do not enter a general positive item excerpt or a computed score.

"""+labels+"""

The final eight binary fields also require exact supporting text for 1. Record each distinct plan or revision in the Plan notes, with target wording, conditions and any withdrawal. An audit review submission, other report, tax filing, or unrelated date cannot satisfy annual filing criteria. A passive action with no identifiable agent gives no responsibility credit. Attendance is not responsibility. Do not convert yearless dates or relative periods. A bare time request does not establish progress. Resolve explicit revisions only with clear scope and chronology. A contradiction without a reconciliation requires M for disputed progress and consistency. Rate C4 as NA only when there is explicitly one position or task and no comparison is possible. Lack of sufficient context is M. Repetition adds no evidence. A severe allegation does not automatically lower the rating.

Use only notices.html. Store checks.csv as UTF-8 text with one anonymous reader code. Do not search the issuer or discuss the task. Provide a signed independence declaration separately to the coordinator. A third reader must independently code all cases before seeing the conflict list.

"""+manual
    write(T/'UPDATED_HUMAN_VALIDATION_CODEBOOK.md',book)
    for role in 'ABC':kit(frame,role,book)
    folder=P/'returns';folder.mkdir(exist_ok=True)
    responses={}
    for k in ['A','B','C','resolution']:
        if (folder/(k+'.csv')).exists():
            df=read(folder/(k+'.csv'))
            responses[k]=(df,validate(df,frame))
    readers=[df.reader_code.iloc[0].strip().casefold() for k,(df,v) in responses.items() if k!='resolution']
    require(len(readers)==len(set(readers)),'independence')
    if {'A','B'}<=responses.keys():
        a,b=responses['A'][1],responses['B'][1]
        compare(a,b,'reader')
        raw=[responses[k][0].set_index(['case','check']).rating.rename(k) for k in ('A','B','C') if k in responses]
        dispute=pd.concat(raw,axis=1)
        save(dispute[dispute.nunique(axis=1)>1].reset_index(),'disagreements',True)
        if 'resolution' in responses:
            require('C' in responses,'blind third review required')
            gold=responses['resolution'][0].set_index(['case','check'])
            mismatch=dispute.ne(gold.rating,axis=0).any(axis=1)
            require(gold.note[mismatch].str.strip().ne('').all(),'explain differences')
            g=frame[[KEY,'blind_id']].merge(read(P/'signals.csv'),on=KEY,validate='1:1').set_index('blind_id')
            vals={k:pd.to_numeric(g['flag_'+k.split('.')[1]]) for k in CHECKS if '.' in k}
            vals.update({i:pd.to_numeric(g[i])*4 for i in ITEMS})
            from .language import extract
            texts=frame.set_index('blind_id')
            vals['Explicit']=pd.Series({c:int(any(x['kind']=='explicit' for x in extract(t.narrative_clean,t.notice_date)[2])) for c,t in texts.iterrows()})
            vals.update({k:pd.to_numeric(g[col]) for k,col in zip(['Plan','Conditional','Denial','Actor','Remedy','Specific','Severity'],['plan','conditional','denial','flag_owner_act','flag_response','flag_specific_issue','severity'])})
            pred=pd.DataFrame(vals)
            pred.loc[g.state=='unusable',:]=np.nan
            pred.loc[g.C4=='',[k for k in CHECKS if k.startswith('C4.')]]=np.nan
            compare(pred.sort_index(),responses['resolution'][1],'screen')
    print('Pilot sheets',len(responses))
if __name__=='__main__':run()

