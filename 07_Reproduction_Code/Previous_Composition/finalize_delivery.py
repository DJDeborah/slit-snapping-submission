from pathlib import Path
import os,sys,json,hashlib,shutil,re,io,html,zipfile
sys.stdout.reconfigure(encoding='utf-8');sys.dont_write_bytecode=True
O=Path(r'F:\CodexOutputs\Complete_Main_Color_Notation_20261129')
P=Path(r'F:\CodexOutputs\日常小问题\Sequential_Snapping_Submission_20261129')
from PIL import Image,ImageDraw,ImageFont
import fitz,numpy as np,pandas as pd
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph,SimpleDocTemplate,Spacer,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
for name,file in [('Arial','arial.ttf'),('ArialB','arialbd.ttf'),('ArialI','ariali.ttf'),('ArialBI','arialbi.ttf')]:pdfmetrics.registerFont(TTFont(name,'C:/Windows/Fonts/'+file))
pdfmetrics.registerFontFamily('Arial',normal='Arial',bold='ArialB',italic='ArialI',boldItalic='ArialBI')
STYLE=ParagraphStyle('caption',fontName='Arial',fontSize=11.1,leading=15.3,textColor=HexColor('#203140'),spaceAfter=12)
CAP={
1:'''<b>Figure 1. Sequential actuation and readout.</b> (a) Proposed slit layer in a robotic fingertip. Axial shortening <i>U</i> produces the compressive reaction <i>P</i> and moves the marked region transversely. (b) Four configurations as <i>U</i> increases. (c) Gold segments represent decreasing mean force in three successive loading stages, labelled I-III; dotted guides delimit the averaging windows. (d) The tracked region advances past a sensor and then returns. Roman numerals identify configurations, independently of the slit-site labels S1, S2, etc. (e) The force sketch shows two branches separated at a jump; crossing the displacement threshold and returning gives the proposed OFF-ON-OFF readout. The two OFF readings correspond to distinct configurations on the same side of the sensor threshold. An accompanying force measurement could distinguish them if their measured force ranges separate. These drawings are conceptual illustrations, not a demonstrated robotic device or measured sensor response.''',
2:'''<b>Figure 2. Equilibrium branches and transverse return.</b> (a) RR has two right-facing slits; RL has a right-facing lower slit and a left-facing upper slit. Both models have a 120-mm grip span, a 110-mm core and 8-mm terminal necks. (b) S, C and R identify each lip's root, carrier attachment and mouth, respectively; superscripts + and - identify upper and lower lips. The mouth separation is <i>a</i><sub>i</sub>. (c) Hatted angles denote the absolute span, carrier and lip orientations in the drawing; the corresponding unhatted variables in the derivation denote rotation increments. (d,e) RR and RL equilibria in mean-mouth displacement <i>x</i><sub>i</sub>, the mean transverse displacement of the same two mouth material points. Teal and magenta denote lower and upper mouths; gold underlays the selected path. Solid, dashed and grey dotted curves identify stable, unstable and excluded branches; small open circles are FEM samples. E1 marks lower release in RR. In RL, E2 marks lower release, F the fold and E3 upper release. At E3 the selected equal-input endpoints give a lower-mouth return of 3.356 mm while its dimensionless excess aperture increases by 0.193 (Figures S1 and S3). (f,g) Representative sections at <i>U</i> = 20 mm, keyed to the vertical guides. C/O denotes closed/open contacts, lower slit first. Circles, triangles, crosses and stars denote stable, unstable, excluded and selected states. L2 requires tension at a closed contact. R1-R4 and L1-L4 here label fixed-input equilibria; the similarly named labels in Figure 5 instead identify states along selected paths.''',
3:'''<b>Figure 3. Exchanging the end connections.</b> (a-d) RR-TrBc, RR-TcBr, RL-TrBc and RL-TcBr specimens at <i>U</i>/<i>D</i><sub>0</sub> = 0, 0.11 and 0.30. Rings mark the lower and upper roots in the reference photographs; <i>D</i><sub>0</sub> is their initial separation. The profiles below each row show the bottom and top end connections at a common scale. TrBc places the 3-mm rectangular neck at the top and the 36-mm crossbar at the bottom; TcBr exchanges them. (e-h) Signed transverse slit-head displacements <i>h</i><sub>i</sub>/<i>D</i><sub>0</sub> in the corresponding specimens. Teal and magenta denote the lower and upper heads. Circles, solid lines and dashed lines show experiment, beam model and explicit FEM. These tracked head coordinates differ from the mean-mouth coordinates <i>x</i><sub>i</sub> in Figure 2. The lower slit opens first in all four specimens. In RR-TrBc, opening transfers to the upper slit at <i>U</i>/<i>D</i><sub>0</sub> = 0.114-0.118 experimentally (shaded band), compared with approximately 0.192 in the model (dotted line). RR-TcBr and RL-TrBc retain lower-only opening; RL-TcBr develops opening at both slits.''',
4:'''<b>Figure 4. Terminal neck widths and slit opening.</b> (a,b) Opening sequences for 289 RR and 289 RL geometries as upper and lower terminal widths <i>w</i><sub>T</sub> and <i>w</i><sub>B</sub> vary from 2 to 10 mm. Each model is followed to <i>U</i> = 24.2 mm. Visible opening is classified by excess aperture <i>A</i><sub>i</sub> = (<i>a</i><sub>i</sub> - <i>a</i><sub>i</sub><super>0</super>)/<i>d</i><sub>i</sub><super>0</super> reaching 0.05, where <i>d</i><sub>i</sub><super>0</super> is the reference slit depth. Circles mark FEM cases, diamonds the moment-rate samples and stars the 8/8-mm reference. Each family retains its own calibration. (c) Reference FEM sections with mouth sites and both neck widths marked. (d) Upper contact-moment rate d(<i>p</i><sub>2</sub>/<i>E</i><sub>*</sub>)/d<i>U</i> at <i>U</i> = 6 mm with the lower slit open. Here <i>p</i><sub>2</sub> is the physical angle-conjugate contact moment, <i>E</i><sub>*</sub> is the model energy scale and radians are dimensionless. The rate therefore has units mm<super>-1</super>; the axis multiplier ×10<super>-4</super> applies to its tick values. Grey, teal and magenta denote the direct, lower-opening-induced and total contributions. At <i>w</i><sub>B</sub> = 8 mm, increasing <i>w</i><sub>T</sub> from 3 to 5 mm reverses the total rate in each family. A zero rate is distinct from release, which occurs when the contact moment reaches zero. (e,f) At the circled designs, model and FEM both show transfer to the upper slit in RR and sustained lower opening in RL, with differing aperture magnitudes. The horizontal dotted line marks the aperture threshold; dotted connectors join finite-event model endpoints (Figures S5, S7 and S8).''',
5:'''<b>Figure 5. Force drop, transverse return and load between transitions.</b> (a) Three selected RR and RL camera states with short black slit-site guides, preserving the original image background. Numbers retain the corresponding source-sequence identities; values below photographs are image-derived shortening <i>U</i><sub>img</sub> in mm. These video specimens and the models in b-g are separate cohorts. (b-d) RR model reaction versus imposed shortening, normalized stored energy and lower/upper mean-mouth displacement. (e-g) Corresponding RL projections. The force ordinate is <i>P</i>/<i>E</i><sub>*</sub> in mm<super>-1</super>, and the energy abscissa is Π/<i>E</i><sub>*</sub>; <i>E</i><sub>*</sub> is an energy scale, not Young's modulus. Multipliers ×10<super>-4</super> and ×10<super>-3</super> are placed beside the applicable axes. Teal/solid and magenta/dashed identify lower and upper mouths. R1-R4 and L1-L4 identify states on these paths. In RL, L1 precedes lower release, L2 follows the fold, and L3/L4 bracket upper release. Dotted connectors join event endpoints. <i>D</i><sub>2</sub> = <i>P</i><sub>2</sub><super>-</super> - <i>P</i><sub>2</sub><super>+</super> is the fold loss and <i>C</i><sub>2</sub> = <i>P</i><sub>3</sub><super>-</super> - <i>P</i><sub>2</sub><super>+</super> is the recovery before upper release. (h,i) RL force and nominal lower-neck stress for <i>w</i><sub>B</sub> = 5, 8 and 10 mm, coloured gold, teal and magenta, with <i>w</i><sub>T</sub> = <i>W</i> = 10 mm and grip span <i>H</i> = 120 mm. The common reference scale is <i>P</i><sub>0</sub>/<i>E</i><sub>*</sub> = 3.0881271647 × 10<super>-4</super> mm<super>-1</super>. The dimensionless nominal stress is σ̂ = [<i>P</i>/(<i>b w</i><sub>B</sub>)]/[<i>P</i><sub>0</sub>/(<i>b W</i>)] = (<i>P</i>/<i>P</i><sub>0</sub>)(<i>W</i>/<i>w</i><sub>B</sub>), with depth <i>b</i> cancelling.<br/><br/>(j-l), (m-o) and (p-r) show specimens 2, 3 and 5, whose opening orders are S4 → S5 → S1, S4 → S1 and S2 → S1 → S5. Each triplet contains the selected camera sequence, the complete measured force record against jaw travel <i>U</i><sub>jaw</sub>, and force against the registered ink-marker displacement. Local numbers identify the same paired frames in all three projections. Reference frames marked Ref. precede the paired machine record and are not assigned a force point. Open and filled markers indicate before/after observations; black short lines identify slits only. The same specimen colour is used for headers, state numbers and force-marker data. The tracked coordinates are <i>x</i><sub>M2</sub> for specimens 2 and 3 and <i>x</i><sub>M3</sub> for specimen 5, measured relative to the first frame with fixture-drift correction. They are distinct from model mean-mouth coordinates <i>x</i><sub>i</sub>. Shading and dashed arrows span sampled intervals; the arrows do not reconstruct the transient or represent equal-input equilibrium jumps. Horizontal bars are conservative image-picking bounds, not replicate confidence intervals. In specimen 3, states 4-5 at <i>U</i><sub>jaw</sub> = 12.767-12.906 mm span a force decrease from 0.803 to 0.602 N and a marker return from -8.226 to +6.382 mm over 0.833 s. Gold segments in q show specimen 5's displacement-weighted mean forces, 0.611, 0.308 and 0.209 N over the registered intervals 4.390-5.783, 6.217-10.282 and 10.706-14.794 mm; these are stage averages, not event losses.<br/><br/>(s,t) Complete force records of the single-event controls, specimens 1 and 4, each opening at S3. (u) Overlay of all five complete force records. (v) All five sparse marker-displacement records with image-picking and registration bounds; the tracked marker index follows the source registration for each specimen. Colours identify specimens 1-5 consistently: teal, orange, magenta, green and purple. (w,x) Overhang and cascade photographs provide visual analogies. One silicone specimen was measured per layout. Figure S11 provides the upper-neck loss/recovery series; Figure S12 retains registration and independent spacing controls.''',
6:'''<b>Figure 6. Assembly symmetry and measured state-force correspondence.</b> (a) Ordered lower and upper units with placements <i>e</i>, <i>r</i><sub>2</sub>, <i>m</i><sub>v</sub> and <i>m</i><sub>h</sub>, denoting identity, half-turn, vertical reflection and horizontal reflection. (b) The sixteen ordered placements form six colour-coded classes for equivalent ends; fixing unequal ends gives eight classes (Section S9). Rows specify the lower unit and columns the upper unit. (c) Numerical force histories of the six classes. Over 0-15 mm, the largest within-class RMS scatter is 0.577% of the mean observed class peak; class A has incomplete numerical coverage. These numerical forces form a separate cohort from the experimental normalized records below. (d) Complete opening records and terminal silhouettes for all sixteen placements, retained in Main. EXP labels six measured representatives and TX the ten symmetry transfers. The operation <i>k</i> maps each measured history to the displayed placement at the same source jaw travel. Four coloured site rows follow S1-S4 from bottom to top; solid and dashed intervals retain the source rapid/passive opening labels.<br/><br/>(e-g), (h-j), (k-m), (n-p), (q-s) and (t-v) show five early recorded frames and force-motion correspondence for measured classes A-F, respectively. Each triplet contains the slit-only photographic sequence, the force versus jaw travel <i>U</i><sub>jaw</sub>, and force versus the named slit-head coordinate <i>h</i><sub>i</sub>/<i>D</i><sub>0</sub>. The displayed observers are S3, S1, S4, S2, S3 and S2, respectively. <i>h</i><sub>i</sub> is the signed transverse displacement of the same tracked head relative to the initial frame, and <i>D</i><sub>0</sub> is the source-registered initial root separation. It is not the model mean-mouth coordinate. Numbers are local to each triplet and identify the same recorded frames in the photographs and both plots. Black short guides identify slit sites; they do not quantify aperture or contact. Force-curve colours follow class identity, matching b,c; motion-curve colours follow site identity, matching d. The experimental force is normalized by each complete record's maximum <i>P</i><sub>max</sub>, using the same denominator as Figure S13. This dimensionless normalization does not certify the archived absolute force units. Early frames satisfy <i>U</i><sub>jaw</sub> ≤ 5.01 mm. Upper-pair reconfiguration in A and lower-pair reconfiguration in D remain distinct from progressive opening in B, C and E and whole-strip bending in F; paired site order is unresolved at 30 frames/s. One measured representative supports each class. Figure S13 provides the full force and four-head histories and source image intervals; Figures S14 and S15 provide the numerical symmetry and interface checks.'''
}

