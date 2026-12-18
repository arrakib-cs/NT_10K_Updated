"""Tables and manuscript using exclusively historical aggregate evidence."""
from .common import *
def data(name):return pd.read_csv(T/(name+'.csv'))
def md(d):return d.to_markdown(index=False,floatfmt='.5f')
def ledger():
    old=read(ROOT/'docs/S1_AUDIT.csv')
    more=read(ROOT/'docs/S1_SUPPLEMENT.csv').rename(columns={'id':'issue_id','problem':'original_problem','limitation':'remaining_limitation'})
    both=pd.concat([old,more],ignore_index=True).fillna('')
    require(both.issue_id.nunique()==len(both)==62,'ledger')
    statuses={'PARTIALLY_RESOLVED':'Partially resolved','FIXED_AND_VERIFIED':'Computationally resolved',
      'BLOCKED_HUMAN_VALIDATION':'Requires independent human judgment','BLOCKED_DATA_REQUIRED':'Requires authorized data',
      'BLOCKED_RESEARCH_DECISION':'Requires a research decision'}
    both['phase_disposition']=both.status.map(statuses)
    both['scientific_promotion']='No'
    refs={}
    def add(ids,evidence,scope):
        for i in ids:refs[str(i).zfill(2)]=(evidence,scope)
    add([1,4,5,25,27,45,54,'P06'],'commitment_flow','Preserved mechanical links and unknowns. Independent period, eligibility and follow-up evidence required.')
    add([2,28,29,30,31,32,49,'P01','P05'],'SCIENTIFIC_VALIDATION_STATUS','Verified financial or event inputs missing. No endpoint promoted.')
    add([3,14,47],'history_coverage','Three denominators isolated. No certified historical register.')
    add([6,7,10,11,12,13,15,16,46,56,'P04'],'diagnostics','Ordinal flags are provisional. Independent calibration and held-out assessment required.')
    add([8,17,20,24,33,34,35,36,37,38,39,40,48,'P03'],'paired','Paired historical estimates only. Prospective evidence required for generalization.')
    add([18,19,21,22,23,26,50,51,52,'P02'],'narrative_econometrics','Conditional associations. Reversal and omitted variables remain material.')
    add([9,53,55],'tests','Baseline evidence retained. Software tests establish only their specific assertions.')
    add([41,42,43,44],'TRUST_SCORE_VERSION_COMPARISON','Literature comparisons in methodology. No priority claim.')
    require(set(refs)==set(both.issue_id),'disposition gap')
    both['phase_table']=both.issue_id.map(lambda k:refs[k][0]+'.csv')
    both['phase_scope']=both.issue_id.map(lambda k:refs[k][1])
    both['next_requirement']=both.phase_disposition
    both.loc[both.issue_id.isin(['17','48']),'next_requirement']='Requires future observations'
    save(both,'UPDATED_RESEARCH_AUDIT')
    domains=[
     ('Software and matching','Computationally resolved','Full test cases, source locks and grouped metrics','tests'),
     ('Historical arithmetic','Computationally resolved','Least squares check and numeric formula comparisons','reversal_recomputed'),
     ('Content and discrimination','Partially resolved','High overlap. Revise only after the reader pilot','overlap'),
     ('Reader agreement','Requires independent human judgment','Two independent raters and third adjudicator','reader_status'),
     ('Verified commitments','Requires independent human judgment','Adjudicate dates, revisions, annual pair, eligibility and coverage','commitment_flow'),
     ('Timeliness','Requires authorized data','Prior obligation register with signed legal evidence and mature outcomes','history_coverage'),
     ('Financial and market tests','Requires authorized data','Dated original statements or licensed vintages, dissemination, security mappings, calendar, returns and factors','prior S1 gates'),
     ('Duration and competing exits','Requires authorized data','Continuous observation, actual event or censor date and exit reasons','prior S1 gates'),
     ('Construct and weights','Requires a research decision','Lock constructs, denominator overlap rules and validation design','item_sensitivity'),
     ('Incremental test','Requires future observations','Independent registration and later sealed predictions','paired'),
     ('Validated measures','Requires independent human judgment','Zero scientifically verified score distributions','diagnostics')]
    save(pd.DataFrame(domains,columns=['domain','disposition','requirement_or_evidence','reference']),'SCIENTIFIC_VALIDATION_STATUS')
    rows=[]
    for version,desc in CFG['versions'].items():
        for m,parts in SETS.items():
            status='estimated' if version=='V2' or (version=='V3' and 'T' not in parts) else 'withheld'
            cause={'V1':'Full-sample legacy components unavailable for clean forecasting','V2':'Historical proxy only',
             'V3':'Requires verified T1 T2 T3' if 'T' in parts else 'Provisional language only','V4':'No validated contextual labels','V5':'No validated history or language'}[version]
            rows.append(dict(version=version,definition=desc,model=m,components=parts or 'none',status=status,reason=cause,validated=False))
    save(rows,'TRUST_SCORE_VERSION_COMPARISON')
