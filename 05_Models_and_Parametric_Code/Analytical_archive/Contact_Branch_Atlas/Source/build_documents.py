"""Build editable-equation Word sections using the inherited manuscript style."""
import sys,re,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'work/submission_20260916/deps'))
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree
from latex2mathml.converter import convert
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
XSL=etree.XSLT(etree.parse('C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL'))

def omml(latex):
    node=XSL(etree.fromstring(convert(latex).encode())).getroot()
    # Repair matrix delimiters into scalable native Word delimiters.
    for mat in list(node.xpath('.//*[local-name()="m" or local-name()="eqArr"]')):
        before,after=mat.getprevious(),mat.getnext()
        if before is None or after is None:continue
        bt,at=before.find(qn('m:t')),after.find(qn('m:t'))
        if bt is None or at is None or not (bt.text or '').endswith('[') or not (at.text or '').startswith(']'):continue
        parent=mat.getparent();ix=parent.index(mat);bt.text=bt.text[:-1];at.text=at.text[1:]
        wrap=OxmlElement('m:d');pr=OxmlElement('m:dPr')
        for key,val in [('begChr','['),('endChr',']'),('grow','1')]:
            el=OxmlElement('m:'+key);el.set(qn('m:val'),val);pr.append(el)
        wrap.append(pr);body=OxmlElement('m:e');parent.remove(mat);body.append(mat);wrap.append(body);parent.insert(ix,wrap)
        if not bt.text:parent.remove(before)
        if not at.text:parent.remove(after)
    return node

def build(source,target):
    doc=Document(ROOT/'Inputs/Format_Reference.docx')
    for el in list(doc._element.body):
        if el.tag!=qn('w:sectPr'):doc._element.body.remove(el)
    for name,size in [('Normal',11),('Title',15),('Heading 1',12),('Caption',9.5)]:
        st=doc.styles[name];st.font.name='Candara';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
        st.paragraph_format.space_after=Pt(6);st.paragraph_format.line_spacing=1.02
    doc.styles['Title'].paragraph_format.space_after=Pt(10)
    for sec in doc.sections:
        for hf in [sec.header,sec.footer]:
            for p in hf.paragraphs:p.clear()
        p=sec.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)
    blocks=(ROOT/'Source'/source).read_text(encoding='utf8').split('\n\n')
    equations=0;figures=0
    for raw in blocks:
        s=raw.strip()
        if not s:continue
        if s=='<!-- PAGE -->':doc.add_page_break();continue
        if s.startswith('# '):doc.add_paragraph(s[2:],'Title');continue
        if s.startswith('## '):doc.add_paragraph(s[3:],'Heading 1');continue
        if s.startswith('$$'):
            latex=s[2:-2].strip();label=re.search(r'\\tag\{([^}]+)\}',latex)
            if label:latex=latex[:label.start()].strip()
            p=doc.add_paragraph();p.paragraph_format.keep_together=True;p.paragraph_format.space_after=Pt(8)
            node=omml(latex);p._p.append(node)
            if label:p.add_run('   ('+label.group(1)+')').font.size=Pt(10)
            equations+=1;continue
        if s.startswith('!['):
            match=re.match(r'!\[([^]]+)\]\(([^)]+)\)',s);name,path=match.groups();img=(ROOT/'Source'/path).resolve()
            with Image.open(img) as im:ratio=im.height/im.width
            width=min(5.70,6.8/ratio)
            p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(4)
            p.add_run().add_picture(str(img),width=Inches(width))
            for dp in p._p.xpath('.//wp:docPr'):dp.set('descr',name.replace('_',' '))
            figures+=1;continue
        p=doc.add_paragraph(s,'Caption' if s.startswith('Figure ') else None)
        if s.startswith('Figure '):p.paragraph_format.keep_together=True
    doc.core_properties.title=blocks[0].lstrip('# ').strip();doc.core_properties.subject='Geometry matched clamped RR and RL bifurcation comparison'
    doc.save(ROOT/target)
    return dict(path=target,equations=equations,figures=figures,body_words=len(' '.join(p.text for p in doc.paragraphs).split()))

if __name__=='__main__':
    print(json.dumps([build('Main_Section.md','CC_RR_RL_Main_Section.docx'),build('SI_Section.md','CC_RR_RL_Supplementary_Section.docx')],indent=2))
