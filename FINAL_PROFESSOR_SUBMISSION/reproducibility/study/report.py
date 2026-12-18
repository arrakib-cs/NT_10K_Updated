"""Synchronized aggregate exhibits and dispositions for the historical S1 study."""
import os,json
from study.evidence import T,P,BASE,OUT,ROOT,read,table,pd,require,np
from scipy.stats import binom,beta
DOC=ROOT/'docs'
def fetch(name,prior=False):
    return pd.read_csv((BASE/'tables' if prior else T)/(name+'.csv'))
def power():
    # Four simultaneous proportions. Exact two-sided Clopper-Pearson half-width bound.
    a=.05/4
    for k in range(278,1001):
        j=np.arange(k+1)
        low=np.nan_to_num(beta.ppf(a/2,j,k-j+1))
        high=np.nan_to_num(beta.ppf(1-a/2,j+1,k-j),nan=1.)
        width=(high-low).max()/2
        threshold=binom.isf(a,k,.75)+1
        strength=binom.sf(threshold-1,k,.85)
        if width<=.075 and strength>=.9:break
    require(k<1000,'unattainable')
    rows=[]
    for rate in [.02,.05,.1,.15,.2,.3,.5]:
        n=np.arange(2*k,30001)
        risk=binom.cdf(k-1,n,rate)+binom.cdf(k-1,n,1-rate)
        size=int(n[risk<=.025][0])
        rows.append(dict(prevalence=rate,per_class=k,groups=size,within_reserve=size<=2027,
             max_half_width=width,critical_successes=int(threshold),power_at_85=strength))
    table(rows,'joint_power')
def ledger():
    d=read(DOC/'RESEARCH_AUDIT_CURRENT.csv')
    s=read(BASE/'additional_issues.csv')
    paths={}
    def link(ids,path,note):
        for i in ids:paths[str(i).zfill(2)]=(path,note)
    link([1,5,54,'P06'],'sample_flow.csv','385 header matches. Only 279 pass the mechanical pair screen. No signed deadline.')
    link([2,49,'P05'],'roa.csv','Same-release USD ratio audit. No complete S1 five-control record. Original statement review outstanding.')
    link([3,14,47],'asof.csv','379 usable S1 origins. Zero independently adjudicated historical reliability observations.')
    link([4,25,'P03'],'selection.csv','All 3,672 complete PPML cases are repeat filers. Missing history changes the population.')
    link([6,7,9,13,20,37,38,39,40,50,53,55],'tests.csv','Earlier disposition retained subject to its cited evidence. Regression suite checks code only.')
    link([10,11,12,15,16,56,'P04'],'context_spearman.csv','Length and severity correlations reported separately. No validated quality scale.')
    link([8,17,24,33,34,35,36,48],'paired.csv','Same 406 evaluation IDs. All 12 component additions and form contrasts remain exploratory.')
    link([18,19,21,22,23,51,52,'P02'],'omissions.csv','Same 3,154 rows. Reversal survives length and severity adjustment. Endogeneity unresolved.')
    link([26],'ppml.csv','Nonnegative supplied days. Conditional log mean sensitivity only.')
    link([27,28,29,30,31,32,'P01'],'gates.json','Zero verified follow-up or clean market windows. Archived results remain separate.')
    link([41,42,43,44],'S1_METHODS.md','Comparison updated through Ahn and Shaw and Smith. Novelty remains conditional.')
    link([45],'local_horizons.csv','Regulatory wording separated. Dates and fulfillment candidates require independent coding.')
    link([46],'pilot_state.json','Same 60 assignments. No independent labels.')
    require(len(paths)==62 and len(d)==56 and len(s)==6,'issue scope')
    for frame,key in [(d,'issue_id'),(s,'id')]:
        frame['S1_review']=frame[key].map(lambda x:paths[x][1])
        frame['S1_evidence']=frame[key].map(lambda x:('docs/' if paths[x][0].endswith('md') else 'output/study/tables/')+paths[x][0])
        require(all((ROOT/path).is_file() for path in frame.S1_evidence),'unknown evidence')
        frame['S1_disposition']='Retain status and original limitations. No promotion from a screen.'
        frame.to_csv(DOC/('S1_AUDIT.csv' if key=='issue_id' else 'S1_SUPPLEMENT.csv'),index=False)
    table(pd.concat([d.status.value_counts().rename('original'),s.status.value_counts().rename('supplementary')],axis=1).fillna(0).astype(int).rename_axis('status').reset_index(),'dispositions')
