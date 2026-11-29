from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,re,json,hashlib,zipfile
sys.stdout.reconfigure(encoding='utf-8');sys.dont_write_bytecode=True
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from lxml import etree as ET
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
BASE=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Ju29b_Revision_20261129')
SOURCE=BASE/'01_SI_Ju29b_Revised.docx'
OLD=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Complete_20261129\Sequential_Snapping_Complete_SI_20261129.docx')
DER=Path(r'F:\CodexOutputs\日常小问题\Sequential_Snapping_Submission_20261129\03_Derivation\Full_derivation.docx')
figs=json.loads((O/'Evidence/final_manifest.json').read_text(encoding='utf-8'))
def tx(p):return ''.join(p._p.xpath('.//w:t/text()'))
def replace(p,pat,repl):
 nodes=p._p.xpath('.//w:t');s=''.join(n.text or '' for n in nodes)
 for m in reversed(list(re.finditer(pat,s))):
  value=repl(m) if callable(repl) else repl;starts=[];pos=0
  for n in nodes:starts.append(pos);pos+=len(n.text or '')
  a=next((i for i,z in enumerate(starts) if z+len(nodes[i].text or '')>m.start()),None)
  if a is None:continue
  b=next(i for i,z in enumerate(starts) if z+len(nodes[i].text or '')>=m.end())
  left=(nodes[a].text or '')[:m.start()-starts[a]];right=(nodes[b].text or '')[m.end()-starts[b]:]
  nodes[a].text=left+value+(right if a==b else '')
  if a!=b:
   for i in range(a+1,b):nodes[i].text=''
   nodes[b].text=right

def whole(p,s):
 assert not p._p.xpath('.//m:oMath');p.clear();p.add_run(s)
def fmt(p,size=10.5,keep=False):
 pf=p.paragraph_format;pf.first_line_indent=Pt(0);pf.left_indent=Pt(0);pf.right_indent=Pt(0);pf.line_spacing=1.03;pf.space_after=Pt(5);pf.space_before=Pt(0);pf.keep_with_next=keep;pf.keep_together=True
 for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(size);r.font.color.rgb=RGBColor(0,0,0)
 return p

def picblock(d,z,newpage=True,maxh=166):
 nodes=[]
 p=d.add_paragraph();fmt(p,10.5,True);p.paragraph_format.page_break_before=newpage;p.alignment=Align.CENTER
 w,h=z['size_mm'];width=min(164,maxh*w/h);p.add_run().add_picture(z['file'],width=Mm(width));nodes.append(p._p)
 p=d.add_paragraph();r=p.add_run(f"Figure S{z['number']}. {z['title']}. ");r.bold=True;p.add_run(z['caption']);fmt(p,10.5,True);nodes.append(p._p)
 if z['number']==4:
  # Retain the original native reference-moment expression formerly in S3.
  expr=Document(SOURCE).paragraphs
  old=next(x for x in expr if x.text.startswith('Figure S3.'))
  eq=old._p.xpath('.//m:oMath')
  if eq:p.add_run(' Reference moment: ');p._p.append(deepcopy(eq[0]));p.add_run('.')
 p=d.add_paragraph(z['context']);fmt(p,10.5);nodes.append(p._p)
 return nodes

def prune(d):
 used=set(d.element.xpath('.//@r:embed|.//@r:id|.//@r:link'))
 for rid,rel in list(d.part.rels.items()):
  if rel.reltype.endswith('/image') and rid not in used:del d.part.rels[rid]
 for e in d.settings.element.xpath('w:trackRevisions'):e.getparent().remove(e)
 if not d.settings.element.xpath('w:doNotAutoCompressPictures'):d.settings.element.append(OxmlElement('w:doNotAutoCompressPictures'))

def iterparas(d):
 yield from d.paragraphs
 for table in d.tables:
  for row in table.rows:
   for cell in row.cells:yield from cell.paragraphs

def mathsig(d):return Counter(ET.tostring(e,method='c14n',exclusive=True) for e in d.element.xpath('.//m:oMath'))
full=Document(SOURCE);base_sig=mathsig(full);ps=list(full.paragraphs)
anchor=next(p._p for p in ps if p.text=='Supporting figures');body=full.element.body;start=list(body).index(anchor)
for el in list(body)[start:]:
 if el.tag!=qn('w:sectPr'):body.remove(el)
