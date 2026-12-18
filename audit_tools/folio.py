"""Build numbered aggregate exhibits. The sole row-level read for plotting stays private."""
from pathlib import Path
import os,json,html
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'output/logs/mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.colors import TwoSlopeNorm
P=ROOT/'output/audit/primary'
D=ROOT/'output/final/exhibits'
INK='#18364b'
TEAL='#137870'
RUST='#af482c'
GREY='#577187'
def read(k):return pd.read_csv(P/(k+'.csv'))
def audit(k):return json.loads((ROOT/'output/audit'/(k+'.json')).read_text())
def setup():
    D.mkdir(exist_ok=True,parents=True)
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,
        'axes.spines.left':False,'axes.edgecolor':'#ccd9db','text.color':INK,'axes.labelcolor':INK,
        'xtick.color':INK,'ytick.color':INK,'axes.titleweight':'bold','axes.titlelocation':'left',
        'axes.titlepad':12,'figure.dpi':115,'svg.hashsalt':'NT10K','font.family':'DejaVu Sans'})
def persist(fig,name,title,note):
    fig.suptitle(title,x=.045,y=.965,ha='left',fontsize=15,fontweight='bold')
    fig.text(.045,.024,note,fontsize=8,color=GREY)
    fig.tight_layout(rect=(.023,.055,.99,.92),w_pad=2,h_pad=2)
    fig.savefig(D/(name+'.svg'),metadata={'Date':None})
    plt.close(fig)

