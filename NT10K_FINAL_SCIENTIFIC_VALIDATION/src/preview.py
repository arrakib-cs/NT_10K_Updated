from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET,io
from functools import lru_cache
out=Path('NT10K_FINAL_SCIENTIFIC_VALIDATION/private')
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
@lru_cache(None)
def font(sz,kind):
    return ImageFont.truetype('C:/Windows/Fonts/times'+kind+'.ttf',sz)
def drawp(p,x,y,width):
    if p.find('.//'+W+'drawing')!=None:
        d=p.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
        pic=Image.open(io.BytesIO(z.read('word/media/f'+d.get('id')+'.png'))).resize((904,338))
        page.paste(pic,(x,int(y)))
        return y+354
    r=p.find(W+'r');text=r.find(W+'t').text or ''
    pr=r.find(W+'rPr')
    sz=int(pr.find(W+'sz').get(W+'val'))
    f=font(sz,'bd' if pr.find(W+'b')!=None else 'i' if pr.find(W+'i')!=None else '')
    color='#'+pr.find(W+'color').get(W+'val')
    lines=['']
    for w in text.split():
        t=(lines[-1]+' '+w).strip()
        if f.getlength(t)>width:lines.append(w)
        else:lines[-1]=t
    for line in lines:
        draw.text((x,y),line,font=f,fill=color)
        y+=sz*1.30
    return y+int(p.find('.//'+W+'spacing').get(W+'after'))/10
def start():
    global page,draw,y
    page=Image.new('RGB',(1224,1584),'white');draw=ImageDraw.Draw(page);y=144
pages=[]
def finish():
    print(len(pages)+1,round(y),'/ 1440',file.name)
    assert y<=1440
    draw.text((800,1485),'Annual filing notices     /     18 December 2026',font=font(18,''),fill='#49637a')
    pages.append(page)
for file in sorted(Path('NT10K_FINAL_SCIENTIFIC_VALIDATION').rglob('*.docx')):
    start()
    with ZipFile(file) as z:
        for obj in ET.fromstring(z.read('word/document.xml')).find(W+'body'):
            if obj.tag==W+'p':
                if obj.find('.//'+W+'pageBreakBefore')!=None:finish();start()
                y=drawp(obj,144,y,936)
            if obj.tag==W+'tbl':
                for tr in obj.findall(W+'tr'):
                    x=144;yy=y
                    for tc in tr.findall(W+'tc'):
                        w=int(tc.find('.//'+W+'tcW').get(W+'w'))//10
                        draw.rectangle((x,y,x+w,y+36),fill='#'+tc.find('.//'+W+'shd').get(W+'fill'))
                        yy=max(yy,drawp(tc.find(W+'p'),x+8,y+3,w-16));x+=w
                    y=yy+2
        finish()
sheet=Image.new('RGB',(6*320,6*414),'#b8c5cd')
for j,page in enumerate(pages):sheet.paste(page.resize((312,404)),(j%6*320,j//6*414))
sheet.resize((1350,1746)).save(out/'preview.png')



charts=Image.new('RGB',(4*390,5*228),'#e1e9ef')
for j,path in enumerate(sorted((out.parent/'14_Figures').glob('*.png'))):
    pic=Image.open(path).convert('RGB')
    pic.thumbnail((387,225));charts.paste(pic,(j%4*390,j//4*228))
charts.save(out/'charts.png')
