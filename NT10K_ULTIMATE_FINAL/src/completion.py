from .common import *
from scipy.stats import norm
def power():
    d=csv(V/'fold_predictions.csv');d=d[d.fold<3]
    rows=[]
    for scope in ['T2','B5']:
        x=d[d.model.isin([scope+'.Ridge.A.M'+j for j in '01'])].copy()
        assert x.year.max()<2020 and x.mature.max()<'2019-12-25'
        x['loss']=-np.where(x.y,np.log(x.p),np.log1p(-x.p))
        u=x.pivot(index=[KEY,'gvkey'],columns='model',values='loss')
        delta=u.iloc[:,1]-u.iloc[:,0]
        n=len(u);s=(delta-delta.mean()).groupby(level=1).sum();g=len(s)
        se=np.sqrt(g/(g-1)*sum(s*s))/n
        for alpha in [.05,.005]:
            for goal in [.001,.005,.01]:
                z=norm.ppf(1-alpha/2);lam=goal/se
                rows.append(dict(baseline=scope,development_n=n,issuers=g,se=se,alpha=alpha,target_absolute_loss=goal,power=norm.cdf(lam-z)+norm.cdf(-lam-z),half_width=z*se,mde80=(z+norm.ppf(.8))*se,illustrative_issuers_80=int(np.ceil(g*((z+norm.ppf(.8))*se/goal)**2)) if g*((z+norm.ppf(.8))*se/goal)**2>=50 else None))
    save(rows,'development_precision',15)