def plain(t):
 t=t.replace('<br/><br/>','\n\n');t=re.sub(r'<sub>(.*?)</sub>',lambda m:'_'+m.group(1),t);t=re.sub(r'<super>(.*?)</super>',lambda m:'^'+m.group(1),t);return html.unescape(re.sub('<[^>]+>','',t))

def captions():
 (O/'Main_Captions.txt').write_text('\n\n'.join(plain(CAP[n]) for n in range(1,7)),encoding='utf-8')
 (O/'Main_Captions.html').write_text('<!doctype html><meta charset="utf-8"><style>body{max-width:980px;margin:35px auto;font:16px/1.6 Arial;color:#203140}p{margin:2em 0}</style>'+''.join('<p>'+CAP[n]+'</p>' for n in range(1,7)),encoding='utf-8')
 doc=SimpleDocTemplate(str(O/'Main_Captions.pdf'),pagesize=(612,792),rightMargin=44,leftMargin=44,topMargin=38,bottomMargin=38)
 story=[]
 for n in range(1,7):
  if n>1:story.append(PageBreak())
  story.extend([Paragraph(part,STYLE) for part in CAP[n].split('<br/><br/>')])
 doc.build(story)

def books():
 m=json.loads((O/'Data/build_manifest.json').read_text('utf-8'));out=fitz.open();toc=[];pages=[]
 for n in range(1,7):
  parts=m['pages'][str(n)];toc.append([1,'Figure '+str(n),len(out)+1])
  for k,rel in enumerate(parts):
   src=fitz.open(O/rel);art=src[0];w=900;aw=840;ah=aw*art.rect.height/art.rect.width;last=k==len(parts)-1
   paras=[Paragraph(t,STYLE) for t in CAP[n].split('<br/><br/>')] if last else []
   heights=[p.wrap(840,10000)[1] for p in paras];ch=sum(heights)+14*len(heights);h=ah+72+(ch+18 if last else 0)
   buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(w,h));c.setFont('ArialB',16);c.setFillColor(HexColor('#203140'));c.drawString(30,h-26,'Main Figure '+str(n)+(f'  |  continued {k+1}/{len(parts)}' if len(parts)>1 else ''))
   c.setFont('Arial',9.5);c.setFillColor(HexColor('#6e7e88'));c.drawRightString(w-30,h-24,'Complete Main figures | 29 November 2026')
   y=h-48-ah-17
   for p,ph in zip(paras,heights):p.drawOn(c,30,y-ph);y-=ph+14
   c.setFont('Arial',9);c.drawRightString(w-30,15,str(len(out)+1));c.save();buf.seek(0)
   layer=fitz.open(stream=buf.read(),filetype='pdf');pg=out.new_page(width=w,height=h);pg.show_pdf_page(pg.rect,layer,0);pg.show_pdf_page(fitz.Rect(30,44,870,44+ah),src,0);src.close();layer.close();pages.append({'page':len(out),'figure':n,'part':k+1,'caption':last,'height_pt':h})
 out.set_toc(toc);out.save(O/'Complete_Main_Figures_1-6_with_Captions.pdf',garbage=4,deflate=True);out.close();(O/'Data/book_pages.json').write_text(json.dumps(pages,indent=2))

