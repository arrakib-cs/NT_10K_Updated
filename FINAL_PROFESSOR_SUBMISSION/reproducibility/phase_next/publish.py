"""Generate aggregate reporting for the separately versioned incremental stage."""
import hashlib,json,html
from pathlib import Path
import pandas as pd
from src.utils.core import ROOT,digest,save,require
from phase_next.run import BASE,OUT,PRIVATE,code
def write(p,s):p.write_text(s,encoding='utf8')
def read(k):return pd.read_csv(OUT/(k+'.csv'))
def ledger():
    d=pd.read_csv(ROOT/'docs/RESEARCH_AUDIT_TRACKER.csv',dtype=str,keep_default_na=False)
    require(len(d)==d.issue_id.nunique()==56,'audit scope')
    updates=[
        ([1,4,5,6,25,27,54,55],'document_checks','198 objects checked against filing metadata. Administrative screens only. Issuer review and continuous follow-up remain separate.'),
        ([2,49,51],'finance_checks','As-filed candidate source and timestamp checks completed. Unverified historical units and mapping block financial prediction.'),
        ([3,14,47],'annual_windows','Ordinary annual history and missingness measured before each notice. Timeliness and fulfillment require independent evidence.'),
        ([7,10,11,12,13,15,16,45,46,56],'context_flags','Context disagreements and support measured. The pilot is ready. Held-out labels remain unavailable.'),
        ([8,18,19,21,22,23,26,50,52,53],'reversal_models','Pooled and within slopes separated on a common sample. Dynamic histories and selection preclude causal claims.'),
        ([9,17,20,24,33,34,35,36,37,38,39,40,48],'matched_differences','Paired ridge tests isolate inputs and penalties. No test-driven tuning or revised deployment claim.'),
        ([28,29,30,31,32],'integration','No new security or market data entered. Prior market coverage restrictions remain.'),
        ([41,42,43,44],'human_comparison','No independent validation or priority claim. No change to the historical literature review.')]
    d['prior_status']=d.status
    for ids,k,detail in updates:
        mask=d.issue_id.astype(int).isin(ids)
        d.loc[mask,'current_review']=detail
        d.loc[mask,'current_evidence']='output/next/tables/'+k+('.json' if k=='integration' else '.csv')
    require(d.current_review.notna().all(),'issue gap')
    d['disposition_basis']='Scope unchanged. '+d.remaining_limitation
    save(d,ROOT/'docs/RESEARCH_AUDIT_CURRENT.csv')
    extra=[
        ('P01','Market score version','Missing fourth term and variable denominator','Different score construct','Retain separate arithmetic','output/final/exhibits/archive_rules.csv','Generator unavailable','PARTIALLY_RESOLVED'),
        ('P02','History feedback','Current outcome enters later T','Within slope reversal','Frozen and lagged history and hybrid models','reversal_models.csv','No demonstrated instruments or exogenous variation','BLOCKED_RESEARCH_DECISION'),
        ('P03','Selection','History required','Incomplete coverage','Fixed-cohort model contrasts','matched_differences.csv','No population forecast','PARTIALLY_RESOLVED'),
        ('P04','Sparse context','Clause restrictions and short role lists','Systematic omissions possible','Blind pilot and disagreement ledger','context_flags.csv','No human error rates','BLOCKED_HUMAN_VALIDATION'),
        ('P05','PIT support','Sparse cash and debt tags','Extreme selection','Accession, field and denominator review','finance_checks.csv','Historical vintage review required','BLOCKED_DATA_REQUIRED'),
        ('P06','Deadline evidence','Administrative clocks and revisions','Misclassification','Second document comparison','pair_checks.csv','Independent response and legal review required','BLOCKED_HUMAN_VALIDATION')]
    save(pd.DataFrame(extra,columns=['id','problem','cause','consequence','correction','evidence','limitation','status']),BASE/'additional_issues.csv')

