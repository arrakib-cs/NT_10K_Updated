"""V3 content screens. All locations are zero-based half-open Unicode offsets."""
import re
from .common import *
from study.measure import DATE,dateparse
RULES={
'issuer':r'\b(?:we|the company|the registrant|management|our company|the issuer)\b',
'report':r'\b(?:annual report|form\s+10-?k(?:sb)?|10-?k|annual financial statements)\b',
'actor':r'\b(?:management|audit committee|board of directors|(?:external |independent )?auditors?|finance team|controller|chief financial officer|accounting staff|accountants?|cfo|cpa firm|audit firm)\b',
'entity':r'\b(?:[A-Z][A-Za-z&.-]+\s+){1,4}(?:LLP|LLC|Inc|Corp|PLC)\b',
'issue':r'\b(?:audit|accounting|financial statements?|inventory|valuation|impairment|revenues?|restatement|tax(?:es)?|acquisition|merger|consolidation|financing|reconciliation|internal controls?|derivatives?|investigation|staffing|material weakness(?:es)?|bankruptcy|records?|liquidity|litigation|software|receivables?|transaction)\b',
'detail':r'\b(?:inventory|goodwill|valuation|impairment|revenue recognition|restatement|deferred tax|acquisition|merger|consolidation|reconciliation|derivatives?|material weakness(?:es)?|bankruptcy|litigation|software|receivables?|convertible debt|cash flows?)\b',
'cause':r'\b(?:because|due to|result(?:ing)? (?:of|from)|caused by|relat(?:ing|ed) to|pending|owing to|as a consequence of|arising from)\b',
'action':r'\b(?:review|investigat|reconcil|test|assess|complet|prepar|evaluat|identif|engag|perform|finaliz|obtain|analyz|implement|correct|remediat|request|collect|resolv)\w*\b',
'repair':r'\b(?:remediat|correct|reconcil|implement|engag|hir(?:e|ing)|replac|resolv|retain|obtain|appoint)\w*\b',
'progress':r'\b(?:has completed|have completed|completed|substantially complete|resolved|approved|final stages?|finalized|underway|ongoing|in progress|working on|currently (?:preparing|reviewing|evaluating|working|conducting)|has engaged|have engaged)\b',
'open':r'\b(?:still|pending|outstanding|not yet|remains?|awaiting|unfinished|incomplete|unable to complete|to be completed)\b',
'condition':r'\b(?:if|subject to|assuming|provided that|upon|once|depending on|contingent|unless|until|following completion)\b',
'uncertain':r'\b(?:uncertain\w*|unable to (?:predict|estimate|determine)|cannot (?:estimate|predict|determine)|no assurance|no assurances|may not|cannot assure|not (?:yet )?known|does not expect)\b',
'voluntary':r'\b(?:undertakes?|commits?|promises?|pledges?|agrees?)\b',
'expect':r'\b(?:expect\w*|anticipat\w*|plans?|intends?|will|shall|believes?|hopes?|aims?|estimat\w*|proposes?)\b',
'withdraw':r'\b(?:withdraw\w*|rescinds?|no longer (?:expects?|anticipates?)|supersed\w*|retract\w*)\b',
'file':r'\b(?:fil(?:e|ing|ed)|submit|submitted|submission)\b',
'quantity':r'(?:\$\s?\d[\d,.]*|\b\d+(?:\.\d+)?\s*(?:million|billion|%|locations|accounts|items))',
'interval':r'\b(?:within|during|in the next|no later than|not later than|before the end of|by the end of)\s+(?:the\s+)?(?:next\s+)?(?:[\w()-]+\s+){0,4}(?:days?|weeks?|months?|extension period|grace period)\b',
'regulatory':r'\b(?:12b-25|extension period|grace period|(?:15|fifteen)(?:\s*\(15\))?[- ]*(?:calendar )?days?(?:\s+(?:after|from|following|of))?|prescribed (?:period|due date))\b',
'template':r'\b(?:without unreasonable effort or expense|as soon as (?:reasonably )?practicable|unable to file within the prescribed|reasonable detail|check (?:the )?box|subject report could not be filed)\b',
'distress':r'\b(?:going concern|default|bankruptcy|liquidity|insolvency)\b',
'control':r'\b(?:material weakness\w*|deficienc\w* in (?:internal )?control)\b',
'fraud':r'\b(?:fraud\w*|allegations?|misappropriation)\b',
'audit_problem':r'\b(?:auditor (?:change|resignation)|resign\w*|audit delay|disagreement|unable to complete (?:its |the )?audit)\b',
'complexity':r'\b(?:complex\w*|consolidation|valuation|merger|acquisition|derivative\w*)\b',
'bad_news':r'\b(?:loss(?:es)?|declin\w*|impairment|decreas\w*|adverse)\b'}
RX={k:re.compile(v,0 if k=='entity' else re.I) for k,v in RULES.items()}
SEVERITY=list(RULES)[-6:]
NEG=re.compile(r'\b(?:not|never|cannot|unable|unlikely|no longer|doesn.t|won.t|failed to|no assurance)\b',re.I)
GROUPS={'C1':['claim','claim_subject','claim_object','horizon'],
'C2':['issue','specific_issue','detail_anchor','quantified_issue'],
'C3':['checkable','owner_act','testable_time','checkpoint'],
'C4':['linked_pair','same_actor','ordered_work','consistent_target'],
'C5':['limit','dependency','condition_object','conditional_path'],
'I1':['issue','causal_issue','specific_cause','cause_consequence'],
'I2':['actor','owner_act','owner_object','responsible_stage'],
'I3':['response','repair_object','assigned_repair','repair_status'],
'I4':['open','progress','stage_object','remaining_step'],
'I5':['causal_issue','owner_object','stage_object','claim_object']}
def clauses(s):
    for m in re.finditer(r'[^;!?\n]+?(?=;|!|\?|\n|(?<!\b[A-Z][a-z]{2})\.(?:\s|$)|$)',s):
        if m[0].strip():yield m.start(),m[0]