MAP5={'a':'a','b':'b','c':'c','d':'d','e':'e','f':'f','g':'g','h':'h','i':'i','j':'j,m,p','k':'s','l':'k','m':'n','n':'t','o':'q','p':'u','q':'v','r':'m,o','s':'w','t':'x'}
def register():
 rows=[{'original_figure':5,'original_panel':a,'new_main_figure':5,'new_panel':b,'action':'new closer registered event frames replace old photograph(s)' if a in ['a','j','r'] else 'scientific channel retained in Main'} for a,b in MAP5.items()]
 rows +=[{'original_figure':6,'original_panel':a,'new_main_figure':6,'new_panel':a,'action':'retained in Main'} for a in 'abcd']
 pd.DataFrame(rows).to_csv(O/'Data/Panel_Preservation_Map.csv',index=False)
 notes='''# Main / SI 归属与修改说明

本交付是完整 Main Figures 1-6，不是 SI。Figure 5 和 Figure 6 各提供一张完整大图，以及 PDF 中的三张连续页；连续页属于同一个 Main Figure，子图编号连续。其余四张完整保留。旧交付文件不改动。

## Main 的保留与替换

- Main 5a-i：两缝图像、六幅模型投影、宽度归一化力/应力均保留。
- Main 5j-r：保留已认可的 specimen 2/3/5 slit 黑线序列与逐帧对应。力-行程列改为完整记录；选中帧及事件区间仍明确标出。黑线只标 slit，曲线与编号恢复 specimen 颜色。
- Main 5s,t,u,v,w,x：分别是 specimen 1、4 完整力记录，全部五组力曲线叠加，全部 sparse marker 数据，以及 Overhang、Cascade 类比图。
- Main 6a-d：原 unit 操作、六分类矩阵、数值力曲线、完整 16-placement EXP/TX 矩阵均保留，未移入 SI。
- Main 6e-v：六类早期实验 frame/force/head 对应；类颜色用于 force，site 颜色用于 head，分别与 6b,c 和 6d 对应。
- 旧 5j,r 的旧照片由相同科学功能的更紧邻事件帧替换；旧图与照片仍保存在原包内。

## 旧版 SI continuation 的处理

不要再将 Snapback_Slit_Black_MainSI_20261129 中的 S12 Full Records、S13 Placement Map 或六类重复 early-frame plates 插入 SI：它们的 Main 内容已在此恢复。旧文件保留，仅作为历史版本。

当前 submission 包的 SI 保留以下独立用途：

- S11：上颈宽度改变力恢复的参数系列；与 Main 5e 的参考状态交叉引用。
- S12：图像配准/误差定义和独立 spacing controls。S12 A(a) 的五组 marker-vs-travel 与新 Main 5v 是同一组观测，排稿时删除该重复画面，保留对 Main 5v 的引用。A(b) 的全部 sparse force-marker 记录、B 的独立 continuum spacing controls 可保留；新的 5l,o,r 使用更紧邻事件的观测，不应将其误写为旧 sparse 数据。
- S13：完整实验行程、全部四个 head 轨迹及来源时间窗；Main 6e-v 仅给 0-5.01 mm 的早期 correspondence。二者归一化均使用完整记录的峰值。S13 不重复 Main 6d 的完整 16-placement 图，也不重复 Main 的早期照片。

此次交付更新 Main 图与图注，并提供以上 SI 去重落位指令；没有覆盖原 Manuscript.docx 或 Supporting_Information.docx。若在原稿中排入新图，按 Data/Panel_Preservation_Map.csv 更新正文引用；尤其旧 5q→5v、5r→5m,o、5s,t→5w,x。

## Notation 核查

- P：压缩取正的轴向反力；F 不再作为新增力曲线的符号。
- 模型 P/E_* 的单位为 mm^-1，能量 Π/E_* 无量纲；×10^-4 / ×10^-3 放在对应坐标轴旁，作用于 tick 值。
- 4d：d(p_2/E_*)/dU (mm^-1)，其中 p_2 为物理接触力矩，弧度按无量纲处理。没有改变存档数值，只修正尺度声明。
- U：模型规定缩短；U_jaw：实验机器行程；U_img：图像导出的缩短。descriptive subscripts 用正体。
- x_i：两个固定 mouth 点的平均横向位移；h_i：指定 slit head 位移；x_Mi：ink marker 位移，三者不互换。
- Figure 1 用 I-III 指阶段/状态，避免与 slit site S1-S5 混用；示意反力统一为 P。
- P_0 为宽度系列共同尺度，而 P_max 为每个完整实验记录的峰值；不是每个早期窗口重新归一化。
- σ̂ = (P/P_0)(W/w_B)，H=120 mm，W=w_T=10 mm；P_0/E_*=3.0881271647e-4 mm^-1。
- Figure 2 的角度帽号表示图示绝对方向，推导中的无帽变量为旋转增量；这些帽号不是数量级标记。

颜色按原绘图代码恢复；对应关系在每张图中局部定义，不能把 specimen、class 与 site 的颜色角色互相替代。
'''
 (O/'Main_SI_Placement_and_Notation.md').write_text(notes,encoding='utf-8')
 shutil.copy2(Path(r'F:\CodexOutputs\Step_Shape_Negative_Stiffness_20261124\Revision_20261127\Evidence\response_registration.json'),O/'Data/width_normalization.json')
 (O/'Data/captions_markup.json').write_text(json.dumps(CAP,ensure_ascii=False,indent=2),encoding='utf-8')

