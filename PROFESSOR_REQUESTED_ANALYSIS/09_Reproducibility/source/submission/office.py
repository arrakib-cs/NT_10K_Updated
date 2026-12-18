from .notes import *
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
from datetime import datetime
import openpyxl as xl
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
import re,io
DARK='173854';TEAL='00665F'
def normalize(path,files):
    with ZipFile(path,'w') as z:
        for k,b in sorted(files.items()):z.writestr(ZipInfo(k,(2026,12,18,12,0,0)),b,compress_type=ZIP_DEFLATED)
def book(filename,title,items):
    w=xl.Workbook()
    w.remove(w.active)
    w.properties.creator='NT annual disclosure research'
    w.properties.created=w.properties.modified=datetime(2026,12,18)
    checks={}
    for name,key,note,cols in items:
        df=get(key)
        df=df[cols.split()+[k for k in df if k not in cols.split()]]
        s=w.create_sheet(name)
        s.sheet_view.showGridLines=False
        s.sheet_properties.pageSetUpPr.fitToPage=True
        s.page_setup.orientation='landscape'
        s.page_setup.fitToWidth=max(1,len(df.columns)//10);s.page_setup.fitToHeight=0
        s.print_title_rows='1:5'
        s.sheet_properties.tabColor=TEAL
        for i,txt in enumerate([title+'  /  '+name,note,'Source   ·   10_Final_Tables_and_Figures/'+key+'.csv      |      Exploratory     •     Blank indicates unavailable or undefined'],1):
            s.merge_cells(start_row=i,end_row=i,start_column=1,end_column=min(len(df.columns),8))
            cell=s.cell(i,1,txt)
            cell.font=Font(name='Calibri',bold=i==1,size=15 if i==1 else 11,color='FFFFFF' if i==1 else DARK)
            cell.fill=PatternFill('solid',fgColor=DARK if i==1 else 'EFF5F6')
            cell.alignment=Alignment(indent=1,vertical='center',wrap_text=True)
            s.row_dimensions[i].height=[30,36,32][i-1]
        s.row_dimensions[5].height=34
        for j,k in enumerate(df,1):
            label=k.replace('_',' ')
            c=s.cell(5,j,label)
            c.fill=PatternFill('solid',fgColor=TEAL)
            c.font=Font(name='Calibri',color='FFFFFF',bold=True,size=11)
            c.alignment=Alignment(wrap_text=True,vertical='center',indent=1)
            width=max(16,min(40,len(label)+6),max((len(str(x))+3 for x in df[k] if isinstance(x,str)),default=0))
            s.column_dimensions[get_column_letter(j)].width=min(70,width)
        for i,row in enumerate(df.itertuples(index=False,name=None),6):
            for j,v in enumerate(row,1):
                if pd.isna(v):continue
                c=s.cell(i,j,v)
                if isinstance(v,str):c.data_type='s'
                c.font=Font(name='Calibri',size=11,color=DARK)
                if i%2==0:c.fill=PatternFill('solid',fgColor='F0F6FA')
                c.number_format='#,##0' if isinstance(v,int) and df.columns[j-1] not in ['year','start','end','notice_year'] else 'General'
                if isinstance(v,float):c.number_format='0.00E+00' if 0<abs(v)<.00001 else '#,##0.000000;[Red](#,##0.000000);0.000000'
                c.alignment=Alignment(vertical='center',indent=1,horizontal='left' if isinstance(v,str) else 'right')
            s.row_dimensions[i].height=18
        s.auto_filter.ref='A5:'+get_column_letter(len(df.columns))+str(5+len(df))
        s.freeze_panes='C6';s.sheet_view.zoomScale=85
        checks[name]=df
    buf=io.BytesIO();w.save(buf)
    with ZipFile(buf) as z:data={k:z.read(k) for k in z.namelist()}
    data['docProps/core.xml']=re.sub(rb'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',b'2026-12-18T12:00:00Z',data['docProps/core.xml'])
    file=DEST/filename
    normalize(file,data)
    w=xl.load_workbook(file,data_only=True)
    for name,d in checks.items():
        sheet=w[name]
        require(sheet.max_row==len(d)+5,'row count')
        for i,tup in enumerate(d.itertuples(index=False,name=None),6):
            for j,v in enumerate(tup,1):
                y=sheet.cell(i,j).value
                require((pd.isna(v) and y is None) or v==y or (isinstance(v,float) and np.isclose(y,v,atol=1e-13,rtol=1e-13)),'workbook drift '+name)
    w.close()
    return [(filename,k,len(d),d.size) for k,d in checks.items()]
def sheets():
    stats=book('08_Econometric_Results.xlsx','Annual notices',[
    ('Estimates','econometrics','Issuer-clustered inference. Read cohort and outcome before comparing slopes. M0 has no score coefficient.','sample model score outcome term n firms estimate lower upper se p holm change'),
    ('Link checks','link_sensitivity','Descriptive subsets with fixed complete-case score scaling. Pointwise intervals and Holm within this family.',''),
    ('Selection','selection','Complete means all three components available. Proxy is the share past the conditional end.',''),
    ('Falsification','falsification','Lead M1 is retrospective only. Log days means log of one plus days after the ordinary date.',''),
    ('Archived CAR','market','Exploratory three-day returns. v and e denote archived value and equal weighting.','sample term outcome n estimate lower upper p holm'),
    ('Scale','retrospective_bounds','Retrospective component ranges and outer bounds. These are distinct from fold-specific forecast parameters.',''),
    ('Coverage','descriptives','Full, main and complete populations. Floor and ceiling refer to the raw endpoints zero and one.',''),
    ('Labels','label_counts','Counts are mechanical. The inference scenario is excluded from estimation. Verified refers to legal labels.',''),
    ('Transitions','label_transitions','Old and late correspond to nominal and rolled conditional screens. Inferred late is a separate sensitivity.',''),
    ('Robustness','robustness','Residual rank correlations on common support. No modification of the model input.','')])
    stats+=book('09_Machine_Learning_Results.xlsx','Historical forecasts',[
    ('Performance','ML','Fixed ridge B0–B6 and M0–M7. Algorithm prefixes denote separate development choices. AP is useful when ranks tie.','scope model train test positive firms log_loss roc_auc pr_auc average_precision brier slope intercept'),
    ('Paired changes','ML_pairs','Model minus reference. Lower loss and Brier are favorable. Higher AUC and capture are favorable.',''),
    ('Intervals','ML_intervals','Pointwise 95% intervals from 2,000 paired issuer draws conditional on the fitted model.',''),
    ('Training bounds','bounds','Training minima, maxima and outer limits are frozen before validation and evaluation.',''),
    ('Development','development','C or tree parameter depends on algorithm. Chosen minimizes mean loss over three validation windows.','algorithm stage c start n validation loss chosen max_maturity'),
    ('Issuer overlap','issuer_overlap','Fixed predictions partitioned by presence in the estimation sample. Other issuers can have prior notices.',''),
    ('Cohorts','cohort_audit','Candidate cumulative cohorts through 2024. Scope changes with the screen and component coverage.',''),
    ('Scores','score_distributions','Held-out scores with frozen bounds. M0 has no score.',''),
    ('Grouped proof','proof','Ascending disjoint bins. Within counts positive-negative wins with ties split evenly. Loss and Brier are sums.','')])
    pd.DataFrame(stats,columns=['file','sheet','rows','checked_data_cells']).to_csv(V/'workbook_checks.csv',index=False)
def charts():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for j in [1,2]:
        fig,ax=plt.subplots(figsize=(7.5,2.8))
        fig.subplots_adjust(left=.1 if j==1 else .24,right=.96,bottom=.2,top=.84)
        ax.spines[['left','right','top']].set_visible(False)
        ax.spines['bottom'].set_color('#b3c0ca');ax.tick_params(length=0,labelsize=10,pad=6)
        ax.set_axisbelow(True)
        if j==1:
            y=get('year_flow')
            ax.bar(y.notice_year,y.n,color='#aac5d6',label='Supplied')
            ax.bar(y.notice_year,y.main,color='#175772',label='Screened')
            ax.grid(axis='y',color='#dce6ec')
            ax.set_xticks(range(2000,2025,3))
            ax.set_xlim(1999.3,2024.7);ax.legend(ncol=2,frameon=False,loc='upper right')
            ax.set_title('Notices by filing year',loc='left',fontsize=13,weight='bold',color='#173854')
        else:
            e=get('econometrics')
            a=e[(e['sample']=='reversal')|((e['sample'].isin(['prior_outcome','frozen']))&(e.model=='within'))]
            ax.axvline(0,color='#78909c',lw=1)
            for row,n in zip(a.itertuples(),range(3,-1,-1)):
                ax.plot([row.lower,row.upper],[n,n],color='#175772',lw=2)
                ax.scatter(row.estimate,n,s=42,color='#00665f')
            ax.set_yticks(range(3,-1,-1),['Pooled','Within firm','With prior result','Frozen history'])
            ax.set_ylim(-.5,3.5);ax.grid(axis='x',color='#e0e8ed')
            ax.set_title('Slope and 95% interval',loc='left',fontsize=13,weight='bold',color='#173854')
        fig.savefig(F/f'Figure_{j}.png',dpi=220,metadata={'Software':'matplotlib'})
        plt.close(fig)
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
RR='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
def rels(items):
    return '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="rId{n}" Type="{RR}/{t}" Target="{path}"/>' for n,t,path in items)+'</Relationships>'