def figures():
    os.environ['MPLCONFIGDIR']=str(ROOT/'output/logs/mpl')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.hashsalt':'NT10K','svg.fonttype':'none',
                         'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False})
    data=fetch('omissions');pairs=fetch('paired')
    for title,df,labels,file,subtitle in [
        ('One score, two directions',data.rename(columns={'lower':'low','upper':'high'}),
         [g+'  ·  '+k for g in ('Pooled','Within firm') for k in ('Base','Length and severity','All five cues')],
         'reversal','M1 slope on supplied delay > 15 days    /    3,154 observations    /    792 firms'),
        ('Information beyond the baseline',pairs[(pairs.metric=='log_loss')].iloc[:6],
         ['Part II field','M1 given Part II','Context given M1 and Part II','M1 given characters','M1 without characters','Earlier context given M1'],
         'paired','Change in log loss    /    negative favors addition    /    406 historical notices')]:
        fig,ax=plt.subplots(figsize=(8.6,4.25))
        fig.subplots_adjust(left=.36,right=.96,top=.73,bottom=.17)
        fig.text(.03,.88,title,fontsize=17,weight='bold',color='#132e45')
        fig.text(.03,.795,subtitle,fontsize=10,color='#49637a')
        ax.axvline(0,color='#687889',ls='--',lw=1)
        for i,r in enumerate(df.itertuples()):
            color='#0a756f' if i<3 else '#943e25'
            ax.plot([r.low,r.high],[i,i],color=color,lw=2)
            ax.scatter([r.estimate],[i],color=color,s=45,zorder=3)
        ax.set_yticks(range(len(labels)),labels)
        ax.tick_params(axis='y',length=0,pad=10)
        ax.set_ylim(5.65,-.65);ax.grid(axis='x',alpha=.14)
        fig.text(.03,.025,'Pointwise 95% intervals   •   '+('firm-clustered CR1' if file=='reversal' else '2,000 paired firm resamples, fixed predictions'),fontsize=9,color='#49637a')
        fig.savefig(OUT/'figures'/(file+'.svg'),metadata={'Date':None})
        plt.close(fig)