# Remove the duplicate originals now collected in restored Figure S2.
for p in list(full.paragraphs):
 if p.text.startswith('Scheme 1.') or p.text.startswith('Scheme 2.'):
  prev=p._p.getprevious()
  if prev is not None and prev.xpath('.//w:drawing'):body.remove(prev)
  replace(p,r'^Scheme 1\.', 'Lip variables.')
  replace(p,r'^Scheme 2\.', 'Carrier variables.')
mp={1:'Figure S3',2:'Figure S4',3:'Figure S4',4:'Figure S11',5:'Main Figure 3',6:'Main Figure 4e,f',7:'Figure S12',8:'Figure S13',9:'Figure S13',10:'Figure S5',11:'Figure S5',12:'Section S6',13:'Main Figures 2 and 5',14:'Figure S10',15:'Figure S10',16:'Section S12.4',17:'Section S14.4',18:'Figure S7',19:'Section S10.3',20:'Figure S8',21:'Figure S8',22:'Figure S9',23:'Figure S16',24:'Figure S16',25:'Figure S14',26:'Figure S15',27:'Figure S15',28:'Figure S15',29:'Figure S6'}
pattern=r'\bFigures?\s+S\d+(?:[a-z](?:[–-][a-z])?)?(?:(?:\s*(?:,|and|–|-)\s*)S\d+(?:[a-z](?:[–-][a-z])?)?)*'
logs=[]
for p in list(iterparas(full)):
 before=tx(p)
 def change(m):
  nums=[int(x) for x in re.findall(r'S(\d+)',m[0])]
  if len(nums)==2 and re.search(r'S\d+\s*[–-]\s*S\d+',m[0]):nums=list(range(nums[0],nums[1]+1))
  refs=list(dict.fromkeys(mp[n] for n in nums));return ' and '.join(refs)
 replace(p,pattern,change)
 replace(p,r'Scheme 1','Figure S2');replace(p,r'Scheme 2','Figure S2')
 if before!=tx(p):logs.append({'before':before,'after':tx(p)})
# Repair paragraphs whose claims refer to retired figures or to the old order.
for p in full.paragraphs:
 t=tx(p)
 if t.startswith('Sections S1–S9 define'):whole(p,'Sections S1–S9 give the geometry, compatible kinematics, energy, unilateral contact, stability, force and symmetry derivations. Supporting figures are placed after the relevant derivation or study. Sections S10–S16 retain calibration, numerical controls and experimental registration. The separate Full Derivation file retains the extended D1–D63 chain and the one-slit benchmark. Figures S1–S16 accompany the five Main figures specified for this revision.')
 if t.startswith('Figures S5 and Section S6 retain') or 'three-slit RRR and four-slit RLLR conditional continuum' in t:
  whole(p,'Figure S5 retains the two-slit RL conditional continuum energy channel used to support Main Figure 5. The archived three-slit RRR and four-slit RLLR channels show related minimum–saddle–minimum structures but are not used to support the Main symmetry classification. In the four-slit mesh sequence the barrier changed from about 418 to 309 nJ, so it is not a converged quantitative design prediction. ')
 if 'Figure S13 retains this full sweep' in t:replace(p,r'Figure S13 retains this full sweep','Figure S13c retains the five full force paths')
 if 'Figures S1–S29' in t:replace(p,'Figures S1–S29','Figures S1–S16')
 if 'Main Figure 4a,b shows the aperture-threshold maps and Main Figure 4e,f gives selected complete paths.' in t:
  replace(p,r'Main Figure 4e,f gives selected complete paths','Main Figure 4e,f gives selected aperture comparisons')
 if t.startswith('Figure S7 retains') and 'width' in t: pass
# Make room for the restored one-slit derivation without changing equation numbering.
for p in iterparas(full):replace(p,r'\bS10\.3\b','S10.4')
# Add the exact earlier one-slit geometry and parameter-identification equations.
benchmark=Document(OLD);bp=benchmark.paragraphs
indices=list(range(267,275))+[277,280]+list(range(283,297))
bench_elements=[];bench_math=0;counter=0
for i in indices:
 el=deepcopy(bp[i]._p)
 # These are source mathematical statements, not new illustrative equations.
 if el.xpath('.//m:oMath'):
  bench_math+=len(el.xpath('.//m:oMath'))
  visible=''.join(el.xpath('.//w:t/text()'))
  if re.search(r'\([A-Z]?\d+[a-z]?\)',visible):
   counter+=1
   for nd in el.xpath('.//w:t'):
    if nd.text:nd.text=re.sub(r'\([A-Z]?\d+[a-z]?\)',f'(B{counter})',nd.text)
 bench_elements.append(el)