def para(s,kind='body',br=False):
    sz,space={'body':(24,118),'title':(37,210),'h':(30,150),'sub':(25,86),'tag':(19,106),'cell':(21,46),'header':(21,54),'note':(21,120)}[kind]
    color='FFFFFF' if kind=='header' else '00665F' if kind=='tag' else '334F63' if kind=='note' else '152F46' if kind in ['title','h','sub'] else '161D23'
    style='<w:b/>' if kind in ('h','title','sub','tag','header') else '<w:i/>' if kind=='note' else ''
    b='<w:pageBreakBefore/>' if br else ''
    if kind in ('title','h','sub','tag'):b='<w:keepNext/>'+b
    level='<w:outlineLvl w:val="0"/>' if kind in ['title','h'] else ''
    return f'<w:p><w:pPr>{b}<w:spacing w:before="0" w:after="{space}" w:line="264" w:lineRule="auto"/>{level}</w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>{style}<w:color w:val="{color}"/><w:sz w:val="{sz}"/></w:rPr><w:t xml:space="preserve">{escape(str(s))}</w:t></w:r></w:p>'
def tab(rows):
    n=len(rows[0])
    widths=[max(len(str(row[j])) for row in rows) for j in range(n)]
    w=np.clip(np.array(widths)+3,11,27)
    sizes=[int(9300*z/sum(w)) for z in w]
    out='<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="9300"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="36" w:type="dxa"/><w:left w:w="85" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'+''.join(f'<w:gridCol w:w="{i}"/>' for i in sizes)+'</w:tblGrid>'
    for i,row in enumerate(rows):
        out+='<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if i==0 else '')+'</w:trPr>'
        fill='173854' if not i else 'EEF4F7' if i%2 else 'FAFBFC'
        for v,j in zip(row,sizes):
            out+=f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{j}"/><w:shd w:fill="{fill}"/></w:tcPr>'+para(v,'cell' if i else 'header')+'</w:tc>'
        out+='</w:tr>'
    return out+'</w:tbl>'