def run():
    power()
    a=load('requirements_trace')
    issues=load('issue_ledger')
    m=tab('models',10).set_index('model');ci=tab('intervals',12).query("metric=='roc_auc'").set_index('model')
    powerrows=load('development_precision').query("alpha==.05 and target_absolute_loss==.005")
    s=['# Annual filing delays • Completion report','## A. Professor requirements','Verified scope means the stated operation was checked. A status never certifies an underlying construct.']
    for r in a.itertuples():s.append(f'{r.id}. **{r.instruction}** — {r.status}. {r.check_and_scope}. See [{Path(r.result).stem}](../{r.result}).')
    s+=['''## B. Original data preservation

The full 19,039 × 95 file is immutable. The restricted annual master contains 7,460 rows and 717 columns, of which 95 are literal raw columns. All 708,700 annual raw cells agree. The restricted 7,393 × 151 professor file matches the archive byte for byte. Among its 702,335 common cells, 59,810 differ in formatting or numerical representation and agree within 1e−12 absolute and relative tolerances. The processed three-part index reproduces throughout. The CAR file carries a different historical score.

## C. Sample reconciliation

The annual source contains 2,522 firms. Dropping 24 missing texts and an additional 43 repeated firm-years recreates the 7,393 archive. Nine-control completeness removes 194 for 7,199 cases and 2,477 firms. The separate six-control screen gives 7,231, then 7,198 after industry availability. The intersection is 7,166. No identified exclusion explains 7,165. Conditional calendar adjustment moves 1,214 of 3,585 nominal positives inside the window. The 2,371 remaining positives include unscreened rows. Neither the 1,647 nor 334 historical count is supported by the reconstructed transitions.

The scientific branch starts with all annual notices. Screening leaves 5,861. Of these, 2,226 lack usable C and a further 1,352 lack T. Complete scores cover 2,283 notices, 938 firms. After maturity restrictions 2,049 records train and 222 evaluate models. The evaluation comprises 133 issuers and 66 provisional positives.

## D. Financial controls

Preserved with zero certified prediction coverage for each field — '''+', '.join(tab('finances',2).variable)+'''. The first two financial tracks are retrospective. Public prior-year XBRL facts form 176 candidate pairs, including 13 evaluation notices. Exact source, period, unit scale, entity, denominator and vintage still require attestation. A validated profit margin and rating scale are unavailable.

## E. Trust Score

For individually normalized c, t and i let M denote a clipped outer MinMax with a training-only reference for prediction. A = M((c+t+i)/3) is primary. B uses normalized (S+α)/(N+α+β) for t. C = M((cti)^(1/3)). D = M(3/(1/c+1/t+1/i)). E = M(mean of training midranks divided by training N). F substitutes normalized posterior 2.5th percentile for t. G = M(min(c,t,i)). C and D are zero for a zero component. Require all inputs. T2 uses S/N with N positive. Single prior successes account for 622 of 1,279 perfect histories. One-, three- and five-year windows cover 1,014, 1,916 and 2,081 of 2,283 cases. I5 repeats four checks. Independent annotation remains pending.

## F. Old and new forecasts

Random-test ROC areas for 1,447 above-median delay records, baseline to augmented, are logistic 0.6203 to 0.6176, LASSO 0.6204 to 0.6188, RF 0.6471 to 0.6437 and XGBoost 0.6400 to 0.6422. These replay saved probabilities. The following comparisons use provisional adjusted outcomes on 222 common test notices. Values in brackets are pointwise 95% issuer intervals. Recall uses the 0.5 default.

|Model|AUC [interval]|AP|Loss|Brier|Recall|Calibration intercept / slope|
|---|---|---|---|---|---|---|''']
    for k in ['T2.Ridge.A.M0','T1.Ridge.A.M1','T2.Ridge.A.M1','V2full.Ridge.A.M1','B5.Ridge.A.M0','B5.Ridge.A.M1']:
        r=m.loc[k];b=ci.loc[k]
        s.append(f'|{k}|{r.roc_auc:.4f} [{b.lower:.3f}, {b.upper:.3f}]|{r.average_precision:.4f}|{r.log_loss:.4f}|{r.brier:.4f}|{r.recall:.3f}|{r.intercept:.3f} / {r.slope:.3f}|')
    s+=['''\nComposite Ridge M1 has zero positive calls at 0.5. At the development cutoff of 0.286814 it captures 23 of 66 and gives 39 false positives. Strong-baseline loss worsens by 0.00055 [−0.00085, 0.00199]. No reliable incremental benefit has been established. The history-plus-text B5 name is inherited. It excludes unverified financial controls.

## G. Professor-requested component contrasts

|Set|Added|A AUC|B AUC|A loss|B loss|
|---|---|---|---|---|---|''']
    for k,b in SETS.items():
        x,y=[m.loc['T2.Ridge.'+family+'.'+k] for family in 'AB']
        s.append(f'|{k}|{b or "Base"}|{x.roc_auc:.4f}|{y.roc_auc:.4f}|{x.log_loss:.4f}|{y.log_loss:.4f}|')
    s+=['''\nM1 minus M2 adds T (+0.0341 / +0.0331), M1 minus M3 adds C (+0.0233 / +0.0003), M1 minus M4 adds I (−0.0139 / +0.0005). These are A / B changes in AUC. Other single-component edges and orderings appear in the incremental workbook. The mean pointwise contribution over the four composite edges is +0.0092 for C, +0.0316 for T and −0.0084 for I. Intervals include zero.

## H. Econometrics

The historical current-control regression gives −1.3322 on log delay and the available-lag analogue gives −1.3633. Matched PPML for days gives −0.3307 (p = 0.485). The reconstructed linear probability estimate changes from −0.2862 pooled to +0.8203 within 528 repeat firms on 1,873 cases. The pooled estimate with feedback controls is −0.0500. The within estimate with T frozen is +0.0461. A negative between-firm component coexists with updating based on past outcomes. Rejected falsification checks and persistent selection preclude a causal claim.

## I. Event study

Of 7,393 supplied rows, 2,075 have short-window value-weighted CAR, averaging −2.00%. Replaying the historical controlled slope gives +0.01517 on 2,062. Among the same 443 matched events, the embedded, processed and reconstructed score slopes are +0.0380, +0.0438 and −0.0178. The last interval is [−0.0851, +0.0495]. These results use supplied returns, pending independent reconstruction.

## J. Remaining scientific requirements

The following entries reproduce each unresolved item in the phase ledger. Each ID maps to its provenance, affected findings and verification procedure in Final_Research_Issue_Ledger. Inherited wording describes the earlier finding. Current evidence is in the topic reports. No inherited issue was upgraded merely because a program ran.''']
    for status,d in issues[issues.final_status!='FIXED_AND_VERIFIED'].groupby('final_status'):
        s.append('\n### '+status.replace('_',' ').title()+f' ({len(d)})\n')
        for r in d.itertuples():s.append(f'- **{r.issue_id}** {r.description} — {r.remaining_limitation}')
    s+=['''\n### Precision and confirmation

Power calculations use only the 2010–2019 development fold probabilities with mature outcomes. We sum centered paired loss differences within issuer and apply a finite-cluster correction. The normal approximation assumes stable cluster composition and independent issuers. The 0.001, 0.005 and 0.010 changes are planning scenarios, not agreed economic cutoffs. See development_precision.csv for sensitivity to the nominal error rate.''']
    for r in powerrows.itertuples():s.append(f'- {r.baseline} uses {r.development_n} notices across {r.issuers} issuers. Illustrative two-sided 5% power at an absolute loss difference of 0.005 is {r.power:.3f}. The 80% minimum detectable change is {r.mde80:.5f}.')
    s+=['''\nNo frozen financial baseline, signed complete labels, independent registration or genuinely new evaluation cohort exists. The strong baseline generated nearly identical probabilities with and without M1 in development. A large assumed gain with unchanged, tiny variance can mechanically produce power near one. The projected sample sizes are conditional illustrations. Projections below 50 clusters are withheld because the approximation is unreliable there. Reader sample sizes require the pilot. Prospective claims require a separate signed lock.

## K. Scientific assessment

* Source integrity is strong for retained source values. Upstream selection, period eligibility and source lineage remain open.
* Measurement has a reproducible operational definition. Independent construct validity remains unestablished.
* Predictive evidence is exploratory and the incremental result is inconclusive.
* Econometric evidence is associational and sensitive to history feedback.
* Reproducibility is supported by linked public aggregates, a verifier and an authorized local runner. Restricted inputs are necessary for full recomputation.
* Professor review is appropriate with these disclosures. Journal-ready validation and confirmatory claims remain premature.

## L. Deliverables

The two root ZIPs contain the updated research deliverables. The independent edition adds source. See START_HERE.md for commands, INVENTORY.csv and SHA256.json for member details, and the external receipts for exact archive hashes. The one-command runner performs the 41 phase checks separately from the 400 scientific and 16 reporting checks inherited from V2. All 29 workbooks were reopened. All 16 reports received structural and estimated preview checks. Native Word pagination was not verified.

## M. Draft email

Dear Dr. Naym,

I reconstructed the annual-notice panel, preserved the original variables and repeated the component comparisons. The historical pooled association remains negative, but the within-firm estimate reverses. On 222 matched notices, adding the score to history and text did not improve log loss. The supplied CAR evidence also remains inconclusive for the reconstructed score.

I have separated the historical results from the provisional filing outcome and documented the remaining filing, financial and independent-reader checks. I would welcome your guidance on the original sample exclusions and the reference table layout.

Best regards,  
Abdur Rahman Rakib''']
    put('Completion_report.md','\n'.join(s),21)
    put('Draft_email.md',s[-1].split('## M. Draft email')[-1],21)
if __name__=='__main__':run()