def claims(s,origin):
    """Split repeated modal-filing relations. Retain all date alternatives without resolving ambiguity."""
    out=[]
    for offset,t in clauses(s):
        modes=sorted([m for k in ('expect','voluntary','withdraw','uncertain') for m in RX[k].finditer(t)],key=lambda m:m.start())
        files=list(RX['file'].finditer(t))
        prev=-1
        for i,f in enumerate(files):
            ms=[m for m in modes if prev<m.start()<f.start() and f.start()-m.end()<=125]
            prev=f.end()
            if not ms:continue
            a=ms[0].start()
            stop=next((m.start() for m in modes if f.end()<m.start() and any(v.start()>m.end() for v in files[i+1:])),len(t))
            tail=t[f.end():stop]
            if re.search(r'\b(?:10-?Q|8-?K|quarterly report|registration statement|this notification|extension request)\b',tail[:60],re.I):continue
            head=t[max(0,a-28):f.end()]
            neg=bool(NEG.search(head))
            if re.search(r'\b(?:has|have|already)\s+(?:been )?filed\b',head,re.I):continue
            conditional=bool(RX['condition'].search(t[:stop]))
            withdrawn=bool(RX['withdraw'].search(head))
            regulatory=bool(RX['regulatory'].search(t[a:stop]))
            rel=RX['interval'].search(tail)
            kind='withdrawal' if withdrawn else 'negation' if neg else 'rule_language' if regulatory else 'conditional' if conditional else 'explicit' if RX['voluntary'].search(head) else 'expectation'
            options=[]
            for m in DATE.finditer(tail):
                pre=tail[:m.start()]
                if not re.search(r'\b(?:by|on|before|prior to|later than|between|from|through|and|or|to)\s*$',pre,re.I):continue
                if re.search(r'(?:ended|ending|dated|due|effective|as of)\s*(?:on\s*)?$',pre,re.I):continue
                day=dateparse(m[0])
                ok=bool(day and origin and day>=origin and not re.search(r'(?:prior to|(?<!or )before)\s*$',pre,re.I))
                options.append((m[0],day if ok else ''))
            ambiguous=len(options)>1 or any(not v for _,v in options)
            out.append(dict(start=offset,end=offset+stop,quote=t[:stop],modal=ms[0][0],kind=kind,
                filed_object=bool(RX['report'].search(t[:stop])),conditional=conditional,negated=neg,withdrawal=withdrawn,
                rule_wording=regulatory,relative=rel[0] if rel else '',date_readings=json.dumps(options),
                candidate_date=options[0][1] if len(options)==1 and not ambiguous else '',ambiguous=ambiguous))
    return out