def figures():
    setup()
    meta=read('ml_metrics')
    pairs=read('ml_paired')
    econ=read('econ_estimates')
    scores=read('private_scores')
    corr=read('score_corr').iloc[:3,1:4].values
    years=read('score_notice_year')
    f,ax=plt.subplots(2,2,figsize=(11,7.3))
    a=ax[0,0]
    t=pd.read_csv(ROOT/'output/audit/verification/attrition.csv').iloc[2:7]
    a.barh(range(5),t.remaining,color=[INK,GREY,TEAL,RUST,RUST])
    a.set_yticks(range(5),['Indexed','Notice screen','Pair metadata','Both documents','Adjudicated'])
    for j,v in enumerate(t.remaining):a.text(v+600,j,f'{v:,}',va='center')
    a.set_xlim(0,51500);a.invert_yaxis();a.set_xticks([])
    a.set_title('A   SEC evidence, separate from the supplied extract')
    a=ax[0,1]
    for c,color in zip(['C','T','I','M1'],[GREY,RUST,'#6f5193',TEAL]):
        a.plot(years.notice_year,years[c],label=c,color=color,lw=2 if c=='M1' else 1.2)
    a.legend(frameon=False,ncol=4,loc='upper right');a.set_ylim(0,1);a.xaxis.set_major_locator(MaxNLocator(6,integer=True))
    a.set_title('B   Annual means by available measure')
    a=ax[1,0]
    x=np.arange(10)
    for j,(c,color) in enumerate(zip(['C','T','I','M1'],[GREY,RUST,'#6f5193',TEAL])):
        v=scores[c].dropna()
        a.bar(x+(j-1.5)*.21,np.histogram(v,bins=np.linspace(0,1,11))[0]/len(v),.2,label=f'{c}   {len(v):,}',color=color)
    a.set_xticks(x,[f'{j/10:.1f}' for j in x]);a.set_xlabel('Lower bound of each bin, final bin includes 1')
    a.legend(frameon=False);a.set_title('C   Fraction of observed values in each bin')
    a=ax[1,1];a.imshow(corr,cmap='BrBG',vmin=-1,vmax=1,aspect='auto')
    a.set_xticks(range(3),list('CTI'));a.set_yticks(range(3),list('CTI'))
    for i in range(3):
        for j in range(3):a.text(j,i,f'{corr[i,j]:.3f}',ha='center',va='center',color='white' if i==j else INK)
    a.set_title('D   Pearson correlations among complete cases')
    persist(f,'01-measurement','01    Filing evidence and candidate score coverage',
       'Annual NT notices only. The document screen is incomplete by design. Missing history is unknown. M1 requires all three components.')
    f,ax=plt.subplots(2,2,figsize=(11,8.6))
    def forest(a,t,tags,v='estimate',lo='low',hi='high'):
        for j,(_,r) in enumerate(t.iterrows()):
            a.plot([r[lo],r[hi]],[j,j],c=GREY,lw=1.3)
            a.scatter(r[v],j,s=24,color=TEAL if r[v]>0 else RUST,zorder=3)
        a.set_yticks(range(len(tags)),tags);a.invert_yaxis();a.axvline(0,c=INK,lw=.7,ls='--')
    t=econ.query("controls=='supplied_lags' and family=='composite' and spec=='LPM' and model!='M0'")
    forest(ax[0,0],t,t.model,lo='lower',hi='upper');ax[0,0].set_title('A   Probability slopes with supplied lag controls')
    t=pairs[pairs.model.str.startswith('Ridge_composite')&pairs.added.isin(list('CTI'))&(pairs.metric=='roc_auc')].sort_values('added')
    forest(ax[0,1],t,[f'{r.reference[-2:]} → {r.model[-2:]}    +{r.added}' for r in t.itertuples()])
    ax[0,1].set_title('B   Ridge composite changes in ROC AUC')
    t=meta.query("family=='composite'").pivot(index='algorithm',columns='spec',values='roc_auc')
    a=ax[1,0]
    a.imshow(t.values,aspect='auto',cmap='Blues',vmin=t.values.min()-.04,vmax=t.values.max()+.03)
    a.set_xticks(range(8),t.columns);a.set_yticks(range(len(t)),t.index)
    for i,v in enumerate(t.values):
        for j,u in enumerate(v):a.text(j,i,f'{u:.3f}',ha='center',va='center',size=7,color='white' if u>np.median(t.values) else INK)
    a.set_title('C   ROC AUC on identical historical notices')
    t=pairs.query("metric=='roc_auc' and model in ['plus_M1','plus_CI','words','characters','topics','latent','blend','rolling']")
    forest(ax[1,1],t,t.model+' vs '+t.reference);ax[1,1].set_title('D   Incremental ROC AUC by information set')
    persist(f,'02-contrasts','02    Associations and paired forecasting comparisons',
        'Exploratory. Pointwise 95% intervals use firm clustering in A and 1,000 firm resamples in B and D. Forecasts exclude unverified financials.')
    f,ax=plt.subplots(2,2,figsize=(11,8))
    curves=read('ml_curves');cal=read('ml_calibration');groups=read('ml_groups')
    for name,color in zip(['overlap','plus_M1','blend'],[GREY,TEAL,RUST]):
        for a,key in zip(ax[0],['ROC','PR']):
            t=curves[(curves.model==name)&(curves.curve==key)]
            a.plot(t.x,t.y,c=color,label=name,alpha=.89,lw=1.4)
        t=cal[cal.model==name]
        ax[1,0].plot(t.forecast,t.observed,'o-',ms=4,color=color,label=name)
        t=groups[(groups.model==name)&(groups.group=='year')]
        ax[1,1].plot(t.level.astype(int),t.roc_auc,'o-',color=color,label=name)
    for a,title,x,y in zip(ax.flat,['A   Receiver operating characteristic','B   Precision and recall','C   Calibration by score quintile','D   Calendar stability'],
              ['False positive rate','Recall','Mean forecast','Year'],['Sensitivity','Precision','Observed share','ROC AUC']):
        a.set_title(title);a.set_xlabel(x);a.set_ylabel(y);a.legend(loc='best',frameon=False,fontsize=8)
    ax[1,1].xaxis.set_major_locator(MaxNLocator(5,integer=True))
    for a in [ax[0,0],ax[1,0]]:a.plot([0,1],[0,1],ls=':',color=GREY)
    ax[0,1].axhline(meta.prevalence.iloc[0],ls=':',color=GREY)
    persist(f,'03-forecast','03    Ranking, reliability and stability over time',
      'Overlap includes historical T and disclosure cues. Plus M1 adds the equal-weight score. Blend averages five forecast probabilities.')
    f,ax=plt.subplots(1,2,figsize=(11,6.4))
    for a,(k,t) in zip(ax,read('ml_importance').groupby('model')):
        t=t.sort_values('mean_loss_change')
        a.barh(t.feature,t.mean_loss_change,color=np.where(t.mean_loss_change>0,TEAL,RUST))
        a.axvline(0,color=GREY,lw=.7);a.set_title(k.replace('_',' '));a.set_xlabel('Mean change in log loss')
    persist(f,'04-permutation','04    Model reliance on each input',
       'Mean over 20 shuffles on held-out historical rows. Correlated features may substitute for one another. No causal interpretation.')


