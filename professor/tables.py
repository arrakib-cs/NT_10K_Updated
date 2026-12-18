from .models import *
from submission import office as word
import openpyxl as xl
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font,Alignment,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.filters import AutoFilter
from datetime import datetime
from unittest.mock import patch
import math,zipfile
def paper(path,pages):
    with patch.object(word,'DEST',path.parent):
        return word.doc(path.name,pages)
def manuscript_table(d):
    def fmt(v):
        if pd.isna(v):return '—'
        if isinstance(v,float):return f'{v:.4f}' if abs(v)>=.0001 or v==0 else f'{v:.1e}'
        return str(v)
    return [list(d.columns)]+[[fmt(x) for x in t] for t in d.itertuples(index=False,name=None)]
def base_tables():
    m=get('results');s=get('summary');q=get('contrasts');e=get('econometrics')
    a=m.query("scope=='matched' and algorithm=='Ridge' and family=='A'")
    c=m.query("scope=='matched' and algorithm=='Ridge'").set_index('model')
    v=s[s.scope=='matched'].set_index('variable')
    tables=[]
    def add(title,df,note):
        tables.append((title,df,note))
    add('Sample and coverage',get('flow')[['scope','n','issuers','nominal','rolled','T_known']].rename(columns={'scope':'Group','issuers':'Firms','nominal':'Old Y','rolled':'New Y','T_known':'T known'}),'Counts overlap. Old Y uses nominal dates and New Y uses rolled dates. Neither is a legal finding.')
    for title,keys,labels in [('Timeliness',['TIMELINESS_ARCHIVE','TIMELINESS_OLD','T_V2','T_1','T_3','T_5','TIMELINESS_NEW','T_decay'],['Stored','As-of old','V2','1 year','3 years','5 years','All prior','Decay']),('Trust Score',['TRUST_ARCHIVE_CONTROL','TRUST_SCORE_OLD','TRUST_V2_CONTROL','TRUST_SCORE_NEW','score_change'],['Stored T','As-of old','V2 T','New','Change'])]:
        d=v.loc[keys,['n','mean','sd','p25','median','p75']].copy();d.insert(0,'Version',labels)
        add(title,d,'Within the 2,283 matched notices. Short windows exclude missing histories. Stored T is for diagnostics only.')
    cols=['C','TIMELINESS_OLD','TIMELINESS_NEW','I','TRUST_SCORE_OLD','M1']
    h=get('pearson').set_index('variable').loc[cols,cols];h.columns=['C','Old T','New T','I','Old M1','M1'];h.insert(0,'Field',h.columns)
    add('Component correlations',h,'Pearson correlations on 2,283 matched records. Scores use retrospective references.')
    defs=pd.DataFrame([dict(Model=k,Formula='Baseline' if not t else 'MM('+('+'.join(t) if len(t)==1 else '('+'+'.join(t)+')/'+str(len(t)))+')',In=t or 'None',Out=''.join(i for i in 'CTI' if i not in t) or 'None',Usable=5861 if not t else int(s.query("scope=='screen' and variable==@k").n.iloc[0])) for k,t in SETS.items()])
    defs['Missing']=5861-defs.Usable
    add('Equal-weight configurations',defs,'MM denotes outer MinMax scaling. Letters denote individually normalized inputs. M0 has no numeric score.')
    def brief(d,labels):
        x=d[['roc_auc','pr_auc','log_loss','brier','cv_loss']].copy()
        x.columns=['AUC','PR area','Loss','Brier','CV loss'];x.insert(0,'Model',labels)
        return x
    ids=['A.M0','reference.OldT','A.M6','reference.Old','A.M1','B.M1']
    add('Old and new information',brief(c.loc[['matched.Ridge.'+k for k in ids]],['Baseline','Old T','New T','Old M1','New M1','Separate']),'Structured ridge. The old measure uses as-of counts. Every row uses 2,049 training and 222 evaluation observations.')
    add('Adding single components',brief(a[a.spec.isin(['M0','M5','M6','M7'])],['Baseline','C only','T only','I only']),'Ridge on an identical control set. PR area is trapezoidal. Average precision is separate in the workbook.')
    for k,label in [('T','Timeliness'),('C','Credibility'),('I','Integrity')]:
        v=q[(q.component==k)&(q.end=='M1')&(q.algorithm=='Ridge')&(q.family=='A')&q.metric.isin(['roc_auc','pr_auc','average_precision','log_loss','brier','captured_per_100','slope','intercept'])]
        t=v[['metric','before','after','difference','low','high']].copy();t.columns=['Metric',v.start.iloc[0],'M1','Change','Low','High']
        t['Metric']=t.Metric.replace({'roc_auc':'AUC','pr_auc':'PR area','average_precision':'AP','captured_per_100':'Hits / 100','log_loss':'Log loss'})
        add('With and without '+label,t,'Full M1 less the reduced composite. Lower loss is favorable. Limits are paired issuer percentiles at 95%.')
    for fam in 'AB':
        v=m.query("family==@fam and scope=='matched'").pivot(index='algorithm',columns='spec',values='log_loss').reset_index().rename(columns={'algorithm':'Learner','M0':'M0'})
        v.Learner=v.Learner.replace({'Characters':'Chars','ExtraTrees':'ET','Histogram':'Hist','LightGBM':'LGBM','CatBoost':'Cat','XGBoost':'XGB','Elastic':'EN'})
        add('Composite scores by learner' if fam=='A' else 'Separate features by learner',v,'Matched log loss. All 222 evaluation notices enter every cell. Chars and Words add text to control and history fields.')
    z=q.query("family=='A' and algorithm=='Ridge' and metric=='log_loss' and component!='CTI'").sort_values(['component','start'])
    z=z[['component','start','end','difference','low','high','holm']].copy();z.columns=['Add','From','To','Loss Δ','Low','High','Holm p']
    add('Twelve component additions',z,'Structured ridge. Larger configuration less smaller. Pointwise 95% limits. Holm covers the full learner and family.')
    v=get('validation').query("family=='A' and algorithm=='Ridge' and scope=='matched'").pivot(index='spec',columns='origin',values='log_loss').reset_index()
    v.columns=['Model','2010–12','2013–15','2016–19'];v['Mean']=v.iloc[:,1:].mean(1)
    add('Expanding-window validation',v,'Validation log loss for composite ridge. Each block receives the same weight. Training outcomes precede the seven-day embargo.')
    v=a[['spec','tn','fp','fn','tp','accuracy','recall','specificity']].copy();v.columns=['Model','TN','FP','FN','TP','Acc.','Recall','Spec.']
    add('Classification at 0.50',v,'Composite ridge. Zero predicted positives make positive precision undefined. The archived software convention records zero.')
    v=q.query("algorithm=='Ridge' and metric=='log_loss' and (family=='comparison' or component=='CTI')").copy()
    v.loc[v.component=='CTI','component']='Full '+v.family
    v=v[['component','difference','low','high','holm']];v.columns=['Comparison','Loss Δ','Low','High','Holm p']
    add('Paired log loss comparisons',v,'Update uses new less old. Label changes affect training and evaluation targets and prevalence. The two outcomes have different meanings.')
    v=e.query("sample=='matched' and model=='LPM' and spec!='M0'")[['spec','n','estimate','se','lower','upper','holm']].copy()
    v.spec=v.spec.replace({'TIMELINESS_OLD':'Old T','TIMELINESS_NEW':'New T','TRUST_SCORE_OLD':'Old M1','TRUST_V2_CONTROL':'V2 CTI'})
    v.columns=['Term','N','Slope','SE','Low','High','Holm p']
    add('Pooled probability models',v,'Industry and year indicators with firm-clustered standard errors. M0 is the control-only model, reported in the workbook.')
    v=e.query("sample=='repeat' and spec in ['TRUST_SCORE_OLD','M1','fixed_score','M2']")[['model','spec','n','estimate','lower','upper']].copy()
    v.spec=v.spec.replace({'TRUST_SCORE_OLD':'Old M1','fixed_score':'Frozen T'});v.columns=['Model','Term','N','Slope','Low','High']
    add('Within-firm sensitivity',v,'Same 528 repeat issuers. Within models remove issuer means and include year effects. Frozen T uses the first observed eligible history.')
    return tables