# The two references below are local author-year citations, preventing a false merge with the SI bibliography.
for el in bench_elements:
 for nd in el.xpath('.//w:t'):
  if not nd.text:continue
  nd.text=nd.text.replace('Durà Faulí et al. [1]','Durà Faulí et al.').replace(' [2,3]','').replace('Section S8','Section S10.1')
  nd.text=nd.text.replace('Figure S18','Figure S8').replace('Figure S19','Figure S8').replace('Figure S20','Figure S9')
  nd.text=nd.text.replace('One-slit truss energy and exact geometric derivatives','S10.3 One-slit benchmark and exact geometric derivatives').replace('Kink position, angular partition and signed pretilt','S10.3.1 Kink position and signed pretilt')
# Insert before the existing continuation evidence.
model_anchor=next(p._p for p in full.paragraphs if p.text.startswith('S10.4 '))
for el in bench_elements:model_anchor.addprevious(deepcopy(el))
# Insert each figure at the indicated scientific location, on its own page.
for z in figs:
 target=next((p._p for p in full.paragraphs if p.style.name.startswith('Heading') and p.text.startswith('S10.4 ' if z['insert_before']=='S10.3' else z['insert_before'])),None)
 if target is None:raise RuntimeError(('missing anchor',z['number'],z['insert_before']))
 for el in picblock(full,z,newpage=False,maxh=162):target.addprevious(el)
 target_p=next(p for p in full.paragraphs if p._p is target);target_p.paragraph_format.page_break_before=False
# Flow body and short figures together while keeping each caption attached.
for p in full.paragraphs:
 if not (p.text.startswith('S1.') or p.text.startswith('Part B') or p.text.startswith('Part C')):
  p.paragraph_format.page_break_before=False
 for br in list(p._p.xpath('.//w:br[@w:type="page"]')):br.getparent().remove(br)
 replace(p,r'These one-slit maps are not a substitute for the two-slit-neck-width boundary of Figure S7 and Section S10\.4\.', 'These one-slit maps complement the two-slit neck-width boundary in Main Figure 4 and the registrations in Section S11.3.')
 replace(p,r'Figure S12 gives the complete event sequences (?:in|on) both planes\.', 'Figure S12 shows the position plane at a fixed lower-neck width of 10 mm.')
 replace(p,r'Figures S1–S16 accompany the five Main figures specified for this revision\.', 'Figures S1–S16 supply geometry, kinematic definitions and supplementary tests for Main Figures 1–5.')
for table in full.tables:
 if [c.text for c in table.rows[0].cells]==['point','name','role','read by']:
  for p in table.rows[1].cells[-1].paragraphs:whole(p,'Main Figures 2–5; Figure S13 (onset sweep); Section S16 (experiments)')
 for i,row in enumerate(table.rows):
  for cell in row.cells:
   for p in cell.paragraphs:p.paragraph_format.keep_with_next=(i<len(table.rows)-1)
# Repair S5 as a native two-row matrix; all mathematical entries are retained.
vector_layout_changes=[]
for p in full.paragraphs:
 if p.text.strip()=='(S5)' and p._p.xpath('.//m:oMath'):
  node=p._p.xpath('.//m:oMath')[0]
  original=ET.tostring(node,method='c14n',exclusive=True)
  arr=node.xpath('./m:eqArr')[0]
  matrix=OxmlElement('m:m');pr=OxmlElement('m:mPr');jc=OxmlElement('m:baseJc');jc.set(qn('m:val'),'center');pr.append(jc);matrix.append(pr)
  for entry in list(arr):
   if entry.tag==qn('m:e'):
    row=OxmlElement('m:mr');row.append(deepcopy(entry));matrix.append(row)
  arr.getparent().replace(arr,matrix)
  updated=ET.tostring(node,method='c14n',exclusive=True)
  assert ''.join(ET.fromstring(original).xpath('.//m:t/text()',namespaces={'m':qn('m:t').split('}')[0][1:]}))==''.join(node.xpath('.//m:t/text()'))
  vector_layout_changes.append((original,updated))
  node.getparent().remove(node)
  wrap=OxmlElement('m:oMathPara');prop=OxmlElement('m:oMathParaPr');jc=OxmlElement('m:jc');jc.set(qn('m:val'),'center')
  prop.append(jc);wrap.append(prop);wrap.append(node);p._p.insert(1,wrap)
  for tab in list(p._p.xpath('.//w:tab')):tab.getparent().remove(tab)
