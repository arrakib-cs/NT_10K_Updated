from .models import *
def run():
    d=read(DATA/'Final_Analysis_Dataset.csv')
    prior=read(ROOT/'FINAL_PROFESSOR_SUBMISSION/04_Variable_Definitions.csv')
    defs=dict(zip(prior.variable,prior.definition))
    defs['provided_deadline']='Supplied unadjusted due date'
    defs['prior_last_date']='P1 latest prior maturity date'
    ledger=set(read(PRIOR/'labels.csv'))
    defs.update(dict(gvkey='Supplied issuer key retained as a string',cik='Candidate SEC issuer code',accession='Candidate annual notice accession',original_filed='Candidate SEC annual date',candidate_actual='Mechanical document-pair filing date',status_candidate='Cover classification screen',regulatory_box='SEC document representation screen',AC_FORM_FKEY='Supplied matched form',DeadlineDays='Supplied ordinary calendar term',historical_status='Earlier archival retention classification',
        notice_timely='Notice no later than next business day after ordinary date',notice_early='Notice precedes modeled ordinary date',assumed_B='Supplied Part II B indicator equals one',schedule_supported='Supplied term possible in period',holiday_shift='Ordinary date rolled',extension_roll='Conditional end rolled',relief_window='Ordinary date in broad 2020 relief screen',SEC_lead='Candidate metadata pair',SEC_disagree='Candidate date conflicts with supplied original',sec_pair='SEC document pairing screen passed',eligibility='Legal status held for independent review',T_P1='Prior release P1 provisional historical rate',T_V2='Earlier V2 nominal 15-day historical rate',word_count='Supplied notice narrative tokens',nt_count='Stored historical count with unresolved chronology',state='P1 internal alignment evidence state',text_sha='SHA-256 of input text',aligned='Candidate SEC period and notice day agree',original_accession='Candidate annual accession',original_form='SEC annual candidate type',annual_amendments='Metadata annual amendment count',
        prior_periods='Distinct visible earlier NT annual periods',prior_duplicate_periods='Visible earlier periods with multiple records',prior_unique_observed='Date-mature unique annual matches before screens',ordinary_n='Supported prior originals before extension conditions',ordinary_success='Prior original on or before modeled ordinary date',prior_n='Eligible unique earlier matured extension opportunities',prior_success='Eligible prior originals by rolled conditional end',prior_failure='Eligible prior originals after rolled conditional end',prior_missing='Prior periods less eligible opportunities including exclusions',prior_immature='Earlier periods without a match date strictly before origin, may overlap exclusions',prior_latest='Latest prior outcome date used in T',prior_mean_days='Mean ordinary delay among prior opportunities',prior_last_fail='Proxy failure on latest eligible prior notice',TIMELINESS_ARCHIVE='1 minus clipped stored nt_count less one divided by three',TIMELINESS_OLD='1 minus capped visible prior periods divided by three. Legacy shape with as-of inputs',TIMELINESS_NEW='prior_success divided by prior_n if positive',T='Alias of TIMELINESS_NEW',T_VERIFIED='Reviewed extension rate unavailable',T_COMMITMENT='Independently reviewed voluntary promise rate unavailable',verified_n='Signed historical extension opportunities',commitment_n='Signed promise opportunities',overlap_n='Eligible conditional periods also present on ordinary clock',history_state='As-of coverage category',T_ORDINARY='ordinary_success divided by ordinary_n',decay_n_eff='Kish effective size from half-life weights',T_decay='1095-day half-life weighted success by earlier notice age',month='Calendar filing month',complete='Passes main outcome screen and matched raw component requirements',has_history='At least one prior eligible opportunity',validated='Independently validated measurement flag',T_change='New minus as-of legacy T',score_source='Component provenance',T_old_norm='Legacy as-of T scaled to matched retrospective bounds',TRUST_SCORE_OLD='As-of count penalty in an equal-weight P1 composite',TRUST_ARCHIVE_CONTROL='Stored count in equal-weight P1 composite, retrospective only',TRUST_V2_CONTROL='Earlier nominal reliability with fixed P1 language',TRUST_SCORE_NEW='Reconstructed equal-weight M1',score_change='Reconstructed minus as-of legacy score',matched_split='Final chronological matched assignment'))
    for j in [1,3,5]:
        for name,txt in [('n','Eligible opportunities'),('wins','Successes'),('T','Success rate')]:defs[f'{name}_{j}']=f'{txt} in trailing {j} calendar years by prior notice'
    for k in 'CTI':
        defs[k+'_norm']=k+' normalized on complete retrospective reference'
        defs['missing_'+k]=k+' unavailable'
    for k,v in SETS.items():defs[k]='Retrospective MinMax mean of normalized '+v if v else 'Baseline has no numeric score'
    for k in ['PART2_A_CHECK','PART2_B_CHECK','PART2_C_CHECK','PART4_3_CHECK']:defs[k]='Supplied NT form response '+k.replace('_CHECK','')
    rows=[]
    for k in d:
        available='excluded';time='retrospective or unsupported date';risk='excluded from features'
        if k in BASE+['word_count','notice_date','year']:
            time='notice date assumed';available='controls or calendar';risk='version unconfirmed'
        if k in ['prior_periods','prior_mean_days','prior_last_fail']:
            available='strong history input';time='strictly prior';risk='provisional links'
        if k in ['C','I','T','TIMELINESS_OLD','TIMELINESS_NEW','T_V2','T_decay','T_1','T_3','T_5']:
            available='experimental raw component';time='at notice' if k in 'CI' else 'strictly prior';risk='unvalidated'
        if k in ['late','old']:available='outcome only';time='supplied annual filing date'
        if k=='gvkey':available='grouping and linkage only';risk='identity unresolved'
        if k=='ff12':available='retrospective regressions only'
        source='Supplied fields or P1 label ledger' if k in ledger or k in base_fields else 'P1 language rules' if k in ['C','I','state','template','severity','text_sha'] else 'Candidate SEC metadata' if k in ['original_accession','original_form','annual_amendments','aligned'] else 'Derived by professor.panel'
        rows.append(dict(variable=k,definition=defs[k],source=source,clock=time,missing=d[k].eq('').sum(),use=available,limitation=risk))
    save(rows,'Data_Dictionary',DATA)
    finance=read(PRIOR.parent/'results/financial_audit.csv')
    notes={'at':'assets','sale':'sales','firm_age':'firm age','sprate':'credit rating field','rd2at':'R&D over assets','ebitdp2at':'earnings before interest taxes depreciation over assets','tobq':'Tobin Q proxy','leverage2at':'leverage over assets','leverage2at2':'second leverage measure','cash2at':'cash over assets','mkcap':'market capitalization','m2b':'market to book','capx2at':'capital expenditure over assets','altz':'Altman Z proxy','roa1':'asset return variant 1','roa2':'asset return variant 2','roe':'equity return','lntobq':'log Q','lnmkcap':'log capitalization','lnta':'log assets','lnsales':'log sales','curr_price_close':'current close','curr_tso':'current share count','curr_tso_mc':'current capitalization field','priorqu_tso_markcap':'prior quarter market capitalization','exchg':'exchange','big4':'auditor group','is_accel_filer':'accelerated snapshot'}
    for r in finance.itertuples():
        k=r.variable.lower()
        rows.append(dict(variable=r.variable,definition=('lagged ' if k.startswith('lag_') else '')+notes.get(k.removeprefix('lag_'),'supplied field '+k),source='Vendor-linked panel',clock='publication unresolved',missing=len(d)-int(r.populated),use='excluded',limitation='vintage, identity, unit or denominator'))
    g=base()
    for k in ['CURR_AUD_FKEY','PREV_AUD_FKEY','AUD_AT_FILE_DATE','SIC_CODE_FKEY','latest_notice','latest_filing','accel_period','financial_period','nt_10q','narrative_clean']:
        text=k=='narrative_clean'
        rows.append(dict(variable=k,definition='Annual narrative, training TF-IDF vocabulary only' if text else 'Supplied '+k.replace('_',' ').lower(),source='Vendor events',clock='notice assumed' if text else 'as-of unresolved',missing=g[k].eq('').sum(),use='text comparisons' if text else 'excluded',limitation='unverified vintage or scope'))
    save(rows,'feature_ledger')
base_fields=['ff12','word_count','PART2_A_CHECK','PART2_B_CHECK','PART2_C_CHECK','PART4_3_CHECK','nt_count']
if __name__=='__main__':run()