def render_tables(tables):
    pages=[];latex=[]
    for i,(title,d,note) in enumerate(tables,1):
        save(d,'Table_%02d'%i,TB)
        t=manuscript_table(d)
        pages.append([('tag','RESEARCH TABLES     /     %02d OF 18'%i),('h',title),t,('note',note)])
        def tex(s):
            for before,after in [('_',r'\_'),('%',r'\%'),('Δ',r'$\Delta$'),('–','--'),('—','---')]:s=s.replace(before,after)
            return s
        latex.extend([r'\begin{table}[htbp]\centering\small',r'\caption{'+title+'}',r'\resizebox{\linewidth}{!}{\begin{tabular}{l'+'r'*(len(d.columns)-1)+r'}\toprule',*[' & '.join(tex(x) for x in row)+r' \\'+(r'\midrule' if j==0 else '') for j,row in enumerate(t)],r'\bottomrule\end{tabular}}',r'\par\smallskip\raggedright\footnotesize '+tex(note),r'\end{table}'])
    write(TB/'Research_Tables.tex','% Include booktabs and graphicx\n'+'\n'.join(latex))
    paper(TB/'Research_Tables.docx',pages)
def makebook(path,items):
    w=xl.Workbook(write_only=True)
    w.properties.creator='Annual reporting research';w.properties.created=w.properties.modified=datetime(2026,12,18)
    stats=[];styles={}
    def styled(s,val,kind,fmt='General'):
        cell=WriteOnlyCell(s,value=val)
        if isinstance(val,str):cell.data_type='s'
        key=(kind,fmt)
        if key not in styles:
            color=['183950','E8F2F3','00655F','F1F6F8','FFFFFF'][kind]
            cell.fill=PatternFill('solid',fgColor=color)
            cell.font=Font(name='Calibri',size=14 if kind==0 else 10,color='FFFFFF' if kind in (0,2) else '15384E',bold=kind in (0,2))
            cell.alignment=Alignment(vertical='center',wrap_text=kind in [1,2] or fmt=='@',indent=1)
            cell.number_format=fmt;styles[key]=cell._style
        else:cell._style=styles[key]
        return cell
    for name,d,caption in items:
        s=w.create_sheet(name[:31]);s.sheet_view.showGridLines=False;s.sheet_view.zoomScale=85
        s.freeze_panes='C5';s.sheet_properties.pageSetUpPr.fitToPage=True;s.page_setup.orientation='landscape';s.page_setup.fitToWidth=max(1,len(d.columns)//10);s.page_setup.fitToHeight=0
        s.print_title_rows='1:4';s.sheet_properties.tabColor='00655F'
        last=get_column_letter(len(d.columns))
        s.auto_filter=AutoFilter(ref=f'A4:{last}{len(d)+4}')
        for i,field in enumerate(d,1):
            maxlen=max((len(str(k)) for k in d[field] if isinstance(k,str)),default=0)
            s.column_dimensions[get_column_letter(i)].width=max(15,min(70,maxlen+4),min(28,len(str(field))+5),25 if i<=2 else 0)
        for j,(title,height) in enumerate([(name+'    /    NT 10-K',27),(caption,40)],1):
            s.row_dimensions[j].height=height;s.merged_cells.add('A'+str(j)+':'+get_column_letter(min(len(d.columns),8))+str(j))
            s.append([styled(s,title,j-1)])
        s.append([]);s.row_dimensions[4].height=33
        s.append([styled(s,str(k).replace('_',' '),2) for k in d.columns])
        for i,row in enumerate(d.itertuples(index=False,name=None),5):
            cells=[];longest=0
            for v in row:
                if pd.isna(v) or v=='':cells.append(None);continue
                fmt='General'
                if type(v)==float:fmt='0.00E+00' if 0<abs(v)<.00001 else '#,##0.000000;[Red](#,##0.000000);0.000000'
                if isinstance(v,str):fmt='@';longest=max(longest,len(v))
                cells.append(styled(s,v,3+i%2,fmt))
            if longest>66:s.row_dimensions[i].height=17*math.ceil(longest/59)
            s.append(cells)
        stats.append(dict(workbook=path.name,worksheet=name,rows=len(d),cells=d.size))
    w.save(path)
    w=xl.load_workbook(path,read_only=True,data_only=True)
    for name,d,_ in items:
        rows=w[name[:31]].iter_rows(min_row=5,max_col=len(d.columns),values_only=True)
        count=0
        for j,(a,b) in enumerate(zip(rows,d.itertuples(index=False,name=None),strict=True)):
            for x,y in zip(a,b):
                if x==y or (x is None and (pd.isna(y) or y=='')):continue
                require(isinstance(y,float) and np.isclose(x,y,atol=1e-13,rtol=1e-12),f'{name} {j} {x} {y}')
            count+=1
        require(count==len(d),'row count')
    w.close()
    print(path.name,flush=True)
    return stats

def run():
    tables=base_tables();render_tables(tables)
    checks=[]
    def build(f,items):checks.extend(makebook(f,items))
    build(TB/'Research_Tables.xlsx',[('%02d '%i+title[:27],d,note) for i,(title,d,note) in enumerate(tables,1)])
    m=get('results');v=get('validation');q=get('contrasts');e=get('econometrics');s=get('summary');f=get('feature_ledger')
    ranks='Matched 2020–24 • 2,049 training, 222 evaluation, 133 issuers. Lower loss and Brier are preferable. Blank values are unavailable.'
    def sheet(title,d,cap=ranks,first=''):
        keys=first.split()
        return (title,d[keys+[col for col in d if col not in keys]],cap)
    def scores(title,x,cap=ranks):
        return sheet(title,x,cap,'algorithm family spec train test positive firms roc_auc pr_auc log_loss brier cv_loss')
    stats=sheet('Sample statistics',get('flow'),'Screens overlap. Each row counts notices. Historical opportunities are counted per forecast origin.')
    defs=sheet('Variable definitions',f,'Field availability and eligibility. Missing values refer to all 7,460 source rows.')
    build(METH/'Variable_Definitions.xlsx',[defs,sheet('Training bounds',get('bounds'),'Frozen ranges by forecast origin. Scores are never imputed.'),sheet('Descriptive bounds',get('retrospective_bounds'),'Estimation samples only. No retrospective scores used for forecasting.')])
    comp=scores('Composite M0-M7',m.query("family=='A' and scope=='matched'"))
    sep=scores('Separate M0-M7',m.query("family=='B'"))
    cohort=scores('Available cases',m.query("scope=='available'"),'Structured ridge. Sample sizes vary. No paired comparison across different rows.')
    match=m[m.scope=='matched']
    old=scores('Old and new',match.query("family=='reference' or (family=='A' and spec in ['M0','M1','M6']) or (family=='B' and spec=='M1')"),'Old and OldT use prior counts. V2 uses nominal historical outcomes. M1 and M6 use new T. Family B fits each feature separately.')
    ind=scores('Individual',match.query("family=='A' and spec in ['M0','M5','M6','M7']"))
    sections=[]
    for k,n in zip('TCI',['Timeliness','Credibility','Integrity']):
        section=sheet('Remove '+n,get('removals').query("component==@k"),'Without minus with. For log loss, a positive removal change favors keeping the component. Both families included.')
        sections.append(section)
        build(ML/('With_Without_'+n+'.xlsx'),[section,scores('Paired levels',match[match.family.isin(['A','B'])&match.spec.isin(['M1',{'T':'M2','C':'M3','I':'M4'}[k]])])])
    edges=sheet('Twelve additions',get('edges'),'After minus before. Lower loss is favorable. Holm adjusts within learner and family. Global Holm spans planned contrasts.')
    avg=sheet('Average contribution',get('average_contribution'),'Simple mean of the four marginal loss changes per component with paired issuer draws. Each edge has equal weight.')
    cv=sheet('Cross validation',v,'Three expanding windows. Origin is the first evaluation year. A and B indicate composite and separate.', 'algorithm family spec origin train test positive roc_auc log_loss')
    params=sheet('Tuning',get('tuning'),'M0 loss determines one common setting per learner. See design.json and src/ml/primary.py.')
    lev=sheet('Confidence intervals',get('intervals'),'2,000 paired issuer draws with fixed forecasts. Intervals are pointwise. Undefined calibration draws are excluded.')
    pairs=sheet('Paired contrasts',q,'Model minus reference. Nominal outcome comparisons change prevalence. See methodology before interpreting.')
    post=scores('Recalibration and stacking',get('supplement'),'Nested temporal calibration and averaging on matching tests. Base fit uses the earlier subset only.')
    aux=[post,sheet('Post CV',get('supplement_validation'),'Training tail reserved for calibration.'),sheet('Post comparisons',get('supplement_pairs'),'M1 minus M0, matched issuer bootstrap.'),sheet('Post intervals',get('supplement_intervals'))]
    econ=sheet('Econometric results',e,'Issuer clusters. LPM and logit use conditional exceedance, PPML and OLS use ordinary days unless stated. IQR change uses model-specific units.','sample model spec outcome n firms estimate se lower upper p holm fit')
    sens=scores('History windows',m.query("family=='window'"),'Each shorter window has its own matched reference with all history. Rolling restricts training to the last seven years.')
    label=scores('Target changes',m.query("family=='nominal'"),'Same IDs with nominal labels. Higher prevalence changes the metric scale.')
    robust=sheet('Robustness',e.query("sample not in ['matched','available']"),'Preserve opposing signs and sample changes. Archived count is descriptive only.','sample model spec n estimate lower upper p holm')
    history=sheet('Archive replay',get('archive_replay'),'Recomputed from frozen prediction vectors. Historical outcomes and cohorts differ across stages.')
    total=scores('All primary fits',m,'See scope and target. Matched and available runs have different denominators. Nominal and late use different labels.')
    for fname,items in [('ALL_ML_RESULTS',[total,*aux,history]),('Old_vs_New_ML_Results',[old,label,sheet('Differences',q.query("family=='comparison'"))]),('Individual_Components_Results',[ind,avg]),('M0_M7_Composite_Ablations',[comp,cohort]),('M0_M7_Separate_Feature_Ablations',[sep]),('Incremental_Component_Comparisons',[avg,edges]),('Cross_Validation_Results',[cv,params,aux[1]]),('Statistical_Comparison_Results',[pairs,lev,*aux[2:]])]:build(ML/(fname+'.xlsx'),items)
    for fname,items in [('ALL_ECONOMETRIC_RESULTS',[econ]),('Regression_Comparisons',[sheet('Repeat panel',e.query("sample in ['repeat','adjusted']"),'Repeat observations. Compare terms using the IQR change and reference bounds.','sample model term estimate lower upper n change'),sheet('Pooled versus within',e.query("sample=='matched' and model in ['LPM','within']"),'Full pooled and repeat-only within. Use Repeat panel to keep rows identical.','spec model n estimate lower upper')]),('Robustness_Results',[robust,sens,label])]:build(EC/(fname+'.xlsx'),items)
    def desc(title,keys):return sheet(title,s[s.variable.isin(keys)],'Scope controls the denominator. Floor and ceiling are fractions exactly at zero and one.')
    status=sheet('Validation limitations',get('status'),'Software checks and scientific evidence have separate dispositions.')
    names=[('Logit','Logistic regression'),('Lasso','LASSO'),('RF','Random forest'),('XGBoost','XGBoost')]
    master=[sheet('Executive summary',tables[5][1],'Structured ridge on 222 matched test notices. New M1 has no conclusive incremental gain. All labels are provisional.'),stats,
        desc('Old Timeliness',['TIMELINESS_ARCHIVE','TIMELINESS_OLD','T_P1','T_V2']),desc('New Timeliness',['TIMELINESS_NEW','T_1','T_3','T_5','T_decay','T_VERIFIED','T_ORDINARY','T_COMMITMENT','T_change']),
        desc('Old Trust Score',['TRUST_SCORE_OLD','TRUST_ARCHIVE_CONTROL','TRUST_V2_CONTROL']),desc('New Trust Score',['TRUST_SCORE_NEW','score_change',*list(SETS)[1:]]),
        sheet('Component correlations',get('pearson'),'Matched pairwise Pearson coefficients. Blank for undefined correlations.'),
        sheet('Configuration formulas',tables[4][1],tables[4][2]),comp,sep,old,*sections,edges,avg,
        *[scores(n,m[m.algorithm==alg]) for alg,n in names],scores('Additional models',m[~m.algorithm.isin([k for k,n in names])],'Read scope and target before comparing. Historical exploratory fits only.'),
        cv,params,sheet('Classification',m[['model','test','positive','negative','tn','fp','fn','tp','accuracy','balanced_accuracy','recall','precision','specificity','npv','f1','top_decile_recall']],'Threshold 0.5. Zero probability of positive prediction gives reported precision zero. NPV missing if no negative predictions.'),
        lev,pairs,econ,robust,sens,cohort,label,*aux,history,sheet('Data coverage',get('coverage'),'Origins are observations. Opportunities repeat across origins. Do not sum ordinary and extension rates.'),status,defs]
    build(D/'NT10K_ALL_FINAL_RESULTS.xlsx',master)
    save(checks,'workbook_validation',AU)
if __name__=='__main__':run()