def figures():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'svg.hashsalt':'nt10kv2','svg.fonttype':'none','font.size':10,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False})
    a=data('diagnostics').query("scope=='language_matched'").set_index('item')
    fig,ax=plt.subplots(figsize=(7.6,3.5))
    for shift,keys,lab,color in [(.17,['C','I'],'V3 candidate','#187568'),(-.17,['C_raw','I_raw'],'V2 benchmark','#233d5b')]:
        bars=ax.barh(np.array([1,0])+shift,a.loc[keys,'floor']*100,height=.29,color=color,label=lab)
        ax.bar_label(bars,fmt='%.1f%%',padding=6)
    ax.set(yticks=[1,0],yticklabels=['Credibility','Integrity'],xlim=(0,82),xlabel='Share at zero (%)')
    ax.legend(frameon=False,ncols=2,loc='upper center',bbox_to_anchor=(.45,1.24))
    fig.suptitle('Floor effects on the same 6,109 notices',fontsize=14,fontweight='bold')
    fig.subplots_adjust(top=.72,left=.17,bottom=.18)
    fig.savefig(F/'floor.svg',metadata={'Date':None});plt.close(fig)
    d=data('paired').query("metric=='log_loss' and reference=='matched_V2_M0'").iloc[::-1].reset_index(drop=True)
    fig,ax=plt.subplots(figsize=(8,4.9))
    ax.axvline(0,color='#555',ls='--',lw=1)
    for i,r in d.iterrows():
        color='#187568' if 'V3' in r.model else '#233d5b'
        ax.plot([r.low,r.high],[i,i],color=color,lw=1.6);ax.scatter(r.estimate,i,color=color,zorder=4)
    ax.set(yticks=range(len(d)),yticklabels=[v[8:].replace('_','  ') for v in d.model],xlabel='Change in log loss relative to M0   (negative favors addition)')
    ax.set_title('Common historical notices   /   95% paired firm intervals',loc='left',pad=15,weight='bold')
    fig.tight_layout();fig.savefig(F/'loss.svg',metadata={'Date':None});plt.close(fig)