def index():
    metrics=read('matched_metrics').set_index('model')
    delta=read('matched_differences')
    def interval(k,b,metric='roc_auc'):
        r=delta[(delta.model==k)&(delta.reference==b)&(delta.metric==metric)].iloc[0]
        return f'{r.estimate:+.5f} [{r.low:+.5f}, {r.high:+.5f}]'
    require(abs(metrics.loc['tuned_M1','roc_auc']-.63653)<.00001 and len(delta)==90,'Reassess forecast report')
    page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Annual filing delays | Matched comparisons</title><style>body{margin:auto;padding:4vw 5vw;max-width:1010px;color:#163548;background:#f8f7f4;font:16px/1.55 system-ui}h1,h2{font-family:Georgia,serif;line-height:1.1;font-weight:500}h1{font-size:clamp(34px,5vw,54px);max-width:880px}h2{font-size:28px}small{letter-spacing:.12em;color:#086a68;font-weight:700}section{background:white;border-top:3px solid #15736a;padding:12px 25px;margin:24px 0}table{font-variant-numeric:tabular-nums;width:100%;border-collapse:collapse;text-align:right;font-size:14px}td,th{padding:8px;border-bottom:1px solid #ccc}tr>*:first-child{text-align:left}div{overflow:auto}a{color:#0b716c}svg{width:100%;min-width:640px}li{margin-bottom:5px}p{max-width:85ch}button{background:#155457;color:white;border:0;padding:10px 17px;border-radius:3px;cursor:pointer}nav a{margin-right:18px}@media print{body{padding:0}section{break-inside:avoid}button{display:none}}</style>
<small>NT 10-K  /  EXPLORATORY RESEARCH</small><h1>What changed the character model’s performance?</h1><p>Adding M1 changed AUC by """+interval('tuned_M1','tuned_M0')+""". With equal training data and the same selection rule, the evidence is compatible with a small gain or loss.</p>
<nav><a href="../../docs/FOCUSED_RESEARCH_UPDATE.md">Methods and interpretation</a><a href="../final/exhibits/index.html">Earlier 22 tables</a><a href="../../docs/RESEARCH_AUDIT_CURRENT.csv">Issue ledger</a></nav>
<section><h2>Follow the sequence on 406 test notices</h2><p>The first model uses 5,821 training records. Every later row uses the same 3,861. Bar lengths start at 0.50. This sequence describes one ordering of the changes.</p>
<button id="switch">Show log loss</button><div><svg viewBox="0 0 850 342" id="plot" aria-label="Stepwise model estimates">"""
    labels=['Earlier character model','Restrict training coverage','Change history','Remove style','Change preprocessing','Include T explicitly','Add primary M1','Strengthen penalty']
    keys=['original','classic','changed_history','no_style','raw_history','explicit_T','current_M1','current_fixed']
    for metric in ['roc_auc','log_loss']:
        page+=f'<g id="{metric}" style="display:{"inline" if metric=="roc_auc" else "none"}">'
        for i,(k,label) in enumerate(zip(keys,labels)):
            v=metrics.loc[k,metric];y=34+40*i
            w=2400*(v-.5)
            color='#9e452d' if i in [1,7] else '#137970'
            page+=f'<text x="0" y="{y}" fill="#18354b">{label}</text><rect x="250" y="{y-16}" width="{w:.1f}" height="21" fill="{color}"/><text x="{261+w:.1f}" y="{y}">{v:.5f}</text>'
        page+='</g>'
    page+='</svg></div><p><a href="tables/matched_differences.csv">All paired changes and intervals</a></p></section>'
    def show(title,note,t):
        return '<section><h2>'+title+'</h2><p>'+note+'</p><div>'+t.to_html(index=False,border=0,float_format=lambda x:f'{x:.5f}')+'</div></section>'
    t=metrics.loc[['tuned_M'+str(i) for i in range(8)]+['tuned_context','tuned_wider','tuned_separate']].reset_index()
    page+=show('Hold the forecasting procedure constant','M1 remains primary. All tuning used development log loss. C denotes inverse penalty strength.',t[['model','C','roc_auc','log_loss','brier','average_precision']])
    t=read('reversal_models')
    page+=show('Where the coefficient reverses','The fixed-history comparison holds the first T value constant within each firm. All rows below use 3,154 observations.',t[t.design.isin(['pooled','firm_year','hybrid','frozen_T_True'])&t.term.isin(['M1','M2','within_M1','mean_M1','frozen_T_index'])][['design','term','estimate','lower','upper']])
    page+=show('Disclosure coverage','The alternative I measure is sparser. Coding remains independent.',read('measurement_support').query("item in ['C_raw','I_raw','C_breadth','I_breadth']")[['item','n','zero_share','one_share','values']])
    page+=show('Document evidence','Administrative matches alone cannot determine legal compliance. Zero reviewed forecast cases.',read('document_checks')[['group','n','match_cik','clock_agrees','all_header']])
    page+='<section><h2>Evidence files</h2><ul>'+''.join(f'<li><a href="tables/{p.name}">{p.stem.replace("_"," ").title()}</a></li>' for p in sorted(OUT.glob('*')) if p.is_file())+'</ul></section>'
    page+="""<script>let loss=false;const b=document.getElementById('switch');b.onclick=()=>{loss=!loss;document.getElementById('roc_auc').style.display=loss?'none':'inline';document.getElementById('log_loss').style.display=loss?'inline':'none';b.textContent=loss?'Show AUC':'Show log loss'}</script></html>"""
    write(BASE/'results.html',page)

def publish():
    phase=json.loads((BASE/'analysis.json').read_text())
    require(phase['master']==digest(ROOT/'output/manifest.json') and phase['code']==code(),'phase provenance')
    require(all(digest(ROOT/p)==h for p,h in phase['files'].items()),'Phase bytes')
    ledger()
    index()
    template=ROOT/'phase_next/report.md'
    report=ROOT/'docs/FOCUSED_RESEARCH_UPDATE.md'
    if template.exists():write(report,template.read_text(encoding='utf8'))
    require(report.is_file(),'Missing focused research report')
    lock=dict(scope='Local specification only. No accrual opened. Independent registration required.',recorded_at=phase['started'],
        design_sha256=digest(ROOT/'phase_next/design.json'),code=phase['code'],parent=phase['master'])
    save(lock,BASE/'design_lock.json')
    public=[p for p in OUT.iterdir() if p.is_file()]
    public+=[ROOT/k for k in ['docs/FOCUSED_RESEARCH_UPDATE.md','docs/RESEARCH_AUDIT_CURRENT.csv','output/next/results.html',
             'output/next/design_lock.json','output/next/additional_issues.csv','output/next/progress.json','run_focus.ps1']]
    public+=[p for p in (ROOT/'phase_next').iterdir() if p.suffix in ('.py','.json')]
    public+=[ROOT/'audit_tools'/k for k in ['build_independent.py','verify_independent.py']]
    phase['local_evidence_digest']=digest(BASE/'analysis.json')
    phase['files']={p.relative_to(ROOT).as_posix():digest(p) for p in public}
    save(phase,BASE/'manifest.json')
if __name__=='__main__':publish()