# Body typography and preserved equation layout follow the Ju source.
prune(full);full.save(O/'01_SI_Focused_with_Derivation.docx')
# Figure reading copy, one coherent study per page.
book=Document(SOURCE);sect=deepcopy(book.element.body.sectPr)
for el in list(book.element.body):book.element.body.remove(el)
book.element.body.append(sect)
for s in book.sections:s.top_margin=Mm(18);s.bottom_margin=Mm(18)
for z in figs:picblock(book,z,newpage=z['number']>1,maxh=170)
prune(book);book.save(O/'02_SI_Figures_and_Captions.docx')
# Extended D1-D63 derivation is supplied explicitly, with correct correspondence to this SI.
der=Document(DER);dsig=mathsig(der);h=next(p._p for p in der.paragraphs if p.text.startswith('Appendix A.'));children=list(der.element.body);k=children.index(h)
for el in children[k:]:
 if el.tag!=qn('w:sectPr'):der.element.body.remove(el)
p=der.add_paragraph('Appendix A Correspondence with the full SI',style=next(p.style for p in der.paragraphs if p.style.name.startswith('Heading') and p.text.startswith('1 Reference')))
p=der.add_paragraph('The D numbering belongs to this extended derivation. The accompanying full SI retains its original S1–S58 equation sequence and suffixed equations. SI Sections S1–S3 give geometry and assembly; S4–S6 give equilibrium, relaxation and feasible stability; S7 gives force, energy and motion; S9 gives boundary and symmetry relations. Figures S3–S5 test the root, interaction and force–energy statements. Figure S6 gives the RR placement catalogue. Figures S8 and S9 follow the one-slit benchmark below; Figure S16 tests gap sensitivity.');fmt(p)
p=der.add_paragraph('Appendix B One-slit benchmark and signed pretilt',style=next(p.style for p in der.paragraphs if p.style.name.startswith('Heading') and p.text.startswith('1 Reference')));p.paragraph_format.page_break_before=True
for el in bench_elements:
 e=deepcopy(el)
 for nd in e.xpath('.//w:t'):
  if nd.text:nd.text=nd.text.replace('S10.3.1 ','').replace('S10.3 ','')
 der.element.body.insert(len(der.element.body)-1,e)
for p in der.paragraphs:
 replace(p,r'\bcondensed SI\b','full SI');replace(p,r'\b25-page SI\b','full SI')
 replace(p,r'condensed Supporting Information','full Supporting Information')
 replace(p,r'The SI uses \(S1\)–\(S25\)\.', 'The full SI retains equations (S1)–(S58) and their suffixed additions.')
 replace(p,r'Figure S18','Figure S10')
 replace(p,r'Equation \(S18\)', 'Equation (S29)')
 replace(p,r'Equation \(S19\)', 'Equation (S32)')
 replace(p,r'Equation \(S20\)', 'Equation (S41)')
 replace(p,r'Equation \(S21\)', 'Equation (S42)')
 replace(p,r'Table S2 reports the measured specimen 5 stage means', 'SI Section S12.3 reports the measured specimen 5 stage means')
prune(der);der.save(O/'03_Full_Derivation.docx')
# The comparison counts inline mathematics as well as displayed equations.
fsig=mathsig(full);expected_sig=base_sig.copy()
for original,updated in vector_layout_changes:
 expected_sig[original]-=1;expected_sig[updated]+=1
