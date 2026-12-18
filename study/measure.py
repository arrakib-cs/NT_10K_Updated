"""Contextual candidates. Does not use subsequent filing data for extraction."""
import re, json, math
from datetime import datetime
from scipy.stats import norm
from src.features import pilot
from src.utils.core import KEY
from study.evidence import ROOT,BASE,P,T,K,table,read,require,digest,pd,np
MONTH=r'(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)'
DATE=re.compile(r'\b(?:'+MONTH+r'\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+20\d\d|\d{1,2}/\d{1,2}/20\d\d)\b',re.I)
PLAN=re.compile(r'\b(expects?|anticipates?|plans?|intends?|believes?|hopes?|will|commits?|undertakes?|promises?|shall|agrees?)\b[^.;]{0,100}?\b(fil(?:e|ing|ed)|submit)\b',re.I)
PAT={
'owner':r'\b(?:auditors?|management|audit committee|controller|chief financial officer|accountants?|board)\b.{0,65}\b(?:review|investigat|reconcil|test|assess|complet|prepar|evaluat|identif|engag|perform)\w*',
'repair':r'\b(?:remediat|correct|reconcil|implement|restat|hire|engag)\w*.{0,65}\b(?:controls?|weakness\w*|accounts?|staff|systems?|polic\w*|procedures?|auditors?|statements?)\b',
'checkpoint':r'\b(?:completed|finished|resolved|approved|engaged|identified|submitted|finalized)\b.{0,75}\b(?:audit\w*|report|review|assessment|investigation|testing|statements?|weakness\w*|agreement)\b',
'quantified':r'(?:\$\s?[\d,]+(?:\.\d+)?|\b\d+(?:\.\d+)?\s*(?:million|billion|%))',
'severity':r'\b(?:material weakness\w*|going concern|restatement|fraud|bankruptcy|default|investigation|liquidity crisis)\b',
'cause_detail':r'\b(?:because|due to|result of|attributable to|related to)\b.{0,110}\b(?:valuation|impairment|acquisition|merger|reconciliation|revenue recognition|inventory|tax\w*|derivative\w*|audit|internal controls?)\b'}
def dateparse(text):
    s=re.sub(r'(?<=\d)(st|nd|rd|th)\b|,|\.', '',text,flags=re.I)
    s=re.sub(r'\bSept\b','Sep',s,flags=re.I)
    for f in ['%B %d %Y','%b %d %Y','%m/%d/%Y']:
        try:return datetime.strptime(s,f).date().isoformat()
        except ValueError:pass
    return ''
def parse(text,origin):
    spans=[];targets=set();classes=set()
    features=dict.fromkeys([*PAT,'forecast','explicit','conditional','relative','negated','rule_reference','dated','invalid_horizon'],0)
    for m in re.finditer(r'[^;!?\n]+?(?=;|!|\?|\n|(?<!\b[A-Z][a-z]{2})\.(?:\s|$)|$)',text):
        s=m[0]
        def mark(k,left,right,kind=''):
            features[k]=1
            spans.append((k,m.start()+left,m.start()+right,s[left:right],kind))
        for k,pat in PAT.items():
            for z in re.finditer(pat,s,re.I):
                if k in ('owner','checkpoint','repair') and re.search(r'\b(?:not|never|yet to|unable to)\b',s[max(0,z.start()-20):z.end()],re.I):continue
                mark(k,*z.span())
        for z in PLAN.finditer(s):
            before=s[max(0,z.start()-35):z.start()]
            after=s[z.end():z.end()+165]
            if re.search(r'\b(?:10-?Q|8-?K|quarterly report|registration statement|extension request|this notification)\b',after[:62],re.I):continue
            if re.search(r'\b(?:not|never|unable|cannot|no longer|unlikely|fail\w*|no assurance)\b',before+z[0],re.I):
                mark('negated',*z.span());continue
            if re.search(r'\b(?:if|subject to|assuming|provided that|contingent|upon|once|depending|unless)\b',s,re.I):
                kind='conditional'
            elif re.match('commit|undertake|promise|agree',z[1],re.I):kind='explicit'
            else:kind='forecast'
            statutory=re.search(r'\b(?:within|no later than|not later than|during|before the end of)\b.{0,30}?(?:fifteen|15)(?:\s*\(15\))?(?:\s+calendar)?[- ]*days?\b|\bextension period\b',after,re.I)
            if statutory:
                mark('rule_reference',z.end()+statutory.start(),z.end()+statutory.end(),kind)
                if kind=='explicit':kind='rule_reference'
            classes.add(kind);mark(kind,*z.span())
            rel=re.search(r'\b(?:within|no later than|not later than|during|before the end of)\b.{0,42}?(?:days?|extension period)\b',after,re.I)
            if rel:
                mark('relative',z.end()+rel.start(),z.end()+rel.end(),kind)

            for dt in DATE.finditer(after):
                pref=after[:dt.start()]
                if not re.search(r'\b(?:by|before|on|no later than|not later than|prior to)\s*$',pref,re.I):continue
                if re.search(r'(?:ended|ending|as of|due|dated|announced|effective)\s+(?:on\s*)?$',pref,re.I):continue
                day=dateparse(dt[0])
                if not day or not origin or day<origin or re.search(r'(?:prior to|(?<!or )before)\s*$',pref,re.I):
                    mark('invalid_horizon',z.end()+dt.start(),z.end()+dt.end(),kind);continue
                targets.add((kind,day));mark('dated',z.end()+dt.start(),z.end()+dt.end(),kind)
    unique=not features['rule_reference'] and len(targets)==1 and len(classes)==1 and not features['negated'] and not features['invalid_horizon']
    kind,day=next(iter(targets)) if unique else ('','')
    features.update(horizon=day,horizon_type=kind,claim_classes='|'.join(sorted(classes)),conflicting=int(bool(targets) and not unique))
    if not text.strip():features={k:None for k in features}
    return features,spans
