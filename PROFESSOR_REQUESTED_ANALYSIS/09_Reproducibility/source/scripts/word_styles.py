"""Native Word report with page numbering, keep controls and genuine footnotes."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.oxml import OxmlElement as xml
from docx.oxml.ns import qn
from docx.opc.part import Part
from docx.opc.packuri import PackURI
from docx.opc.constants import RELATIONSHIP_TYPE as RT, CONTENT_TYPE as CT
from lxml import etree
from pathlib import Path
from datetime import datetime
import re

def el(name,parent,**props):
    element=xml('w:'+name)
    for k,v in props.items():element.set(qn('w:'+k),str(v))
    parent.append(element)
    return element

class Paper:
    def __init__(self,title,subtitle=''):
        d=self.doc=Document()
        cp=d.core_properties
        cp.author='NT 10-K research project'
        cp.title=title
        cp.last_modified_by='NT 10-K research project'
        cp.created=cp.modified=datetime(2026,12,14)
        section=d.sections[0]
        section.page_width=Inches(8.5)
        section.page_height=Inches(11)
        section.left_margin=section.right_margin=section.top_margin=section.bottom_margin=Inches(1)
        for name,sz in [('Normal',12),('Title',18),('Heading 1',15),('Heading 2',13),('Heading 3',12),
                        ('Caption',10.5),('Footer',10),('Header',10)]:
            s=d.styles[name]
            s.font.name='Times New Roman'
            s.font.size=Pt(sz)
            s.font.color.rgb=RGBColor(0,0,0)
            s.font.bold=name in {'Title','Heading 1','Heading 2','Heading 3'}
            s.font.italic=False
            f=s.paragraph_format
            f.line_spacing=1.1
            f.space_before=Pt(10 if name.startswith('Heading') else 0)
            f.space_after=Pt(6)
            f.widow_control=True
            for node in s.element.xpath('./w:rPr/w:rFonts'):
                for k in list(node.attrib):
                    if 'theme' in k.lower():node.attrib.pop(k)
            for b in s.element.xpath('./w:pPr/w:pBdr'):
                b.getparent().remove(b)
        p=section.footer.paragraphs[0]
        p.alignment=A.CENTER
        el('fldSimple',p._p,instr='PAGE')
        p=d.add_paragraph(title,'Title')
        p.paragraph_format.keep_with_next=True
        if subtitle:
            s=d.add_paragraph()
            s.add_run(subtitle).italic=True
            s.paragraph_format.keep_with_next=True
        self.notes=[]

    def h(self,heading,level=1):
        p=self.doc.add_heading(heading,level)
        p.paragraph_format.keep_with_next=True
        return p

    def para(self,text,note=None):
        p=self.doc.add_paragraph(str(text))
        if note:
            self.notes.append(str(note))
            r=p.add_run()
            r.font.superscript=True
            el('footnoteReference',r._r,id=len(self.notes))
        return p

    def table(self,headers,rows,widths):
        assert len(widths)==len(headers) and sum(widths)<6.52,(widths,headers)
        t=self.doc.add_table(rows=0,cols=len(headers))
        t.autofit=False
        for col,w in zip(t.columns,widths):col.width=Inches(w)
        borders=el('tblBorders',t._tbl.tblPr)
        for side in ('top','bottom','left','right','insideH','insideV'):
            el(side,borders,val='single',sz=4,color='D9D9D9')
        for n,values in enumerate([list(headers),*list(rows)]):
            assert len(values)==len(widths)
            row=t.add_row()
            props=row._tr.get_or_add_trPr()
            el('cantSplit',props)
            if not n:el('tblHeader',props)
            for j,(cell,v,w) in enumerate(zip(row.cells,values,widths)):
                cell.width=Inches(w)
                pr=cell._tc.get_or_add_tcPr()
                if not n or n%2==0:el('shd',pr,fill='E6EBEF' if not n else 'F6F8FA')
                pad=el('tcMar',pr)
                for side in ('top','bottom','left','right'):el(side,pad,w=65,type='dxa')
                p=cell.paragraphs[0]
                p.paragraph_format.space_after=Pt(0)
                p.paragraph_format.line_spacing=1.03
                p.paragraph_format.keep_with_next=not n
                v=str(v)
                if j>0 and (re.match(r'^[-−+<(\d.]',v) or (not n and w<1.25)):p.alignment=A.RIGHT
                r=p.add_run(v)
                r.bold=not n
                r.font.size=Pt(10.5)
        return t

    def figure(self,path,caption,width=6.1):
        p=self.doc.add_paragraph()
        p.alignment=A.CENTER
        p.paragraph_format.keep_with_next=True
        p.add_run().add_picture(str(path),width=Inches(width))
        self.doc.add_paragraph(caption,'Caption')

    def page(self):
        self.doc.add_page_break()

    def save(self,target):
        if self.notes:
            part=self.doc.part
            body=xml('w:footnotes')
            notes=Part(PackURI('/word/footnotes.xml'),CT.WML_FOOTNOTES,b'',part.package)
            part.relate_to(notes,RT.FOOTNOTES)
            for k,typ in [(-1,'separator'),(0,'continuationSeparator')]:
                f=el('footnote',body,id=k,type=typ)
                el(typ,el('r',el('p',f)))
            for n,content in enumerate(self.notes,1):
                par=el('p',el('footnote',body,id=n))
                prop=el('pPr',par)
                el('spacing',prop,after=45,line=220,lineRule='auto')
                ref=el('r',par)
                el('vertAlign',el('rPr',ref),val='superscript')
                el('footnoteRef',ref)
                for piece in re.split(r'(https?://[^\s]+)',' '+content):
                    if not piece:continue
                    parent=par
                    if piece.startswith('http'):
                        url=piece.rstrip('.,;')
                        parent=el('hyperlink',par)
                        parent.set(qn('r:id'),notes.relate_to(url,RT.HYPERLINK,is_external=True))
                    r=el('r',parent)
                    props=el('rPr',r)
                    el('rFonts',props,ascii='Times New Roman',hAnsi='Times New Roman')
                    el('sz',props,val=20)
                    t=el('t',r)
                    t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
                    t.text=piece
            notes._blob=etree.tostring(body,xml_declaration=True,encoding='UTF-8',standalone=True)
        Path(target).parent.mkdir(exist_ok=True,parents=True)
        self.doc.save(str(target))
