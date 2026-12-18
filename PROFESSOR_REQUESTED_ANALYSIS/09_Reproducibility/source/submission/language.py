"""Corrected evidence checks. Keep the frozen rubric and calculate strict and A1 separately."""
import re,itertools
from .base import *
from TRUST_SCORE_V2.language import RX,GROUPS,SEVERITY,extract as prior
from study.measure import DATE,dateparse,MONTH
ANNUAL=r'(?:annual report(?:\s+on\s+form\s+10-?k(?:sb)?)?|(?:form\s+)?10-?k(?:sb)?)\b'
PARTY=r'(?:we|(?:our |the )?(?:company|registrant|issuer|management|firm))\b'
ACTOR=r'(?:audit committee|management|(?:independent |external )?auditors?|controller|accountants?|finance team|board of directors|chief financial officer|cfo|accounting staff|audit firm)\b'
ACTION=r'(?:complet(?:e|ed|ing|es)|finish(?:ed|ing|es)?|finaliz(?:e|es|ed|ing)|review(?:s|ed|ing)?|test(?:s|ed|ing)?|assess(?:ed|es|ing)?|investigat(?:e|ed|ing|es)|prepar(?:e|ed|ing|es)|reconcil(?:e|ed|ing|es)|resolv(?:e|ed|ing|es)|remediat(?:e|ed|ing|es)|correct(?:ed|s|ing)?|implement(?:s|ed|ing)?|evaluat(?:e|es|ed|ing)|obtain(?:ed|ing|s)?)\b'
AUX=r'(?:(?:has|had|have|did|will|is|are|was|were|not|never|recently|already|still|currently|now|just|successfully|substantially|yet|to|plans to|expects to)\s+){0,6}'
OBJECT=r'(?:(?:the|our|its|their|remaining|annual|outstanding|additional|final|required|year.end|physical|quarterly|independent|all|external|necessary)\s+){0,5}(?:'+RX['issue'].pattern+r'|balances?|goodwill|cash flows?|controls?|testing|accounts?|audit procedures?|audit work|financial reporting|annual report|bank accounts?|consolidated financial statements)(?:\s+(?:testing|work|valuation|balances?|accounts?|review|reconciliation|procedures?|records?|assessment|checks?|process))?\b'
ACTIVE=re.compile(r'\b(?P<owner>'+ACTOR+'|'+PARTY+r')\s+(?P<aux>'+AUX+r')(?P<verb>'+ACTION+r')\s+(?P<object>'+OBJECT+r')',re.I)
PASSIVE=re.compile(r'\b(?P<object>'+OBJECT+r')\s+(?P<aux>(?:has been |have been |is |was |were |are |was not |has not been |will be ))(?P<verb>'+ACTION+r')(?:\s+by\s+(?:our |the )?(?P<owner>'+ACTOR+r'))?',re.I)
MODAL=r'(?:expect(?:s)?|intend(?:s)?|plan(?:s)?|anticipate(?:s)?|will|shall|commit(?:s)?|undertake(?:s)?|promise(?:s)?|aim(?:s)?|hope(?:s)?|can(?:not)?|withdraw(?:s)?|no longer expect(?:s)?)\b'
FILING=re.compile(r'\b(?P<subject>'+PARTY+r')\s+(?:(?:does|do|not|now|currently|still|reasonably|hereby|no longer|presently|fully)\s+){0,4}(?P<modal>'+MODAL+r')\s+(?:(?:not|be|able|to|it|will|can|its|our|the|responsibility|prior|commitment|expectation)\s+){0,8}(?:file|submit|filing)\s+(?:(?:our|its|the|this|such|its delayed|a)\s+){0,2}(?P<report>'+ANNUAL+r')',re.I)
PASS_FILE=re.compile(r'\b(?P<report>'+ANNUAL+r')\s+(?:is\s+expected\s+to|will|shall|cannot|will not)\s+be\s+(?:filed|submitted)\b',re.I)
LIMIT=re.compile(r'\b(?:not|never|cannot|no longer|unable|no assurance)\b',re.I)
INABILITY=re.compile(r'\b(?P<subject>'+PARTY+r')\s+(?:is|are|was|were|will be|has been|have been|will not be)\s+(?:unable|not able|able)\s+to\s+(?:timely\s+)?file\s+(?:(?:our|its|the|this|such|a)\s+){0,2}(?P<report>'+ANNUAL+r')',re.I)
WORK=re.compile(r'\b(?:audit(?:ing)?|audited financial statements|financial statements|financial reporting|accounting (?:treatment|issues?|matters?)|internal controls?|consolidation|valuation|inventory|investigation|restatement|income taxes|business combination|acquisition|merger|impairment|revenue recognition|derivatives?|material weakness(?:es)?|reconciliation|year.end closing|financial information|annual financial results)\b',re.I)
OPERATION=re.compile(r'\b(?:complet(?:e|ion|ing|ed)|prepar(?:e|ation|ing|ed)|finaliz(?:e|ation|ing|ed)|review(?:ed|ing)?|reconcil(?:e|iation|ing|ed)|audit(?:ed|ing)|obtain(?:ing|ed)?|assess(?:ment|ing|ed)|evaluat(?:ion|ing|ed)|investigat(?:e|ing|ion)|testing|collect(?:ion|ing)|compil(?:e|ing|ation))\b',re.I)
PENDING=re.compile(r'\b(?:unable to|cannot|could not|not yet|not been|incomplete|pending|outstanding|awaiting|yet to|need(?:s|ed)? (?:additional|more) time|require(?:s|d)? (?:additional|more) time|has not|have not|delay in|not completed)\b',re.I)
ONGOING=re.compile(r'\b(?:in the process of|currently|working (?:on|to)|continu(?:es|ing) to|ongoing|in progress|in the final stages of)\b',re.I)
def context(t,mark,units):
    # Identify disclosure objects separately from assigning responsibility.
    # A recognised obstacle and a filing constraint are distinct pieces of evidence.
    if re.search(r'\b(?:tax returns?|income tax filing|registration statement|quarterly report)\b',t,re.I) and not re.search(ANNUAL,t,re.I):return
    annual=re.search(ANNUAL,t,re.I)
    lapse=PENDING.search(t)
    if annual and lapse and re.search(r'\b(?:file|filing|filed|submit|completion|complete)\b',t,re.I):
        units.add(('annual_constraint',))
    for w in WORK.finditer(t):
        obj=w[0].lower()
        pre=t[:w.start()]
        left=max(pre.rfind(';'),pre.rfind(', and '),pre.rfind(', but '))+1
        right=re.split(r',\s+(?:and|but)\s+',t[w.end():],maxsplit=1,flags=re.I)[0]
        local=t[left:w.end()]+right
        mark('issue',*w.span())
        units.add(('affected_work',obj))
        if RX['detail'].search(obj):mark('specific_issue',*w.span())
        if PENDING.search(local):
            mark('open');units.add(('status','unfinished',obj));mark('stage_object')
        if ONGOING.search(local) and OPERATION.search(local) and not LIMIT.search(local):
            mark('progress');mark('stage_object');units.add(('status','ongoing',obj))
        for op in OPERATION.finditer(pre):
            bridge=pre[op.end():]
            if not re.fullmatch(r'(?:\s+(?:of|on|for|the|of|a|our|its|their|company.s|registrant.s|required|annual|consolidated|year.end|related|financial|certain|remaining|independent|external|internal|additional|audit|and)){0,7}\s+',bridge,re.I):continue
            if LIMIT.search(pre[max(0,op.start()-16):op.start()]):continue
            mark('checkable',op.start(),w.end());units.add(('action',op[0].lower(),obj))
            if PENDING.search(local):mark('remaining_step')
            if re.search(r'\b(?:because|due to|result of|as a result of|attributable to)\b[^,;]{0,70}$',pre[:op.start()],re.I):
                mark('causal_issue');mark('linked_pair');units.add(('cause',obj))
                if RX['detail'].search(obj):mark('specific_cause')
                if annual and RX['file'].search(t):mark('cause_consequence')
        after=t[w.end():]
        if re.match(r'\s+(?:is|are|was|were|have been|has been)\s+(?:not yet |not )?(?:complete|completed|incomplete|pending|outstanding|delayed|in progress)\b',after,re.I):
            units.add(('status','reported',obj));mark('stage_object')
            if not LIMIT.search(after):mark('progress')