def audit():
 def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
 ev=[]
 for i in range(1,7):ev.append({'id':f'E{i}','path':f'Data/Source_Figure_{i}.pdf','sha256':sha(O/f'Data/Source_Figure_{i}.pdf'),'role':'proposal' if i==1 else 'experiment' if i in [3,6] else 'theory'})
 for j,(p,r) in enumerate([('event_correspondence.csv','experiment'),('all_frame_force_correspondence.csv','experiment'),('selected_paths_prepared.csv','theory'),('model_metadata.json','theory'),('width_normalization.json','theory'),('Panel_Preservation_Map.csv','numerical-verification'),('specimen5_means_recomputed.csv','experiment')],7):ev.append({'id':f'E{j}','path':'Data/'+p,'sha256':sha(O/'Data'/p),'role':r})
 claims=[{'id':'C1','text':'The application/sensor panels remain conceptual proposals.','status':'proposed','evidence_ids':['E1']},{'id':'C2','text':'Specimen 3 registered states 4-5 combine a force decrease and a marker crossing over a finite measured interval.','status':'supported','evidence_ids':['E7','E8']},{'id':'C3','text':'Model force divided by energy has inverse-length units; no archived force data were recalibrated.','status':'supported','evidence_ids':['E9','E10','E11']},{'id':'C4','text':'All original Main scientific channels remain Main; closer event frames replace earlier photos.','status':'supported','evidence_ids':['E5','E6','E12']},{'id':'C5','text':'Stage mean forces remain 0.611, 0.308 and 0.209 N.','status':'supported','evidence_ids':['E13']}]
 figs=[{'id':f'F{i}','caption':plain(CAP[i]),'evidence_ids':[f'E{i}']+(['E7','E8','E9','E10','E11','E13'] if i==5 else ['E8','E12'] if i==6 else [])} for i in range(1,7)]
 mp={'claims':claims,'figures':figs,'evidence':ev,'required_assets':[x['id'] for x in claims+figs]};(O/'manuscript-map.json').write_text(json.dumps(mp,ensure_ascii=False,indent=2),encoding='utf-8')
 draft='\n\n'.join('[claim:'+x['id']+'] '+x['text'] for x in claims)+'\n\n'+'\n\n'.join('[figure:F'+str(i)+'] '+plain(CAP[i]) for i in range(1,7));(O/'_tmp/annotated-captions.md').write_text(draft,encoding='utf-8')