def render():
    figures()
    econ=read('econ_estimates')
    base=econ.query("controls=='supplied_lags'")
    core=base.query("family=='composite'")
    sens=read('econ_sensitivity')
    pairs=read('ml_paired')
    metrics=read('ml_metrics')
    scores=read('score_describe')
    formal=json.loads((ROOT/'config/extension.json').read_text())['future_design']['layers']
    a=read('ml_intervals').query("metric=='roc_auc'")[['model','low','high']]
    pred=metrics.merge(a,on='model',validate='1:1')
    grid=pred.query("family=='composite'")
    cohort=grid.n.iloc[0]
    panels=[]
    paths=[]
    def add(title,d,note,show=None,cols=None,status='Exploratory'):
        i=len(panels)+1
        name=f'T{i:02}'
        if not len(d):raise ValueError('Empty exhibit '+name)
        if show is None:show=d
        if cols is not None:show=show[cols.split()]
        d=d.copy()
        d.insert(0,'evidence',status)
        d.to_csv(D/(name+'.csv'),index=False)
        paths.append(name+'.csv')
        panels.append((name,title,note,show,status))
    add('Sample construction and verification',pd.read_csv(ROOT/'output/audit/verification/attrition.csv'),
        'Each path has its own denominator. The two source systems overlap and cannot be added.',status='Evidence inventory')
    add('Distribution of each score',scores,'Full-panel descriptive ranges. Components have different coverage. Forecasts refit all transformations inside training.')
    desc=pd.DataFrame([['C','CREDIBILITY','Plan and timing evidence','Does the plan provide a checkable horizon?'],
                       ['T','TIMELINESS','Mature past outcomes','Is the observable history complete?'],
                       ['I','INTEGRITY','Reason, owner and status','Does greater detail reflect deeper trouble?'],
                       ['M1','Primary','Equal weights','Do independent ratings support the intended meaning?']],
                       columns=['variable','domain','definition','challenge']).merge(scores[['variable','count']])
    desc['independent_labels']=0
    add('Proposed formative domains',desc,'See the measurement manual and the blinded calibration design. Independent coding is pending.',status='Candidate measures')
    add('Correlations on complete cases',read('score_corr'),'Pearson coefficients. The PCA sign is set without outcomes.')
    reg='spec model term n firms estimate se lower upper p p_holm fit incremental_fit'
    add('Primary associations',core.query("model=='M1'"),'M1 is fixed before ranking. Supplied lag fields lack verified release dates. The logit average derivative and its interval are in the CSV.',cols=reg)
    add('Eight composite specifications',econ.query("family=='composite'"),'Display shows linear probabilities with year and industry indicators and six supplied lags. M0 contributes fit only. The CSV includes all five estimators and both control sets.',core.query("spec=='LPM'"),reg)
    add('Twelve component additions',pairs[pairs.added.isin(list('CTI'))],
        'Display shows ridge composite changes in AUC. CSV contains all algorithms, composites and separate terms, with four metrics. Reweighting changes other components.',
        pairs[(pairs.metric=='roc_auc')&pairs.model.str.startswith('Ridge_composite')&pairs.added.isin(list('CTI'))].sort_values('added'),
        'reference model added estimate low high p_holm')
    add('Individual component terms',econ.query("family=='separate'"),'Ridge-free linear probability estimates are displayed. All separate-term regressions are in the CSV. Fit gains refer to the control model. See econ_nested.csv for adjacent changes.',
         base.query("family=='separate' and spec=='LPM'"),reg)
    add('Firm and year effects',econ.query("spec=='firm_FE'"),'The within sample excludes singletons. Past outcomes enter future T, so within estimates are vulnerable to feedback.',core.query("spec=='firm_FE'"),reg)
    for key,title,note in [('weighting','Alternative normalization and weighting','Rank and PCA are sensitivities. M1 remains equally weighted.'),
        ('heterogeneity','Heterogeneity in slopes','Interaction terms measure differences from reference groups. The repeat comparison uses M2 because first notices lack T.'),
        ('windows','Historical reliability windows','Estimation counts change with coverage. The components use the strictly prior, observable matched subset.'),
        ('outcomes','Alternative delay screens','Thresholds, exclusions and reporting clocks are distinct sensitivity analyses.')]:
        add(title,sens[sens.category.eq(key)],note,cols=reg)
    ml='model n roc_auc low high average_precision log_loss brier calibration_intercept calibration_slope'
    add('Algorithms with the primary measure',grid[grid.spec.eq('M1')].sort_values('log_loss'),'Ordered descriptively by log loss on the same historical cases. The baseline uses history and structured cues. Verified financial comparisons remain blocked.',cols=ml)
    add('Eight score specifications by algorithm',pred[pred.family!='extra'],'Display reports composite AUC. CSV includes 96 separate-term rows as well. The corresponding financial benchmark has zero eligible rows in ml_gates.csv.',
        grid.pivot(index='algorithm',columns='spec',values='roc_auc').reset_index())
    rows=[]
    for (key,text),proxy in zip(formal.items(),['rate','history_T',None,'overlap','plus_M1','words','blend']):
        rec=dict(layer=key,definition=text,verified_n=0,analogue=proxy,proxy_n=None,proxy_auc=None,proxy_loss=None)
        if proxy:
            r=pred[pred.model.eq(proxy)].iloc[0]
            rec.update(proxy_n=r.n,proxy_auc=r.roc_auc,proxy_loss=r.log_loss)
        rows.append(rec)
    add('Information added at each stage',pd.DataFrame(rows),'B2 has no financial substitute. B3 through B6 have supplementary analogues omitting B2. None uses a verified outcome.',status='Formal B0–B6 blocked')
    add('Narrative representations',pred.query("family=='extra' and model in ['plus_M1','word_only','words','characters','latent','topics','blend']"),
        'Word and character TF-IDF, latent semantic projection and nonnegative topics use training text only. No external language-model weights were used.',cols=ml)
    add('Held-out performance and calibration',pred,'Ridge M0–M7 shown. Full metrics include both PR integrals and confusion counts. Calibration slopes are descriptive test diagnostics.',grid[grid.algorithm.eq('Ridge')],ml)
    add('Permutation importance',read('ml_importance'),'Mean change in held-out log loss after a single input is shuffled. Standard deviations describe 20 shuffles.')
    for title,need in [('Time to filing and competing outcomes','Verified event origins, follow-up ends, exit dates and causes'),
                       ('Market reactions','Security links, event sessions, daily returns, delistings and confounders')]:
        add(title,pd.DataFrame([dict(eligible=0,required=need)]),'No estimates can be supported. See the evidence requirements.',status='BLOCKED_DATA_REQUIRED')
    add('Falsification and additional robustness',sens[sens.category.isin(['falsification','selection','nonlinear'])],
         'The past-outcome placebo uses the text-only composite to avoid mechanical dependence. A positive result can also reflect persistent issuer risk.',cols=reg)
    if len(panels)!=22:raise ValueError('Table inventory')
    summary=pd.DataFrame([[k,title,state,note] for k,title,note,_,state in panels],columns=['table','title','status','interpretation'])
    summary.to_csv(D/'catalog.csv',index=False)
    page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>NT 10-K | Research exhibits</title>
