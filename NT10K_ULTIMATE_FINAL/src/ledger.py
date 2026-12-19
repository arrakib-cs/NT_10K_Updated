from .common import *
TRACE="""2000–2024 window|reconciliation|All annual source years in range
Preserve both notice forms|preservation|Immutable full source indexed by hash
Annual notices only|reconciliation|Normalized annual filter, one row per source key
Exclude undisclosed status|reconciliation|No unknown supplied values. Historical status needs review
Exclude transitions|reconciliation|No positive transition flag
Exclude missing CUSIP|reconciliation|No blank identifier. Security continuity separate
Exclude financial firms|industry|No observed finance SIC. 34 annual codes missing
Match Cao et al. length|outcomes|Publisher record located. Exact equation requires methods text
Keep raw variables|preservation|Literal cells verified against annual master
Retain raw and winsorized|winsor|Both orderings plus archive columns
Retain dependent variables|outcomes|Exact severe_q3 alias not found. Proxy labelled
Preserve financial controls|financial_gate|Preserved. Forecast vintages unresolved
Historical Timeliness|prior_support|Strict earlier opportunities. Legal eligibility pending
Rebuild three-part score|ridge_grid|Equal weights. Construct validity pending
Repeat earlier ML|random_replay|Saved vectors replayed. Historical model state unavailable
Add one component|six_paths|Each component in every order
Compare exclusions|ridge_edges|Twelve edges and M1 versus M0 per family
Keep Transparency separate|transparency|Stored and contextual candidates
Keep Consistency outside M1|language_links|Retained with missing first observations
Repeat-filer interaction|moderation|Archive consistency on repeat observations
Econometric robustness|replication|Year and industry controls, issuer clustering and within checks
Truncated OLS|replication|Positive clipped days. Selected sample
Falsification and reverse tests|placebos|Failures retained. No causal resolution
Investigate missing SIC|industry|Mapping cross-check complete. Vintage unresolved
Supplied CAR analysis|car_models|Replayed. Missing independent daily return chain
Use firm in manuscript|literature|Manuscript terminology scanned
Retain supported theory|literature|Information asymmetry, reporting history and response
ML structure and Tables 4–7|ridge_grid|Four ML panels. Original reference paper and email absent"""
def run():
    for old,new in [(2,2),(3,4),(4,9),(5,6),(6,7),(7,8),(8,9),(9,11),(10,12),(11,13),(12,15),(16,19),(17,20)]:
        for p in next(F.glob(f'{old:02}_*')).iterdir():
            if p.name in ('tests.csv','reporting_tests.csv','archive_replay.csv','archive_rules.csv','figures.csv','workbook_checks.csv') or (old<16 and p.suffix in ['.csv','.md']) or p.name in ('data_dictionary.csv','Dictionary.csv','protocol.md','requirements.txt','environment.csv'):
                shutil.copyfile(p,DIR[new]/('V2_'+str(old)+'_'+p.name))
    src=tab('issues',17)
    src['phase_note']='Carry forward with original scope. V2 evidence paths relative to Reporting V2.'
    assert len(src)==96 and src.issue_id.is_unique
    more=[]
    for j,line in enumerate("""severe_q3 alias|Only Q3 formula recoverable|Use explicit proxy|outcomes|Obtain original Stata program|DATA
Industry sample of 7165|Different complete case rules|Cross-tab memberships|sample_intersection|Obtain original exclusion log|DATA
Financial clock|Same-period information or unavailable vintage|Quarantine all 42|financial_gate|Authorize and validate original disclosure vintages|DATA
Industry chronology|Supplied SIC may refer to different dates|Apply public mapping separately|industry|Resolve missing SIC and vintage|DATA
Reference format|Discussion slides only|Provide four ML panels|ridge_grid|Supply reference article and correspondence|DATA
CAR score identity|Different stored score versions|Same-event three-way comparison|car_versions|Reconstruct security and benchmark returns|DATA
Text history|Prior narrative can be unavailable|Preserve missing and flag imputation|transparency|Inspect continuity evidence independently|HUMAN_VALIDATION
Scale replication|Stata environment unavailable|Compare empirical and interpolated cuts|winsor|Validate tie rules against Stata output|DATA
Supplement alignment|Header matches cannot resolve eligibility|Separate mechanical evidence|collection_update|Review signed pairs and deadlines|HUMAN_VALIDATION
Alternative risk screens|Historical outcomes already inspected|Fixed additional blocks and paired losses|extra_edges|External lock and prospective cohort|RESEARCH_DECISION
Cao construction|Methods text unavailable|Report supplied and calendar clocks separately|label_counts|Obtain full methods and replication crosswalk|DATA""".splitlines(),1):
        issue,cause,action,ev,limit,status=line.split('|')
        fn=next(U.glob('*/'+ev+'.csv')).relative_to(U).as_posix()
        more.append(dict(issue_id=f'U{j:02}',description=issue,severity='material',affected_source=fn,affected_results=issue,root_cause=cause,correction=action,verification_test='Rebuild and inspect '+ev,remaining_limitation=limit,evidence_source=fn,prior='new',final_status='BLOCKED_BY_'+status,phase_note='Evidence restricted to the stated check'))
    allrows=pd.concat([src,pd.DataFrame(more)],ignore_index=True)
    save(allrows,'issue_ledger',20)
    rows=[]
    for j,line in enumerate(TRACE.splitlines(),1):
        name,k,note=line.split('|')
        code='master' if j<=12 or j in [18,19,24] else 'economy' if j in [20,21,22,23,25] else 'forecast' if j in [15,16] else 'papers' if j in [26,27,28] else 'audit'
        status='PARTIALLY_RESOLVED' if j in [4,7,11,12,13,14,15,24,25,28] else 'BLOCKED_BY_DATA' if j==8 else 'FIXED_AND_VERIFIED'
        fn=next(U.glob('*/'+k+'.csv')).relative_to(U).as_posix()
        rows.append(dict(id=j,instruction=name,status=status,implementation='src/'+code+'.py',source='merged_in_ and professor panel' if j<=12 or j==24 else 'car_data and car_merged' if j==25 else 'saved incremental probabilities' if j==15 else 'original manuscript and literature' if j>25 else 'V2 matched panel and archived fields',result=fn,check_and_scope=note))
    save(rows,'requirements_trace',1)
    save([dict(dimension=a,original=b,reconstruction=c) for a,b,c in [r.split('|') for r in """Population|First retained per firm-year|All source keys preserved
Outcome|Stored exceed_ext is above Q3|Provisional rolled deadline plus 15 days
History|Vendor count|Distinct matured prior opportunities
Disclosure|Multiple score vintages|Fixed C and I with literal spans
Controls|Current accounting information|Publication evidence gate
Prediction|Random median delay|Expanding development and chronological test
Inference|Multiple historical contrasts|Clustered joint comparisons and Holm adjustment
Event|Embedded Trust version|Three scores on common dated events""".splitlines()]],'comparison',3)
    x=csv(H/'script10_historical_metrics.csv')
    save(x[['split','model','N_train','N_test','AUC_ROC','input']],'historical_script10',3)
    save(csv(H/'table_check_summary.csv'),'archived_table_checks',3)
    save([dict(variable=k,source_rows=len(d),verified=0) for k,d in [('profit margin requires aligned net income and sales',panel()),('rating scale requires codebook',panel())]],'unavailable',5)
    save([dict(check='prior release pass count',suite=k,n=tab(k,17).status.eq('passed').sum()) for k in ['tests','reporting_tests']],'archived_counts',19)
if __name__=='__main__':run()