def fulfilled(day,actual,origin):
    return int(actual<=day) if day and actual and origin and actual>=origin and day>=origin else None
def measure(d,idcol,origin,text,actual,name):
    items=[];quotes=[]
    for key,start,body,end in d[[idcol,origin,text,actual]].itertuples(index=False,name=None):
        row,marks=parse(body,start)
        items.append({idcol:key,**row,'by_target_proxy':fulfilled(row['horizon'],end,start)})
        quotes.extend((key,*x) for x in marks)
    table(pd.DataFrame(quotes,columns=[idcol,'cue','start','end','quote','claim_type']),name+'_spans',True)
    r=d.merge(pd.DataFrame(items),on=idcol,validate='1:1')
    table(r.drop(columns=[text]),name+'_commitments',True)
    cols=[*PAT,'forecast','explicit','conditional','relative','negated','rule_reference','dated','invalid_horizon','conflicting']
    table([dict(feature=k,n=r[k].count(),present=r[k].sum(),rate=r[k].mean()) for k in cols],name+'_cues')
    table(r[r.horizon.fillna('').ne('')].groupby('horizon_type').agg(targets=('horizon','size'),comparable=('by_target_proxy','count'),by_target=('by_target_proxy','sum')).reset_index(),name+'_horizons')
    return r
def pilot_stage():
    seed=json.loads((ROOT/'config/settings.json').read_text(encoding='utf-8-sig'))['seed']
    pool=pilot.read_frame(ROOT,seed)
    frame,_,_=pilot.calibration_sample(pool[pool.partition=='pilot'],seed)
    hold=pool[pool.partition=='validation']
    require(len(frame)==60 and set(frame.blind_id)==set(read(ROOT/'output/audit/pilot/coordinator.csv').blind_id)
        and set(frame.group).isdisjoint(hold.group),'pilot drift')
    dest=P/'pilot';dest.mkdir(exist_ok=True)
    manual=ROOT/'docs/HUMAN_VALIDATION_PROTOCOL.md'
    state,_=pilot.process_stage('pilot',frame,ROOT/'data/external/validated/annotations/pilot',dest,pilot.manual_labels(manual),digest(manual))
    state.update(reserve=len(hold),groups=hold.group.nunique(),pilot_groups=frame.group.nunique(),manual=digest(manual))
    (T/'pilot_state.json').write_text(json.dumps(state,indent=2))
    rows=[]
    for rate in [.02,.05,.1,.2,.3,.5]:
        from scipy.stats import binom
        # simultaneous sensitivity and specificity for two core endpoints
        count=math.ceil(.25*(norm.ppf(1-.05/8)/.075)**2)
        n=count*2
        while binom.cdf(count-1,n,rate)+binom.cdf(count-1,n,1-rate)>.05:n+=1
        rows.append(dict(prevalence=rate,required_per_class=count,independent_groups=n,
                         available_groups=hold.group.nunique(),possible_under_assumptions=n<=hold.group.nunique()))
    table(rows,'precision')
def run(panel):
    pilot_stage()
    d=panel[[KEY,'notice_date','narrative_clean','provided_actual_date','PART2_B_CHECK','C_raw','I_raw','word_count','C_plan','I_owner','I_status','provided_delay']].copy()
    r=measure(d,KEY,'notice_date','narrative_clean','provided_actual_date','local')
    r['log_words']=np.log1p(pd.to_numeric(r.word_count,errors='coerce'))
    r['claim']=r[['conditional','explicit','forecast']].max(axis=1)
    r['accountable_work']=r[['owner','repair','checkpoint']].max(axis=1)
    r['detail']=r[['cause_detail','quantified']].max(axis=1)
    cols=['C_raw','I_raw','log_words','severity','claim','accountable_work','detail','dated',*list(PAT)[:-2]]
    table(r[cols].corr(method='spearman').rename_axis('measure').reset_index(),'context_spearman')
    table(r.dropna(subset=['claim','C_plan']).groupby(['C_plan','claim','severity']).size().reset_index(name='n'),'claim_disagreement')
    return r
def sample_stage():
    s=read(P/'sample_panel.csv')
    return measure(s,'draw_key','notice_date','narrative','candidate_actual','S1')
