from .common import *
from professor.tables import paper
files=["01_Professor_Executive_Summary.docx","02_Complete_Final_Research_Manuscript.docx","03_Original_vs_New_Project_Comparison.docx","04_Professor_Requirements_Response.docx","05_Data_Preservation_and_Quality_Audit.docx","06_Financial_Variable_Recovery_Report.docx","07_Reconstructed_Timeliness_Methodology.docx","08_Reconstructed_Trust_Score_Methodology.docx","09_Credibility_and_Integrity_Validation.docx","10_Transparency_and_Consistency_Report.docx","11_Machine_Learning_Methodology.docx","12_Complete_Machine_Learning_Results.docx","13_Econometric_and_Robustness_Results.docx","14_Event_Study_Results.docx","15_Statistical_Validation_Report.docx","16_Research_Limitations_and_Next_Steps.docx"]
def run():
    text=''.join((U/f'src/text{i}.md').read_text(encoding='utf8') for i in range(2))
    sections={}
    for line in text.splitlines():
        if line.startswith('@'):
            key,title,tag=line[1:].split('|')
            sections[key]=page=[('tag',tag),('title',title)]
        elif line.startswith('|'):
            if not isinstance(page[-1],list):page.append([])
            page[-1].append(line[1:].split('|'))
        elif line.startswith('!'):page.append(('note',line[1:]))
        elif line.startswith('+'):page.append(('sub',line[1:]))
        elif line:page.append(line)
    requirements=load('requirements_trace')
    r=[]
    for j in range(0,28,7):
        key='req'+str(j);r.append(key)
        sections[key]=[('tag','Professor response   /   Annual notice study'),('title',f'Instructions {j+1}–{j+7}'),[['Request','Disposition','Evidence or limit']]+[[str(v.id)+'  '+v.instruction,{'FIXED_AND_VERIFIED':'Verified scope','PARTIALLY_RESOLVED':'Partial','BLOCKED_BY_DATA':'Pending'}[v.status],v.check_and_scope] for v in requirements.iloc[j:j+7].itertuples()],('note','Implementation, source and output links appear in Professor_Requirements_Traceability.xlsx. Status applies to the specified deliverable only.')]
    plans=['executive', ' '.join(list(sections)[1:-4]),'sample historical edges car',' '.join(r),'data sample clock sec','finance economy','history clock','score language separate','language readers','separate placebo','design general decision','historical factorial edges strong decision general','economy reversal placebo','car','edges strong decision general','conclusion readers sec']
    rows=[]
    for i,(name,keys) in enumerate(zip(files,plans,strict=True)):
        pages=[sections[k] for k in keys.split()]
        path=DIR[[21,18,21,1,2,5,6,9,7,10,12,12,13,14,15,20][i]]/name
        from submission import office
        from unittest.mock import patch
        graphics={'motivation':2,'sample':5,'clock':18,'history':6,'language':22,'score':17,'design':15,'factorial':7,'edges':8,'strong':19,'decision':14,'general':20,'reversal':16,'car':21,'conclusion':13}
        original=office.picture
        def picture(j):
            return original(j).replace('5740000','4830000').replace('2142933','2760000').replace('Pooled and within estimates with intervals',next(DIR[17].glob(f'{j:02}_*.png')).stem)
        if i==1:
            for a,key in enumerate(keys.split()):
                if key in graphics:
                    j=graphics[key];pages[a]=pages[a]+[j]
                    shutil.copyfile(next(DIR[17].glob(f'{j:02}_*.png')),P/f'Figure_{j}.png')
        with patch.object(office,'F',P),patch.object(office,'picture',picture):paper(path,pages)
        rows.append(dict(document=name,pages_requested=len(pages),word_tokens=len(str(pages).split()),sections=keys,sha256=digest(path)))
    save(rows,'documents',20)
if __name__=='__main__':run()