missing=expected_sig-fsig
# Removal of duplicate figure captions must not remove source mathematics.
assert not missing,('Original mathematics missing',sum(missing.values()))
assert not (dsig-mathsig(der)),('Extended D-chain mathematics missing',sum((dsig-mathsig(der)).values()))
assert len(full.tables)==len(Document(SOURCE).tables)
audit={'source':str(SOURCE),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'source_native_math':sum(base_sig.values()),'full_native_math':sum(fsig.values()),'source_math_all_preserved':not missing,'native_matrix_layout_repairs':len(vector_layout_changes),'matrix_terms_identical':True,'benchmark_math_added':bench_math,'tables_preserved':len(full.tables),'figures':len(figs),'D_chain_math_preserved':True,'full_derivation_math':len(der.element.xpath('.//m:oMath')),'figure_references':sorted(set(re.findall(r'\bFigure S(\d+)',' '.join(tx(p) for p in iterparas(full))))) }
(O/'Evidence/document_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/reference_changes.json').write_text(json.dumps(logs,ensure_ascii=False,indent=2),encoding='utf-8')
# Review map is about the user's last 29-figure edition, not the older 32-figure edition.
actions={1:'删除重复边界图；曲率和能量诊断 → 新 S3',2:'与 carrier restriction 合并 → 新 S4，解释对应 Main 4d',3:'删除 c,d；a,b → 新 S4c,d',4:'保留原端部轮廓和实物夹具 → 新 S11',5:'删除重复 aperture comparison',6:'删除完整 aperture histories；Main 4 保留代表性比较',7:'有限事件分类 → 新 S12，区别于 Main 4 的可见张开阈值分类',8:'保留 a,b → 新 S13a,b；删除 c,d',9:'删除重复几何及低信息 c,d；完整上颈力曲线 → 新 S13c',10:'a,b 与两缝条件能量合并 → 新 S5；删除 c,d',11:'两缝能量通道 → 新 S5c,d',12:'撤下 RRR/RLLR 扩展图；其与 Main 对称性没有直接对应，局限留在正文',13:'删除重复的等颈 model/FEM overlays',14:'仅保留 a,c → 新 S10a,b；真实振荡和适用范围保留',15:'保留速率/网格控制 → 新 S10c,d，并说明与窄颈样本不同',16:'删除',17:'删除',18:'保留单缝宽度/切深控制 → 新 S7，放入模型验证',19:'删除单路径压力、aperture、energy 图',20:'删除低信息 a,b；返回原代码恢复完整参数域、高度切线、FEM 锚点 → 新 S8a,b',21:'放在原始 single-slit derivation 之后 → 新 S8c,d',22:'恢复 signed-pretilt 推导并保留验证 → 新 S9',23:'整合为新 S16；颜色和 marker 明确对应 gap 或 neck width',24:'取消独立 precursor/curvature 图，机制说明并入 S16',25:'保留位置基准 → 新 S14',26:'与 27,28 合并 → 新 S15，统一几何位置切线',27:'与 26,28 合并 → 新 S15',28:'与 26,27 合并 → 新 S15',29:'只留 RR；移除顶端标题，16 格对齐 → 新 S6；不旋转真实形状'}
lines=['# 本轮 SI 修订对照','', '旧编号以你上一轮看到的 29 张图为准。已恢复更早版本的 S1 和 S2，分别保留为新 S1 和 S2。图册现在共 16 张图。','', '| 旧图 | 本轮处理 |','|---|---|']+[f'| S{k} | {v} |' for k,v in actions.items()]
lines+=['','完整推导没有从全文里删掉：01 文件保留上一轮全部 736 个原生 Office Math 对象，并补回单缝 benchmark 推导；03 文件单独给出扩展的 D1–D63 推导和该 benchmark。','', 'Main 交叉引用使用当前确认的前五张主图。另一聊天的最新投稿包已另外含 Main Figure 6；本轮未覆盖其正在更新的文件。RR 对称性引用到 SI S9.B，避免假定第六张主图已获得本聊天确认。','', 'Main 引用同步表：Main 2 的 root diagnostics → S3；Main 4 的 carrier control / finite-event maps → S4 / S12；Main 5 的 neck sweeps / continuum relaxation → S13 / S5。Main 3 的端部和夹具 → S11。','', '旧 S20 原代码已保存到 Data/kink_original。二维域采用原有 90 个求解点；高度线用同一原模型在 −20 至 25 mm 重新求解。FEM 只验证至约 8% 应变；8–40% 结果为模型延拓，F3/F4 不可标成 tip reopening。','', '新 S1、S2 按明确要求恢复原图；其几何和符号未重造。其余保留的分析轴从原生曲线对象或数据重新导出，轴字与刻度加粗。新 S6 仅重排已有格子，倾斜截面形状没有被扭直。五缝 profile 沿用原论文绘制函数的图版；未新增 STL 一致性声明。']
(O/'04_修订对照与Main引用.md').write_text('\n'.join(lines),encoding='utf-8')
(O/'_tmp/artifact.md').write_text('Reference: '+str(SOURCE)+'\nSHA256: '+audit['source_sha256']+'\nLetter page 215.9 x 279.4 mm; source margins 25.4 mm. Preserve original math, tables, headers, footers, section styles and body order. Figure-only copy uses 18 mm vertical margins. Figures and their caption/context form one page. Supporting plots are integrated after the relevant source section. Original files preserved. Renderer fallback: owned hidden Word instance followed by PDFium PNG review.\n',encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False))