PREFIX=re.compile(r'^\s*,?\s*(?:on or before|no later than|not later than|by|on|before|prior to|between)\s+',re.I)
SHORT=re.compile(MONTH+r'\.?\s+\d{1,2}\b|\d{1,2}/\d{1,2}\b',re.I)
def segments(text):
    pos=0
    for sep in re.finditer(r'[;!?\n]|(?<!\bJan)(?<!\bFeb)(?<!\bMar)(?<!\bApr)(?<!\bAug)(?<!\bSep)(?<!\bOct)(?<!\bNov)(?<!\bDec)\.(?=\s|$)',text,re.I):
        if text[pos:sep.start()].strip():yield pos,text[pos:sep.start()]
        pos=sep.end()
    if text[pos:].strip():yield pos,text[pos:]
def filing(t,origin):
    hits=sorted(list(FILING.finditer(t))+list(PASS_FILE.finditer(t))+list(INABILITY.finditer(t)),key=lambda m:m.start())
    for j,m in enumerate(hits):
        tail=t[m.end():hits[j+1].start() if j+1<len(hits) else len(t)]
        if re.match(r'\s*(?:/A|amendment|on form (?:20-F|40-F)|tax return)',tail,re.I):continue
        if m.re==PASS_FILE and re.match(r'\s+by (?:our |the )?(?:auditor|accountant)',tail,re.I):continue
        date_str=day=relative='';amb=False
        pref=PREFIX.match(tail)
        rel=RX['interval'].match(tail.lstrip())
        if rel:relative=rel[0]
        if pref:
            rest=tail[pref.end():]
            dt=DATE.match(rest)
            if dt:
                date_str=dt[0];day=dateparse(date_str)
                amb=not day or day<origin or bool(re.search(r'between|prior to|(?<!or )before',pref[0],re.I) or re.match(r'\s*(?:or|and|through|to)\s+(?:by\s+)?(?:\d|'+MONTH+r')',rest[dt.end():],re.I))
            elif SHORT.match(rest):date_str=SHORT.match(rest)[0];amb=True
        negative=bool(LIMIT.search(m[0]) or re.search(r'no assurance(?: that)?\s*$',t[:m.start()],re.I))
        withdrawal=bool(re.search(r'withdraw|no longer|rescind',m[0],re.I))
        cond=bool(RX['condition'].search(t))
        rev=bool(re.search(r'\b(?:now|instead|revis\w*|supersed\w*)\b',t,re.I))
        reg=bool(RX['regulatory'].search(tail[:85]) and not day)
        kind='withdrawal' if withdrawal else 'negative' if negative else 'rule' if reg else 'conditional' if cond else 'explicit' if RX['voluntary'].search(m[0]) else 'expectation'
        yield dict(kind=kind,actor=m.groupdict().get('subject') or 'agent_unspecified',report=m['report'],
            target='' if amb or negative or withdrawal or reg else day,temporal_span=date_str,ambiguous=amb,
            relative=relative,revision=rev,conditional=cond,statement=m[0],start=m.start(),end=m.end())