<style>body{max-width:1170px;margin:auto;padding:3vw;background:#f5f6f2;color:#15384a;font:16px/1.52 system-ui}h1,h2{font-family:Georgia,serif;font-weight:500;line-height:1.2}h1{font-size:clamp(30px,4vw,48px);margin:.45em 0}h2{font-size:28px}p{max-width:90ch}a{color:#10675f;text-underline-offset:3px}section{background:white;border-top:3px solid #137870;padding:18px 24px;margin:26px 0}img{width:100%;background:white}nav{columns:2;column-gap:40px}nav a{display:block;padding:3px 0}div{overflow-x:auto}table{border-collapse:collapse;font:13px/1.5 system-ui;font-variant-numeric:tabular-nums;width:100%;text-align:right}td,th{padding:6px 9px;border-bottom:1px solid #d6dfde}th{text-align:right;background:#ecf3f3}tr td:first-child{text-align:left}small{letter-spacing:.09em;color:#915032;font-weight:650}header{padding:20px 0}section>a{float:right}@media(max-width:700px){nav{columns:1}}@media print{body{background:white}nav{display:none}section,img{break-inside:avoid}section{padding:0}table{font-size:8px}td,th{padding:3px}div{overflow:visible}@page{size:A4 landscape;margin:12mm}}</style>
<header id=top><small>NT 10-K  /  EXPLORATORY EVIDENCE</small>
<h1>Disclosure Trust and filing delays</h1>
<p>Does the equal-weight score improve forecasts once prior filing performance is known? The measured difference is small and uncertain. The annual extract and the SEC index have different denominators.</p>
<p><a href="../dashboard.html">Dashboard</a>　<a href="../../../docs/FINAL_RESEARCH_AUDIT.md">Research audit</a>　<a href="catalog.csv">Table index</a></p></header><nav>"""
    page+=''.join(f'<a href="#{k}">{k}　{title}</a>' for k,title,*rest in panels)+'</nav>'
    for k in ['01-measurement','02-contrasts','03-forecast','04-permutation']:
        paths.append(k+'.svg')
        page+=f'<p><a href="{k}.svg">Open figure {k[:2]}</a></p><img alt="{k}" src="{k}.svg">'
    for k,title,note,df,state in panels:
        page+=f'<section id="{k}"><a href="{k}.csv">Full CSV</a><small>{k}　{state.upper()}</small><h2>{title}</h2><p>{note}</p><div>'
        page+=df.to_html(index=False,na_rep='—',border=0,float_format=lambda v:f'{v:.4g}')+'</div><p><a href="#top">Back to contents</a></p></section>'
    (D/'index.html').write_text(page+'</html>',encoding='utf8')
    return paths+['index.html','catalog.csv']