def manuscript():
    def md(d):return d.to_markdown(index=False,floatfmt='.4f',missingval='—')
    def comp(q,k):
        x=q[q.metric==k].iloc[0]
        return f'{x.estimate:+.5f} [{x.low:+.5f}, {x.high:+.5f}]'
    pp=fetch('ppml')
    perf=fetch('benchmark')
    paired=fetch('paired')
    diff=paired[paired.model.eq('form_M1')]
    sample=fetch('sample_flow').set_index('indicator')
    power_table=fetch('joint_power')
    c=fetch('claim_disagreement')
    h=fetch('local_horizons')
    corr=fetch('context_spearman').set_index('measure')
    asof=fetch('asof')
    diagnostic=fetch('roa')
    form=perf[perf.model.str.startswith('form')]
    g=json.loads((T/'gates.json').read_text())
    v=fetch('omissions')
    require(len(pp)==16 and len(paired)==90 and pp.sample_sha256.nunique()==1 and len(perf)==14,'incomplete exhibits')
    doc=f"""# When firms fail to file on time

## Is there information in an annual delay notice beyond filing history and the form?

**Historical research manuscript · S1 · Exploratory evidence only**

### Abstract

We examine 7,460 NT 10-K candidates and a separate probability sample of 385 SEC notices. In 406 previously studied notices, adding the equal-weight score to reporting history, structured cues, character features and the supplied Part II field changes log loss by {comp(diff,'log_loss')} and ROC-AUC by {comp(diff,'roc_auc')}. Neither comparison establishes incremental information. A pooled association reverses within firms. Historical performance enters later scores, which complicates interpretation. The filing sample demonstrates why the supplied delay screen cannot be interpreted as an adjudicated violation.

### 1. Design and contribution

Conditional on a notice, a testable filing plan could reduce uncertainty about resolution. Conversely, a severe problem can generate more detail and longer delays. Prior reporting outcomes may explain most apparent forecast value. We separate these mechanisms in nested comparisons. The proposed contribution is the joint measurement of verifiable language, history and subsequent fulfillment, conditional on having filed an annual notice. See the [literature comparison and methods](S1_METHODS.md). The historical observations cannot confirm this proposition.

**TS_PRIMARY = MinMax((Credibility_normalized + Timeliness_normalized + Integrity_normalized) / 3).** M0 omits the score. M1 includes CTI, M2 CI, M3 TI, M4 CT, M5 C, M6 T and M7 I. Minima and maxima in predictive exercises are fitted on complete training rows and clipped out of sample. Retrospective estimates use common-sample scaling. We retain [the original definitions](TRUST_SCORE_METHODOLOGY.md) and the archived alternatives. A composite addition also reweights existing items. It does not isolate a component's causal effect.

### 2. Source reconstruction and outcome risk

All 847 requested submissions were obtained, including two cached documents. One amendment remains quarantined. Of 385 notices, 336 have one candidate original, 44 have none and five have multiple candidates. All notice identity fields match the SEC metadata. Missing acceptance clocks leave 323 fully aligned notices. There are 279 mechanically ordered pairs ({sample.loc['pair_screen','weighted_share']:.1%} of the frame by inverse-probability weighting). Four noncensus strata have a single draw. The conventional stratified variance is unidentified for those strata. No cases were replaced. The 116 amendments affect 96 notice chains. Two annual amendments precede the apparent original and two comparable amended notices changed extracted text.

**Table 1. Schedule sensitivity, ordinary rules with eligibility assumed**

{md(fetch('schedules'))}

The after column counts candidate originals later than the hypothetical conditional end. The classification changes across schedules for 162 of 279 pairs. Only {int(sample.loc['has_cover','cases'])} pairs yield a marked category candidate. These are stress tests. No historical legal deadline is certified. Of {g['lead_rows']} source leads in the local sample, 36 have comparable dates, all agreeing. Only nine of ten readable Part II field comparisons agree, with 34 unresolved. Selection into verifiability can be substantial. The 50 older filing pairs and 98 other notices still require independent decisions.

**Table 2. Annual support visible before each sampled notice**

{md(asof)}

Here n is the number with a usable observed filing in that window. Absence of a notice in observed history cannot establish legal timeliness. Six origins lack usable timing, 38 have no observed history and 41 have a gap. In the full frame, 3,653 first-observed and 4,471 gap flags require caution. The historical NT-only proxy T uses matured prior supplied delays within 15 days. On the same 2,253 supported rows its means for one, three, five, decay and all history are 0.4882, 0.4830, 0.4918, 0.4928 and 0.4985. No prior score is imputed.

### 3. Measurement evidence

Among 7,436 readable narratives, C has three levels and I four. Floor shares are 56.4% and 65.0%, with 17.4% and 1.0% at the ceiling. Their rank correlation is {corr.loc['C_raw','I_raw']:.3f}. C and I correlate {corr.loc['C_raw','log_words']:.3f} and {corr.loc['I_raw','log_words']:.3f} with log length. I correlates {corr.loc['I_raw','severity']:.3f} with the separate severity screen and {corr.loc['I_raw','detail']:.3f} with the detail screen. C correlates {corr.loc['C_raw','claim']:.3f} with a second plan dictionary. Shared words can explain convergence. The parsers disagree on {int(c.loc[c.C_plan!=c.claim,'n'].sum())} plan flags. These disagreements are review targets, with no known error direction. None of these associations validates the constructs.

**Table 3. Candidate management dates against supplied filing dates**

{md(h)}

By-target means on or before a unique absolute horizon. The few explicit cases cannot support an estimate of voluntary commitment reliability. Of 376 extracted SEC narratives, 17 yield a retained forecast date. Twelve link to an ordered pair and nine of those meet the candidate date. Missing pairs stay unresolved. These comparisons are descriptive criterion screens. The blinded pilot has 60 cases, zero returned sheets and no adjudication. Its 6,714 reserved notices span 2,027 independent assignment groups. The exact precision and power scenario requires {int(power_table.per_class.iloc[0])} readable observations per class. At 20% prevalence that implies {int(power_table.loc[power_table.prevalence.eq(.2),'groups'].iloc[0])} groups under the planning assumptions. No human agreement statistic exists.

**Table 4. Public financial evidence by end-of-period asset amount**

{md(diagnostic[['assets_band','n','over10','over1000','median','prior_year','value_revision']])}

Ratios are net income divided by positive assets from the same release. The exceedances use absolute ratios. Of {int(diagnostic.over1000.sum())} beyond 1,000, {int(diagnostic.over1000.iloc[0])} have denominators of at most USD 1,000. Among 9,607 ratios, {int(diagnostic.n.sum()-diagnostic.prior_year.sum())} fall outside the period-end gap diagnostic. {int(diagnostic.value_revision.sum())} use a differing value relative to the original tag record. Small denominators matter, and mis-scaling or restatement cannot be excluded. Only three records in the broad financial screen have all five controls and zero are in S1. No verified financial benchmark can yet be estimated.

### 4. The reversal and conditional mean of delay

The supplied binary proxy is delay greater than 15 days. The common repeated-firm sample has 3,154 observations in 792 firms. Pooled and within estimates are {v.estimate.iloc[0]:+.4f} and {v.estimate.iloc[3]:+.4f}. In the pooled residual decomposition, between-firm variation accounts for 65.8% of the sum of squares, contributing −0.4131 to the slope versus +0.1781 within. Re-estimating nuisance effects within firms gives a different slope from mere centering of pooled residuals. In the hybrid model the between coefficient is −0.6169. T contributes −0.2519 pooled and +0.4935 within. Freezing T attenuates the within estimate to +0.0689 with a 95% interval of [−0.1537, +0.2915]. Last-outcome adjustment shifts the transition slope from −0.2344 to −0.0403. First differencing gives +0.8434. These contradictory diagnostics are compatible with feedback from today's outcome into later covariates. They cannot establish its causal share. Short panels and endogenous histories undermine strict exogeneity. No defensible excluded instruments justify a dynamic GMM claim.

![Directional sensitivity](../output/study/figures/reversal.svg)

Length and severity controls leave the reversal in place. The expanded diagnostic adds plan, accountable work and detail flags, which overlap score inputs. Their inclusion changes the estimand. The main historical controls include year and industry indicators and six supplied lag ranks with unverified vintages. All 3,672 complete records among 7,184 eligible nonnegative delays are repeat filers. This selection rules out generalizing the estimates to first observations.

**Table 5. PPML slopes for supplied nonnegative delay days**

{md(pp[(pp.controls=='base')&(pp.model!='M0')][['model','n','firms','estimate','lower','upper','holm']])}

M0 is the common control-only model, with no score coefficient. The log link includes zeros. Coefficients are log conditional mean changes per score unit. Inference uses firm-clustered CR1 with cluster degrees of freedom. Pearson dispersion for M1 is {pp.pearson_dispersion.iloc[1]:.1f}. Expanded M1 is {pp.estimate.iloc[9]:.4f}. Holm adjustment spans 14 score coefficients. Severity, selection, history feedback and measurement error remain threats. These associations do not resolve incremental performance.

### 5. Prediction under common support

The preserved character model scored AUC 0.6426 on 502 previously examined cases. Restricting evaluation to 406 raises its apparent AUC to 0.6631. Restricting training to the common 3,861 at fixed regularization gives 0.6422. Changing history yields 0.6377, removing style 0.6336 and using the revised scaling 0.6321. Adding T and then M1 gives 0.6321 and 0.6316. Changing regularization to 0.03 gives 0.6077. The sequence implicates training support and regularization. Its effects are order-dependent. A single score cannot explain the difference.

**Table 6. Ridge logistic forecasts on identical historical notices, 221 firms**

{md(perf[['model','log_loss','brier','roc_auc','pr_auc','intercept','slope','captured_per_100']])}

The M-series uses earlier history, structured language, style and character TF-IDF. Numeric omits characters. Form adds the supplied Part II B field to the M0 design. The last row adds unvalidated context and severity. The earlier context row uses the preceding dictionary. Training-only preprocessing and expanding validation beginning in 2010, 2013 and 2016 select among C values 0.03, 0.1, 0.3 and 1 by mean log loss. The supplied label must have matured before fitting. Evaluation covers 2020–2024 and remains exploratory. Calibration regresses the outcome on the forecast logit without recalibration. PR-AUC uses trapezoids. Capture counts proxy positives per 100 at 10% review capacity with fractional ties.

![Paired comparisons](../output/study/figures/paired.svg)

With the form baseline, M1 changes capture by {comp(diff,'captured_per_100')} per 100. Adding context changes log loss by {comp(paired[paired.model.eq('form_M1_context')],'log_loss')}. The form field alone improves log loss by 0.00469 in this sample, but its Holm-adjusted p-value exceeds 0.5. All 12 component additions appear in the [paired table](../output/study/tables/paired.csv). Intervals resample whole firms 2,000 times with seed 104729, conditional on fitted forecasts. Holm adjustment covers 90 centered bootstrap comparisons. The intervals are pointwise. Model-selection uncertainty and common calendar shocks remain.

### 6. Limits and independent test

Zero cases have signed follow-up suitable for survival analysis, and zero verified clean return windows support CAR inference. No missing report is treated as a permanent failure. No market reaction, mechanism or causal benefit is inferred. Independent readers, historical eligibility and observation evidence, dated financial releases, market inputs and prospective registration remain outstanding. The [frozen design](../phase_next/design.json) compares the same verified baseline with and without M1 on a future cohort. The present null findings stand regardless of subsequent design decisions.

[Audit ledger](S1_AUDIT.csv) · [Supplement](S1_SUPPLEMENT.csv) · [Reproduction and handoff](S1_METHODS.md)
"""
    (DOC/'S1_MANUSCRIPT.md').write_text(doc,encoding='utf8')
def run():
    power();ledger();figures();manuscript()