def extract(text,origin):
    spans=[];flags=set();records=[];events=[];units=set();seen=set();directions={};completed=set();open_tasks=set()
    for offset,t in segments(text):
        normalized=' '.join(t.lower().split())
        if normalized in seen:continue
        seen.add(normalized)
        def mark(k,a=0,b=None):
            if b is None:b=len(t)
            flags.add(k);spans.append((k,offset+a,offset+b,t[a:b]))
        ev=list(filing(t,origin))
        context(t,mark,units)
        for x in ev:
            events.append({**x,'start':offset+x['start'],'end':offset+x['end'],'clause':t})
            if x['kind']=='rule':continue
            units.add(('filing',x['kind'],x['target'],x['relative']))
            for k in ['claim','claim_object']:mark(k,x['start'],x['end'])
            if x['actor']!='agent_unspecified':mark('claim_subject')
            if x['target'] or x['relative']:mark('horizon')
            if x['target']:mark('testable_time')
            if x['conditional'] or x['kind'] in ['negative','withdrawal']:mark('limit')
            if x['conditional'] and RX['issue'].search(t):
                mark('dependency')
                if RX['action'].search(t):mark('condition_object');mark('conditional_path')
        for pattern in (ACTIVE,PASSIVE):
            for v in pattern.finditer(t):
                owner=(v['owner'] or '').lower()
                if not owner and pattern==ACTIVE:continue
                obj=re.sub(r'^(?:its|the|our|their)\s+','',v['object'].lower())
                verb=v['verb'].lower()
                key=(owner,obj,'done' if verb.startswith(('complet','finish','finaliz')) else verb[:5])
                neg=bool(LIMIT.search(v['aux']))
                hypothetical=bool(re.search(r'\b(?:if|unless|once|assuming|when|until|provided)\b[^,;]*$',t[:v.start()],re.I))
                planned=bool(re.search(r'\b(?:will|plans|expects|to)\b',v['aux'],re.I)) or hypothetical
                done=bool(re.search('ed$',verb) and not planned)
                units.add(('work',key,neg))
                records.append(dict(owner=owner,verb=verb,object=obj,negative=neg,conditional=hypothetical,planned=planned,quoted=v[0],offset=offset+v.start()))
                if not planned:directions.setdefault(key,set()).add(neg)
                if neg or hypothetical:continue
                def rel(k):mark(k,*v.span())
                rel('issue');rel('checkable')
                if RX['detail'].search(obj):rel('specific_issue')
                accountable=bool(owner and re.fullmatch(ACTOR,owner,re.I))
                if accountable:
                    for k in ('actor','owner_act','owner_object'):rel(k)
                if done or verb.endswith('ing') and not planned:
                    for k in ('progress','stage_object'):rel(k)
                    if done:completed.add(obj)
                    if accountable:rel('responsible_stage')
                    if re.match(r'\s+(?:by|on)\s+'+DATE.pattern,t[v.end():],re.I):mark('checkpoint')
                if RX['repair'].fullmatch(verb):
                    rel('response');rel('repair_object')
                    if accountable:rel('assigned_repair')
                    if done:rel('repair_status')
        for v in re.finditer(r'\b('+OBJECT+r')\s+(?:is|are|remains?|was|still)\s+(?:still\s+)?(?:outstanding|pending|unfinished|incomplete|not yet complete)\b',t,re.I):
            obj=v[1].lower();units.add(('open',obj));open_tasks.add(obj)
            for k in ['issue','open','stage_object']:mark(k,*v.span())
            if RX['detail'].search(obj):mark('specific_issue',*v.span())
        for v in re.finditer(r'\b(?:due to|because of|caused by|arising from|owing to|pending|result of|because)\s+(?:(?:the|a|an|our|unresolved|delayed|its|ongoing|incomplete|additional|need to|completion of|delay in|audit of|review of|testing of)\s+){0,6}('+OBJECT+r')',t,re.I):
            if LIMIT.search(t[max(0,v.start()-14):v.start()]):continue
            obj=v[1].lower();units.add(('cause',obj))
            mark('issue',*v.span());mark('causal_issue',*v.span())
            if RX['detail'].search(obj):mark('specific_issue',*v.span());mark('specific_cause',*v.span())
            if ev or (RX['file'].search(t) and re.search(ANNUAL,t,re.I)):mark('cause_consequence')
            if any(obj in r['object'] and not r['negative'] for r in records):mark('linked_pair')
        for v in re.finditer(r'('+OBJECT+r')\s+(?:of|involving|totaling|covering|affecting)\s+('+RX['quantity'].pattern+r')',t,re.I):
            mark('issue');mark('detail_anchor',*v.span());mark('quantified_issue',*v.span())
        if RX['uncertain'].search(t) and (ev or re.search(ANNUAL,t,re.I)):mark('limit')
    conflict=any(len(v)>1 for v in directions.values()) or bool(completed&open_tasks)
    revised=any(r['revision'] or r['kind']=='withdrawal' for r in events)
    ambiguous=any(r['ambiguous'] for r in events)
    clash=len(set(v['target'] for v in events if v['target']))>1 or any(v['kind']=='negative' for v in events) and any(v['kind'] in ['explicit','expectation'] for v in events)
    if conflict:
        flags-=set(['progress','stage_object','responsible_stage','repair_status','ordered_work','checkpoint','same_actor','consistent_target','owner_act','owner_object','assigned_repair','repair_object','response'])
    def infer(k):
        flags.add(k);spans.append((k,0,len(text),text))
    if not conflict and not clash and not revised and not ambiguous:
        if completed and open_tasks:infer('ordered_work')
        if open_tasks and any(x['planned'] and x['object'] in open_tasks and not x['negative'] for x in records):infer('remaining_step')
        if any(a['owner'] and a['owner']==b['owner'] and a['object']!=b['object'] and not (a['negative'] or b['negative']) for a,b in itertools.combinations(records,2)):infer('same_actor')
        if len(units)>=2 and 'testable_time' in flags and ('stage_object' in flags or 'condition_object' in flags):infer('consistent_target')
    if not text.strip():state='unusable'
    elif conflict or clash or ambiguous or revised:state='unknown_conflict'
    elif len(units)>=2:state='observed' if any(k in flags for k in GROUPS['C4']) else 'absent'
    elif len(units)==1 and ((len(events)==1 and events[0]['kind'] in ('expectation','explicit') and not events[0]['conditional'] and not records) or
            (len(records)==1 and records[0]['owner'] and completed and not events)) and len(seen)==1:state='not_applicable_screen'
    else:state='unknown_scope'
    scores={k:sum(v in flags for v in keys)/4 if text.strip() and (k!='C4' or state in ('observed','absent')) else np.nan for k,keys in GROUPS.items()}
    for side in 'CI':scores[side]=np.mean([scores[k] for k in ITEMS if k.startswith(side)])
    scores['A1']=np.mean([scores[k] for k in ('C1','C2','C3','C5')]) if state=='not_applicable_screen' else scores['C']
    scores.update(state=state,conflict=conflict,plan=int(any(r['kind'] in ('explicit','expectation','conditional') for r in events) and not (clash or revised)),
                  conditional=int(any(r['conditional'] for r in events)),denial=int(any(r['kind'] in ('negative','withdrawal') for r in events)),
                  severity=int(any(RX[k].search(text) for k in SEVERITY)),template=int(bool(RX['template'].search(text))))
    return scores,flags,events,records,spans
