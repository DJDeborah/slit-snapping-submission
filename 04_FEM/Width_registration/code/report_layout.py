"""Standalone shared PDF / Markdown layout; no dependency on an earlier report."""
from pathlib import Path
import html
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

OUT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025\low_damping_rr_rl_20260906')
PDF=OUT/'output'/'pdf';PDF.mkdir(parents=True,exist_ok=True)
TMP=OUT/'tmp'/'pdfs';TMP.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('STSong-Light',r'C:\Windows\Fonts\msyh.ttc',subfontIndex=0))
WIDTH=499
styles={
 'title':ParagraphStyle('title',fontName='STSong-Light',fontSize=20,leading=26,textColor=colors.HexColor('#173a59'),spaceAfter=14,wordWrap='CJK'),
 'h':ParagraphStyle('h',fontName='STSong-Light',fontSize=12.3,leading=17,textColor=colors.HexColor('#173a59'),spaceBefore=8,spaceAfter=6,wordWrap='CJK'),
 'p':ParagraphStyle('p',fontName='STSong-Light',fontSize=10,leading=15.5,spaceAfter=8,wordWrap='CJK'),
 'small':ParagraphStyle('small',fontName='STSong-Light',fontSize=8.3,leading=12,spaceAfter=6,wordWrap='CJK'),
 'cell':ParagraphStyle('cell',fontName='STSong-Light',fontSize=8.1,leading=11,wordWrap='CJK'),
}
def esc(s):return html.escape(str(s)).replace('\n','<br/>')
class Book:
 def __init__(self,name):self.name=name;self.story=[];self.md=[]
 def page(self,title):
    if self.story:self.story.append(PageBreak())
    self.story.append(Paragraph(esc(title),styles['title']));self.md.append('\n# '+title+'\n')
 def h(self,s):self.story.append(Paragraph(esc(s),styles['h']));self.md.append('\n## '+s+'\n')
 def p(self,s,small=False):self.story.append(Paragraph(esc(s),styles['small' if small else 'p']));self.md.append(s+'\n')
 def table(self,headers,rows,widths=None):
    data=[[Paragraph(esc(x),styles['cell']) for x in row] for row in [headers]+rows]
    t=Table(data,colWidths=widths or [WIDTH/len(headers)]*len(headers),hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7eef4')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#90a4b5')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d7dde2')),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    self.story.extend([t,Spacer(1,9)]);self.md.extend(['| '+' | '.join(map(str,headers))+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows]+[''])
 def fig(self,name,caption,maxh=365):
    path=OUT/'figures'/name;w,h=ImageReader(str(path)).getSize();scale=min(WIDTH/w,maxh/h)
    self.story.extend([Image(str(path),width=w*scale,height=h*scale),Spacer(1,7),Paragraph(esc(caption),styles['small'])]);self.md.append('!['+caption+'](figures/'+name+')\n\n'+caption+'\n')
 def eq(self,label,tex):
    path=TMP/('eq_'+label.replace('.','_')+'.png')
    fig=plt.figure(figsize=(8,.65));fig.text(.02,.5,'$'+tex+'$',fontsize=14,va='center');fig.savefig(path,dpi=180,bbox_inches='tight',pad_inches=.08,facecolor='white');plt.close(fig)
    w,h=ImageReader(str(path)).getSize();scale=min((WIDTH-35)/w,45/h)
    self.story.extend([Table([[Image(str(path),width=w*scale,height=h*scale),Paragraph('('+label+')',styles['small'])]],colWidths=[WIDTH-35,35]),Spacer(1,5)]);self.md.append('$$\n'+tex+'\\tag{'+label+'}\n$$\n')
 def ref(self,n,title,url):
    self.story.append(Paragraph('['+str(n)+'] '+esc(title)+'<br/><link href="'+html.escape(url,quote=True)+'" color="#1764a0">'+esc(url)+'</link>',styles['small']));self.md.append('['+str(n)+'] ['+title+']('+url+')\n')
 def save(self):
    def footer(c,doc):
        c.setStrokeColor(colors.HexColor('#b5c4cf'));c.line(48,42,547,42);c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#526473'));c.drawString(48,29,'LOW-DAMPING RR / RL CAMPAIGN  |  06 SEP 2026');c.drawRightString(547,29,str(doc.page))
    SimpleDocTemplate(str(PDF/(self.name+'.pdf')),pagesize=(595,842),leftMargin=48,rightMargin=48,topMargin=44,bottomMargin=57,title=self.name,author='Research mechanics audit').build(self.story,onFirstPage=footer,onLaterPages=footer)
    (OUT/(self.name+'.md')).write_text('\n'.join(self.md),encoding='utf-8')