def extract(text,origin):
    if not text.strip():return {**{k:np.nan for k in ITEMS+['C','I']},'state':'unusable'},[],[]
    spans=[];flags=set();events=claims(text,origin)
    propositions=set()
    for off,t in clauses(text):
        hits={k:list(rx.finditer(t)) for k,rx in RX.items()}
        for k in ['repair','progress','action']:
            hits[k]=[m for m in hits[k] if not NEG.search(t[max(0,m.start()-18):m.start()])]
        hits['actor']+=hits['entity']
        hits['date']=list(DATE.finditer(t))
        hits['work']=hits['progress']+hits['open']
        hits['precision']=hits['quantity']+hits['date']+hits['entity']
        hits['act']=hits['action']+hits['repair']
        hits['party']=hits['issuer']+hits['actor']
        hits['bound']=hits['interval']+hits['date']
        def tag(k,start,end):
            flags.add(k);spans.append((k,off+start,off+end,t[start:end]))
        for k in list(RX)+['date']:
            for m in hits[k]:tag(k,*m.span())
        def relation(k,*keys):
            import itertools
            for seq in itertools.product(*(hits[x] for x in keys)):
                a=min(x.start() for x in seq);b=max(x.end() for x in seq)
                if b-a>145:continue
                if 'actor' in keys and 'act' in keys and seq[keys.index('actor')].end()>seq[keys.index('act')].start():continue
                tag(k,a,b);return
        for k,g in {'specific_issue':'detail','detail_anchor':'issue precision','quantified_issue':'issue quantity',
            'owner_act':'actor act','checkpoint':'work issue precision','dependency':'condition issue',
            'condition_object':'condition act issue','conditional_path':'condition issue file',
            'causal_issue':'cause issue','specific_cause':'cause detail','cause_consequence':'cause issue file',
            'owner_object':'actor act issue','responsible_stage':'actor act work','response':'repair',
            'repair_object':'repair issue','assigned_repair':'actor repair issue','repair_status':'repair work issue',
            'stage_object':'work issue','remaining_step':'open act issue','limit':'uncertain',
            'checkable':'act issue','linked_pair':'cause issue act','same_actor':'party act work',
            'ordered_work':'progress open','consistent_target':'expect file bound'}.items():relation(k,*g.split())
        propositions.update(k for k in ('issue','action','open','progress','repair','file','condition') if hits[k])
        for r in events:
            if r['start']!=off:continue
            def signal(k):tag(k,0,r['end']-off)
            if r['kind']=='rule_language':continue
            signal('claim')
            if hits['party']:signal('claim_subject')
            if r['filed_object']:signal('claim_object')
            if r['candidate_date'] or r['relative']:signal('horizon')
            if r['candidate_date']:signal('testable_time')
            if r['conditional'] or r['negated'] or r['withdrawal']:signal('limit')
    conflict=len({r['candidate_date'] for r in events if r['candidate_date']})>1 or (any(r['negated'] for r in events) and any(not r['negated'] for r in events))
    missing=set()
    if len(propositions)<2 or conflict or any(r['ambiguous'] for r in events):missing.add('C4')
    scores={k:np.nan if k in missing else sum(a in flags for a in tests)/4 for k,tests in GROUPS.items()}
    for k in 'CI':scores[k]=np.mean([scores[k+str(j)] for j in range(1,6)])
    scores.update({k:int(k in flags) for k in SEVERITY+['template','owner_act','causal_issue','repair','claim','condition','date','entity']})
    scores.update(state='conflict' if conflict else 'insufficient' if missing else 'scorable',
                  mixed_targets=int(conflict),n_claims=len(events),explicit=int(any(e['kind']=='explicit' for e in events)))
    return scores,spans,events
def panel(d):
    check_frame(d)
    rows=[];spans=[];claims_out=[]
    for r in d[[KEY,'notice_date','narrative_clean']].itertuples(index=False,name=None):
        key,origin,text=r
        scores,ev,events=extract(text,origin)
        rows.append({KEY:key,'input_sha':sha(text),**scores})
        spans.extend((key,*e) for e in ev)
        claims_out.extend({KEY:key,**x} for x in events)
    q=pd.DataFrame(rows)
    save(q,'ordinal',True);save(pd.DataFrame(spans,columns=[KEY,'signal','start','end','quote']),'spans',True)
    save(claims_out,'local_claims',True)
    return q