def picture(i):
    return f'''<w:p><w:r><w:drawing><wp:inline><wp:extent cx="5740000" cy="2142933"/><wp:docPr id="{i}" name="Figure {i}" descr="{'Counts by notice year' if i==1 else 'Pooled and within estimates with intervals'}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{i}" name="Figure {i}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId{i}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="5740000" cy="2142933"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'''
def doc(filename,pages):
    body='';media={};links=[(3,'footer','footer1.xml')]
    for j,blocks in enumerate(pages):
        for k,item in enumerate(blocks):
            if isinstance(item,list):body+=tab(item)
            elif isinstance(item,int):
                body+=picture(item);path=f'media/f{item}.png'
                links.append((item,'image',path));media['word/'+path]=(F/f'Figure_{item}.png').read_bytes()
            elif isinstance(item,tuple):body+=para(item[1],item[0],j>0 and k==0)
            else:body+=para(item)
    wd=f'''<w:document xmlns:w="{W}" xmlns:r="{RR}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>{body}<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:bottom="1440" w:left="1440" w:right="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>'''
    footer=f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:rPr><w:color w:val="435E70"/><w:sz w:val="18"/></w:rPr><w:t xml:space="preserve">Annual filing notices    /    18 December 2026      •      </w:t></w:r><w:fldSimple w:instr="PAGE"/></w:p></w:ftr>'
    types='''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>'''
    parts={'[Content_Types].xml':types,'_rels/.rels':rels([(1,'officeDocument','word/document.xml')]),'word/document.xml':wd,'word/footer1.xml':footer,'word/_rels/document.xml.rels':rels(links),**media}
    normalize(DEST/filename,parts)
    with ZipFile(DEST/filename) as z:
        require(z.testzip() is None,'docx CRC')
        for k in parts:
            if not k.endswith('.png'):ET.fromstring(z.read(k))
    return dict(file=filename,planned_pages=len(pages),all_text_tokens=sum(len(x.text.split()) for x in ET.fromstring(wd).iter('{'+W+'}t') if x.text),prose_excluding_references=sum(len(i.split()) for page in pages if not page[0][1].endswith('SOURCES') for i in page if type(i)==str))

