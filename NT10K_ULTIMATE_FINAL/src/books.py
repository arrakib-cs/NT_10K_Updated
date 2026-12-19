from .common import *
from submission import office as word
import openpyxl as xl
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font,Alignment,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.filters import AutoFilter
from datetime import datetime
from unittest.mock import patch
import math,zipfile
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
            s.column_dimensions[get_column_letter(i)].width=max(15,min(70,maxlen+4),min(36,len(str(field))+5),25 if i<=2 else 0)
        for j,(title,height) in enumerate([(name+'    /    NT 10-K',27),(caption,55)],1):
            s.row_dimensions[j].height=height;s.merged_cells.add('A'+str(j)+':'+get_column_letter(min(len(d.columns),8))+str(j))
            s.append([styled(s,title,j-1)])
        s.append([]);s.row_dimensions[4].height=48
        s.append([styled(s,str(k) if 'threshold' in str(k) else str(k).replace('_',' '),2) for k in d.columns])
        for i,row in enumerate(d.itertuples(index=False,name=None),5):
            cells=[];longest=0
            for v in row:
                if pd.isna(v) or v=='':cells.append(None);continue
                fmt='General'
                if type(v)==float:fmt='0.00E+00' if 0<abs(v)<.00001 else '#,##0.000000;[Red](#,##0.000000);0.000000'
                if isinstance(v,str):fmt='@';longest=max(longest,len(v))
                cells.append(styled(s,v,3+i%2,fmt))
            if longest>66:s.row_dimensions[i].height=min(400,18*math.ceil(longest/49))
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
    m=tab('models',10);p=tab('pairs',12);di=tab('distribution',5)
    sheets=[]
    def book(title,names,caption='Exploratory annual notices, 2000–2024. See the table guide for sample, controls, timing and inference.'):
        items=[]
        for k in names.split():
            data=custom[k] if k in custom else load(k)
            assert len(data)>0,k
            tag=k.replace('V2_','').replace('_',' ').title()
            note=caption
            if 'classification_metrics_threshold' in data:note='Classification uses classification_metrics_threshold. Development cutoff shown separately when available. V2 default is 0.5.'
            if 'component' in data and 'delta' in data:note='Model minus reference. Smaller loss and larger AUC favor the addition. Joint issuer resampling. Intervals are pointwise.'
            items.append((tag,data,note))
        f=DIR[1 if title=='Professor_Requirements_Traceability' else 16]/(title+'.xlsx')
        proof=makebook(f,items)
        for row,k in zip(proof,names.split()):row['source']=k
        sheets.extend(proof)
    custom={'composite':m[m.family.eq('A')],'separate':m[m.family.eq('B')],'standalone':m[m.spec.isin(['M0','M5','M6','M7'])],'time_series':m[m.scope.isin(['nested','unseen','seen','novel','group','strict','newtext'])],'cold':m[m.scope.isin(['cold','missing','no_prior','available'])],'choices':m[m.scope=='choice'],'histories':di[di.variable.str.startswith('T')],'composite_stats':di[di.variable.str.contains('TS_|TRUST|M[0-7]')],'baseline':m[m.scope.str.startswith('B')],'selected_estimates':load('replication').query("sample=='B complete cuts'"),'event_focus':load('car_models').query("outcome=='car_neg1to1_v'"),'primary_ci':tab('intervals',12).query("model.str.startswith('T2.Ridge.')",engine='python')}
    book('Professor_Requirements_Traceability','requirements_trace comparison')
    book('Original_Variable_Preservation_Audit','preservation field_map V2_2_identity')
    book('Professor_Sample_Reconciliation','reconciliation sample_intersection V2_2_flow status applicability_flow label_counts joint_transitions')
    book('Financial_Variable_Comparison','financial_gate winsor V2_2_finances prior_public_facts V2_2_vintages V2_3_S1_roa rating_codes industry')
    book('Original_vs_New_Project','comparison reconciliation outcomes random_replay ridge_grid car_versions')
    book('Old_vs_New_Timeliness','histories V2_5_coverage prior_support V2_5_stability')
    book('Old_vs_New_Trust_Score','composite_stats formula_checks car_versions V2_17_archive_rules')
    book('Trust_Score_Alternatives','choices composite_stats V2_10_bounds')
    book('Trust_Score_Descriptive_Statistics','V2_5_distribution descriptives V2_8_pearson V2_8_spearman V2_8_partial V2_8_vif V2_4_ownership')
    book('M0_M7_Composite_Ablations','composite path_average')
    book('M0_M7_Separate_Feature_Ablations','separate path_average')
    for k in ['Timeliness','Credibility','Integrity']:
        custom['add_'+k]=p[p.component==k[0]]
        book('With_Without_'+k,'add_'+k+' ridge_grid')
    book('Individual_Component_Results','standalone V2_12_marginal')
    book('Incremental_Component_Comparisons','ridge_edges six_paths path_average extra_edges')
    book('ALL_ML_RESULTS','V2_10_models V2_10_decisions extra_models feature_weights V2_10_selection V2_10_grid model_inventory')
    book('Original_vs_New_ML_Results','random_replay historical_script10 V2_17_archive_replay ridge_grid')
    book('Strong_Baseline_Comparisons','baseline extra_models extra_edges feature_weights')
    book('Temporal_Validation_Results','time_series V2_10_validation V2_10_folds V2_12_calendar')
    book('Cold_Start_Prediction','cold applicability_flow')
    book('Statistical_Comparison_Results','V2_12_primary V2_12_pairs V2_12_intervals V2_12_refit V2_12_marginal')
    book('Calibration_Results','V2_10_decisions V2_10_calibration V2_10_models')
    book('Transparency_Consistency_Results','transparency language_links moderation span_check')
    book('ALL_ECONOMETRIC_RESULTS','replication V2_11_econometrics V2_11_sensitivity moderation placebos V2_11_influence V2_11_feedback')
    book('Event_Study_Results','car_versions car_coverage sheet_overlap saved_event_study_overall saved_event_study_by_tertile saved_event_study_regressions car_models car_windows V2_11_market_replay','Supplied decimal CAR by symmetric trading-day window. v and e indicate value and equal weights. Independent return reconstruction pending.')
    book('Robustness_Results','placebos saved_placebo_heterogeneity saved_10_robustness_pca V2_11_sensitivity V2_11_influence V2_8_robustness V2_8_I5')
    book('Final_Research_Issue_Ledger','issue_ledger requirements_trace')
    book('NT10K_ALL_FINAL_RESULTS','comparison requirements_trace reconciliation preservation outcomes label_counts financial_gate winsor V2_5_coverage composite_stats V2_8_pearson descriptives historical_correlations random_replay ridge_grid ridge_edges primary_ci V2_12_primary baseline extra_models V2_10_decisions selected_estimates V2_11_sensitivity moderation placebos event_focus issue_ledger')
    save(sheets,'workbook_proof',20)
if __name__=='__main__':run()