def run():
    d=base()
    rows=[];evidence=[];chain=[];links=[]
    for rid,t,start in d[[KEY,'narrative_clean','notice_date']].itertuples(index=False,name=None):
        q,f,e,r,s=extract(t,start)
        rows.append({KEY:rid,'text_sha':sha(t),**q,**{'flag_'+k:int(k in f) for k in sorted(set(sum(GROUPS.values(),[])))}})
        links.extend({KEY:rid,**v} for v in r)
        chain.extend({KEY:rid,**v} for v in e)
        evidence.extend((rid,k,a,b,quote,k in f) for k,a,b,quote in s)
    save(rows,'signals',True);save(links,'relations',True);save(chain,'claims',True)
    save(pd.DataFrame(evidence,columns=[KEY,'flag','start','end','excerpt','active']),'spans',True)
    claims=[];audit=[]
    for r in read(S/'private/document_inspection.csv').itertuples():
        if r.role not in ('notice','notice_amendment'):continue
        q,f,e,_,_=extract(r.candidate_narrative,r.filed)
        for j,x in enumerate(e):claims.append(dict(cik=r.cik,notice=r.notice_accession,source=r.accession,role=r.role,seq=j,document_sha=r.document_sha,**x))
        audit.append(dict(role=r.role,state=q['state'],statements=len(e),dated=sum(bool(x['target']) for x in e)))
    save(claims,'SEC_claims',True)
    save(pd.DataFrame(audit).groupby(['role','state']).agg(n=('state','size'),statements=('statements','sum'),dated=('dated','sum')).reset_index(),'SEC_language')
    print(pd.DataFrame(rows).state.value_counts())
if __name__=='__main__':run()