def reports():
    ledger();figures()
    a=data('diagnostics')
    for side,name in [('C','CREDIBILITY'),('I','INTEGRITY')]:
        sub=a[(a.scope=='available')&a['item'].str.startswith(side)]
        corr=data('spearman').set_index('item')
        text=f"""# {name.title()} evidence

{md(sub[['item','n','missing','levels','mean','sd','floor','ceiling']])}

The raw row is V2. The single-letter row is the V3 candidate. The five numbered items form the candidate mean. All rates use the available item denominator. Zero on a readable narrative means a rule found no matching cue. No factual truth or moral judgment follows.

Rank association with log length changes from {corr.loc[side+'_raw','log_words']:.3f} to {corr.loc[side,'log_words']:.3f}. The severity association changes from {corr.loc[side+'_raw','severity']:.3f} to {corr.loc[side,'severity']:.3f}. Dependence on exact duplication, boilerplate, sentiment, prior text similarity and prior reporting count is in spearman.csv. subgroups.csv stratifies by era, industry and coverage. These descriptive contrasts cannot establish invariance of meaning.

"""
        text+=('C4 requires comparable propositions. Of 1,327 missing C4 items in readable texts, 977 lack sufficient or unambiguous evidence and 350 trigger conflict rules. Allowing C4 anywhere on its scale bounds the full readable C mean at 0.1802–0.2159. C5 is zero in 86.0%. Compare withdrawal, negation, template repetition and conditional plans manually. A zero can reflect an inapplicable uncertainty item.' if side=='C' else 'I3 is zero in 85.4%. Action vocabulary and employer attribution need independent checking. Stage language is sensitive to time-request boilerplate. I5 intentionally reuses other evidence. Mechanical redundancy can lower the floor while adding little information. Role recognition uses a restricted English lexicon and organization suffixes.')
        write(D/(name+'_VALIDATION_REPORT.md'),text)
    write(D/'TIMELINESS_VALIDATION_REPORT.md',"""# Three opportunities for historical reliability

T1 uses all verified prior statutory obligations, with success by the ordinary applicable deadline. T2 applies only to independently eligible extensions. T3 applies only to a uniquely resolved voluntary management commitment per issuer-period. A late ordinary filing can still meet an extension and a managerial date. The same event can enter all three. Equal dimension weighting can overweight a rare promise and double count common resolutions. We do not adopt the arithmetic mean. Require complete coverage and finite estimates for every included dimension. No denominator means missing. No approved opportunities were supplied. Zero shared counts cannot establish absence of overlap.

The S1 history register retains 385 origins, 379 with usable administrative timing, 38 first observations and 41 period gaps. Observed original support covers 249, 337, 339 and 341 notices at one, three, five years and all history. No-notice shares are diagnostics only. The matched NT proxy has 4,869 historical observations and remains unchanged. Available and balanced windows are reported separately.

history.py filters by issuer, strictly earlier fiscal period and strictly earlier public availability and maturity in UTC. Inputs must be independently signed with complete observation. Duplicated issuer-period-dimensions stop the build. The current outcome is excluded. Maturity-based windows include decay with a 1,095-day half-life. Report counts, effective sample size and unweighted Jeffreys intervals as descriptive uncertainty only. The empirical Bayes sensitivity fits beta-binomial marginal likelihood once per dimension on eligible training issuers and unique earlier opportunities. It abstains at boundaries and on insufficient data. Smoothed rate equals (wins + alpha) / (n + alpha + beta). Synthetic tests exercise the estimator. No empirical prior could be fit and no first observation received a default score.

Before use independently adjudicate the obligation register, clocks and coverage under the prior S1 methods. A 5-year complete-register diagnostic is proposed separately from the original primary history. Missing coverage remains a substantive selection issue.""")
    write(D/'COMMITMENT_FULFILLMENT_REPORT.md',f"""# Filing representations and fulfillment

{md(data('commitment_flow'))}

Each original notice has a Part II row and zero or more detected narrative propositions. A placeholder distinguishes no detected statement from unavailable text. Amendment rows are separate evidence and never new notice observations. Counts by type overlap across notices. Private commitments.csv keys each item by issuer, source accession and sequence and links back to the original chain. The 385 notices and three notice amendments are retained. Metadata acceptance, raw clock, source text, offsets, temporal readings, relative interval, negation, conditions, withdrawal and flag for multiple statements are separate. Empty legal and public-time fields await review. Relative horizons have no inferred endpoint. Explicitly withdrawn, ambiguous and revised positions require adjudication.

Four explicit undertaking candidates have no uniquely usable absolute date. Eight single expectations allow provisional date comparisons with mechanically ordered originals. Six are on or before the stated date. This is a selected expectation screen. Zero voluntary fulfillments or deviations are independently verified. All unresolved outcomes stay unknown. The one legacy submission conflict remains quarantined. Use the existing S1 blank worksheets and annual history roster for independent review. No chain was resolved from its most favorable date.""")
    e=data('narrative_econometrics')
    write(D/'ECONOMETRIC_ROBUSTNESS_REPORT.md',f"""# Retrospective associations

A fresh least-squares calculation reproduces pooled −0.2351 and within +0.5436 on the same 3,154 observations. The hybrid between estimate is −0.6169. Freezing T reduces the within slope to +0.0689. Using delayed history yields −0.1023 in 2,355 transitions. Conditioning on the prior proxy outcome attenuates the transition M1 slope to −0.0403. The next T update loads −0.3069 on a prior miss. A within transformation can reintroduce mechanical feedback through future firm means. No exclusion restriction or causal effect is established. See dynamic.csv, omissions.csv and reversal_recomputed.csv.

The following models compare the unscaled language means separately with V2 T as a control. Use year and industry indicators, supplied lag ranks and issuer CR1. The within equation absorbs issuer effects and demeans years. Adjustment adds log length, problem severity and template flags. Outcome is supplied delay above 15 days for binary equations and nonnegative supplied days for OLS and PPML. IQR effects are probability changes for LPM, within and average logit shifts, days for OLS and proportional conditional mean change for PPML. Holm covers 20 slopes.

{md(e[['model','term','adjusted','n','firms','estimate','lower','upper','iqr_change','holm']])}

The adjusted candidate LPM is positive, implying about 4.4 percentage points more proxy misses per IQR. Its within estimate is uncertain. This contradicts a simple favorable trust interpretation. More difficult cases may induce more disclosure. The 667 excluded complete-baseline cases have shorter narratives, median 47 versus 67 words. Their proxy rate is 51.4% versus 50.0%. No weighting can establish ignorability. No follow-up or exit is verified. The prior duration risk gate is empty. Kaplan–Meier, repeated-firm Cox, right-censoring bounds and competing-event incidence require documented observation, dated cause and capture through exit. Missing originals cannot be treated as observed failures.""")
    m=data('M0_M7_ABLATION_RESULTS');q=m[m.cohort.eq('matched')]
    pairs=data('paired')
    gaps=pairs[((pairs.model=='matched_V3_M2')&(pairs.reference=='matched_V2_M2'))|((pairs.model=='matched_V2_M1')&(pairs.reference=='matched_V2_M0'))]
    block=md(q[['version','spec','roc_auc','pr_auc','log_loss','brier','cal_intercept','cal_slope','captured_per_100']])
    write(D/'INCREMENTAL_PREDICTION_REPORT.md',f"""# Incremental forecasts

Common retrospective support includes {q.train.iloc[0]:,} training observations and {q.test.iloc[0]} evaluation observations in {q.firms.iloc[0]} firms. Calibration is intercept and slope of observed proxy on the forecast logit. The full file includes precision, recall and F1. No V3 T specification can be evaluated.

{block}

**Pointwise paired 95% intervals**

{md(gaps[['model','reference','metric','estimate','low','high','holm']])}

Captured per 100 uses the highest 10% of scores at fractional ties. No credible operational improvement emerges. The pre-correction matched M2 difference was +0.000085 in loss on 355 cases. The corrected screen changes both measurement and selection. Do not choose between versions from their direction. The 406-case V2 form benchmark is separately reproduced. The prior AUC 0.6426 on 502 cases used a different recipe and support.

Legacy learners retain all eight configurations for 12 historical algorithms, including logistic, penalized models, forests and three boosting libraries. Their saved forecast losses were rechecked and capacity estimates added. text_sensitivity.csv includes word and character TF-IDF. These archived baselines have different features. Only the current controlled ridge stack evaluates V3 language, using the development folds in development.csv. Zero complete verified financial records are available for the strict experiment. No generalization to financial controls, survival, human-validated NLP or a fresh cohort is justified.""")
    write(D/'UPDATED_MANUSCRIPT.md',f"""# Disclosure content and subsequent annual filing delays

**Historical measurement study · version 2.0.1 · exploratory**

## Abstract

Among 7,460 NT 10-K candidates, multi-item content rules produce more score levels but magnify dependence on length and reuse evidence across constructs. In {q.test.iloc[0]} previously studied notices, replacing the benchmark language pair with the candidate changes log loss by −0.00015 (paired 95% interval −0.00148 to +0.00117). We find no clear incremental forecasting benefit. The sample does not identify legal breach, managerial honesty or an effect of disclosure.

## Design

The primary score remains the outer min-max transformation of the equal-weight mean of normalized Credibility, Timeliness and Integrity. Existing V2 uses binary language items and prior proxy history. Proposed V3 uses ten ordinal items and three distinct behavioral rates. We evaluate only estimable subsets. Ordinary annual filings supply historical evidence. A separate SEC probability sample includes 385 notices among 847 documents and overlaps the local frame through 44 leads. No analytical quarterly records are used. See [research basis and normalization](TRUST_SCORE_V2_METHODOLOGY.md).

## Measurement

The 6,109 common texts have lower floor shares for candidate C and I. Credibility loses another 1,327 readable cases because consistency is indeterminate. Both candidates correlate more strongly with length and severity. Their mutual rank correlation of 0.758 falls to 0.577 after removing three identical cues and to 0.319 under a broader overlap sensitivity. Changes to item content prevent a causal decomposition. These results question whether the measures capture separate attributes.

![Floor shares](../figures/floor.svg)

The [contract evidence](COMMITMENT_FULFILLMENT_REPORT.md) identifies no independently verified fulfillment. No three-rate [history](TIMELINESS_VALIDATION_REPORT.md) is estimable. The [pilot](HUMAN_VALIDATION_PROTOCOL.md) awaits independent coding. No verified score distribution exists.

## Associations and prediction

The legacy reversal from −0.2351 pooled to +0.5436 within persists on the identical 3,154 observations. History feedback and omitted problem severity complicate interpretation. In 3,005 complete cases the adjusted candidate language coefficient is positive. See [model definitions and null findings](ECONOMETRIC_ROBUSTNESS_REPORT.md).

**Common-support comparison** · 3,135 training notices, 349 evaluation notices, 195 evaluation firms

{block}

![Historical uncertainty](../figures/loss.svg)

The [prediction report](INCREMENTAL_PREDICTION_REPORT.md) details selection, paired uncertainty and calibration. No full version comparison with verified financials is possible. The estimates are not confirmatory. Preserve the existing primary rule. Before any promotion, require independent validation, a reviewed obligation register, dated financial evidence and external registration of the new measurement decisions before future accrual. Leave the original sealed protocol unchanged.""")