def qa_thumbs():
 for p in (O/'Panels').glob('*.pdf'):
  d=fitz.open(p);pg=d[0];pix=pg.get_pixmap(matrix=fitz.Matrix(1500/pg.rect.width,1500/pg.rect.width),alpha=False);pix.save(O/'_tmp/qa'/f'{p.stem}.png');d.close()
 for n in range(1,7):
  p=O/f'Figures/Figure_{n}_preview.png';im=Image.open(p);im.thumbnail((600,900));im.save(O/f'_tmp/qa/figure{n}_small.png')
 cells=[]
 for n in range(1,7):
  im=Image.open(O/f'_tmp/qa/figure{n}_small.png').convert('RGB');cell=Image.new('RGB',(630,945),'white');cell.paste(im,((630-im.width)//2,38));ImageDraw.Draw(cell).text((15,8),'Main Figure '+str(n),font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',22),fill='#203140');cells.append(cell)
 out=Image.new('RGB',(1890,1890),'#dce3e6')
 for i,im in enumerate(cells):out.paste(im,((i%3)*630,(i//3)*945))
 out.save(O/'All_Main_Figures_Overview.jpg',quality=93)

def index_bundle():
 st='<style>body{font:16px/1.6 Arial;color:#203140;max-width:1400px;margin:35px auto}img{width:100%;background:white}figure{margin:35px 0;border-top:1px solid #ccd6dc;padding-top:20px}figcaption{max-width:1100px}a{color:#087984}</style>'
 s='<!doctype html><meta charset="utf-8">'+st+'<h1>Complete Main Figures 1-6</h1><p>Colour correspondence restored; slit guides remain black. Figures 5 and 6 retain all Main panels.</p><p><a href="Complete_Main_Figures_1-6_with_Captions.pdf">Complete Main PDF with captions</a> · <a href="Main_Captions.html">Editable captions</a> · <a href="Main_SI_Placement_and_Notation.md">Main/SI placement and notation</a></p>'
 for n in range(1,7):s+=f'<figure><h2>Figure {n}</h2><a href="Figures/Figure_{n}.png"><img src="Figures/Figure_{n}_preview.png"></a><p><a href="Figures/Figure_{n}.png">Full-resolution image</a> · <a href="Figures/Figure_{n}.pdf">Vector PDF</a></p><figcaption>{CAP[n]}</figcaption></figure>'
 (O/'index.html').write_text(s,encoding='utf-8')
 with zipfile.ZipFile(O/'Complete_Main_Figures_and_Captions.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for folder in ['Figures','Panels','Code','Data']:
   for p in (O/folder).glob('*'):
    if p.is_file() and not (folder=='Data' and p.name.startswith('Source_')):z.write(p,p.relative_to(O))
  for p in O.iterdir():
   if p.is_file() and p.suffix not in ['.zip']:z.write(p,p.name)
 print('BOOK, CAPTIONS, REGISTER, AND ZIP READY',flush=True)

if __name__=='__main__':
 mode=sys.argv[1] if len(sys.argv)>1 else 'all'
 if mode in ['all','book']:register();captions();books();audit()
 if mode in ['all','qa']:qa_thumbs()
 if mode in ['all','bundle']:index_bundle()


