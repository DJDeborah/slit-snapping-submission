"""Freeze manuscript traceability and source provenance after the final build."""
from pathlib import Path
import json,hashlib,re,subprocess,sys,shutil
from docx import Document
OUT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')

def main():
 d=json.loads((OUT/'analysis.json').read_text())
 status=json.loads((OUT/'retry_status.json').read_text())
 assert len(status)==10 and all(v['state']!='running' for v in status.values())
 originals=json.loads((OUT/'Sources/inventory.json').read_text())
 for v in originals.values():assert sha(Path(v['path']))==v['sha256']
 assert len(d)==20, list(d)
 claims=[
 ('C1','Compatible relaxation derives contact resistance and interaction from the same energy.','supported',['E0','E1'],'Compatible relaxation'),
 ('C2','The reached branch and newly admissible second variation distinguish event access from unstable release.','supported',['E0','E1'],'newly admissible'),
 ('C3','Fixed-coefficient kinematic controls and full-field modes test carrier bending and collective deformation.','supported',['E0','E1'],'Fixed-coefficient'),
 ('C4','The registered two-slit continuum path has successive reaction drops with opposite local motions.','supported',['E0','E1'],'two-slit continuum path'),
 ('C5','Energy channels distinguish escape barriers, reaction differences and finite output motion.','supported',['E0','E1'],'Energy-channel'),
 ('C6','Complete-unit symmetry and interface interventions remain part of the design argument.','supported',['E0','E1'],'complete-unit symmetry'),
 ('C7','The matched spacing permutations have different actual held mouth vectors and signed output in this protocol.','supported',['E2','E3'],'The strongest matched comparison'),
 ('C8','The 10-mm and 12-mm layouts reach similar aperture patterns through different observed motion sequences.','supported',['E2','E3','E5'],'The intermediate spacings'),
 ('C9','The reference conditional opening stiffness and output transfer are distinct constrained-relaxation operators.','supported',['E4'],'This dependence has two mechanical components'),
 ('C10','A positive conditional coupling can coexist with opposite output-transfer signs across the tested layouts.','supported',['E4'],'normalized conditional coupling'),
 ('C11','Generic geometry-programmed sequences and shape change are already established in the closest prior literature.','supported',['E6','E7'],'The closest slit-beam study'),
 ('C12','The new cohort establishes arbitrary sequence synthesis or a load-bearing programmable boundary.','untested',['E2','E3'],'do not establish arbitrary sequence synthesis'),
 ('C13','The spacing-output result is converged in loading rate, mesh and imperfections.','untested',['E2','E3'],'No loading-duration refinement'),
 ('C14','Contact-crossing candidates establish a verified multistage shape sequence.','disputed',['E2','E3'],'Retained multistage candidate'),
 ('C15','The old direction-only batch did not vary the axial position vector within each slit count.','supported',['E8','E9'],'The earlier 33-case'),
 ('C16','At fixed 15-mm spacing and a common 3R/2L population, the observed aperture patterns differ at closely matched reached shortening.','supported',['E2','E3','E10'],'Direction exchanges provide'),
 ]
 evidence=[
  ('E0','Sources/V7_Main_Clean.txt','theory'),
  ('E1','Sources/V7_Supporting_Information.txt','numerical-verification'),
  ('E2','analysis.json','numerical-verification'),
  ('E3','native_provenance.json','numerical-verification'),
  ('E4','reference_transfer.json','theory'),
  ('E5','sequence_comparison.json','numerical-verification'),
  ('E6','Research/search-ledger.csv','theory'),
  ('E7','Research/gap.json','theory'),
  ('E8','Research/legacy_batch_provenance.json','numerical-verification'),
  ('E9','Research/legacy_solver_status.csv','numerical-verification'),
  ('E10','direction_figure_frames.json','numerical-verification'),
 ]
 # Freeze ODB/fields source hashes already computed during extraction and analysis.
 provenance={}
 for n,v in d.items():
  f=Path(v['data_folder']);m=json.loads((f/'metadata.json').read_text());odb=Path(v['odb'])
  inp=odb.with_suffix('.inp');sta=odb.with_suffix('.sta')
  snapshot=OUT/'Native'/n;snapshot.mkdir(exist_ok=True)
  for src,name in [(inp,'model.inp'),(sta,'solver.sta'),(odb.parent/'registration.json','registration.json')]:
   if src.exists():shutil.copyfile(src,snapshot/name)
  provenance[n]=dict(odb=str(odb),odb_sha256=v['odb_sha256'],fields=str(f/'fields.npz'),
    fields_sha256=v['fields_sha256'],registration=str(odb.parent/'registration.json'),
    input_sha256=sha(inp) if inp.exists() else None,status_sha256=sha(sta) if sta.exists() else None,
    completed=v['completed'],nonlocal_crossings=v['max_nonlocal_crossings'],last_time_s=v['last']['time_s'])
 write(OUT/'native_provenance.json',provenance)
 docs=[Document(OUT/'Manuscripts'/f) for f in ['Complete_Main_20261020.docx','Complete_Supporting_Information_20261020.docx']]
 texts=[];figs=[]
 for doc in docs:
  for p in doc.paragraphs:
   t=p.text
   for ident,claim,status_,ev,needle in claims:
    if needle.lower() in t.lower():t+=' [claim:'+ident+']'
   cap=re.match(r'^Figure (S?\d+)\.\s*(.*)',p.text)
   if cap:
    ident='F'+cap[1];t+=' [figure:'+ident+']'
    old=(not cap[1].startswith('S') and int(cap[1])<=6) or (cap[1].startswith('S') and int(cap[1][1:])<=12)
    ev=['E0','E1'] if old else (['E4'] if cap[1]=='9' else ['E2','E3'])
    figs.append(dict(id=ident,caption=p.text,evidence_ids=ev))
   texts.append(t)
  for table in doc.tables:
   texts.extend(' | '.join(c.text for c in row.cells) for row in table.rows)
 draft='\n\n'.join(texts)
 # No final artifact may contain live campaign placeholders.
 assert not re.search(r'\bRunning\b|No extracted result',draft)
 (OUT/'Sources/integrated_annotated_audit.txt').write_text(draft,encoding='utf-8')
 manifest=dict(claims=[dict(id=i,text=t,status=s,evidence_ids=e) for i,t,s,e,k in claims],
  evidence=[dict(id=i,path=p,role=r,sha256=sha(OUT/p)) for i,p,r in evidence],figures=figs,
  required_assets=[c[0] for c in claims]+[f['id'] for f in figs])
 write(OUT/'manuscript-map.json',manifest)
 skill=Path('F:/codex-home%/skills/research-writing/scripts/audit_manuscript.py')
 subprocess.run([sys.executable,str(skill),str(OUT/'manuscript-map.json'),
   str(OUT/'Sources/integrated_annotated_audit.txt'),'--out',str(OUT/'QA/writing_audit.json')],check=True)
 outcome=dict(total_registered=len(d),completed=sum(v['completed'] for v in d.values()),
   complete_without_nonlocal_crossing=sum(v['completed'] and not v['max_nonlocal_crossings'] for v in d.values()),
   incomplete=sum(not v['completed'] for v in d.values()),
   contact_flagged_completed=[n for n,v in d.items() if v['completed'] and v['max_nonlocal_crossings']],
   original_manuscripts_unchanged=True,main_figures=9,SI_figures=sum(f['id'].startswith('FS') for f in figs))
 write(OUT/'QA/final_evidence_summary.json',outcome)
 note=(
  '完整主稿与 SI：2026-10-20\n\n'
  '正文保留原有六张主图及全部原始公式，加入三张主图，并统一修改摘要、引言、2.7、结论与方法。SI 保留 S1–S10，增加 S11–S14、完整状态表及真实 ODB 逐次截面。\n\n'
  '主要论证：\n'
  '1. 同一 RLRLR、同一间距集合，仅交换排列顺序，可以分别得到分布弯曲、S2/S3 成对开口、中央开口。开口方向单词和间距直方图不足以指定输出。\n'
  '2. 10–20–20–10 与 12–18–18–12 的最终开口分布接近，但后者经历先中央、再中央三缝的两段变化，同一 Q 点两次有限位移增量方向相反。最终形态相近不代表运动序列相同。\n'
  '3. 参考态的条件开口刚度 K 与运动传递 J 是不同的松弛算子；K 的某个耦合符号不足以决定所选输出的运动符号。这个局部计算不直接预测有限跳跃的落点。\n\n'
  '研究缺口：把接触约束下的相容变形、事件选择和指定位置的有符号输出连起来。已有研究已经展示几何编程、多步切换和形态变化，不能将这些泛泛说成首次发现。这里应写 geometry-programmed transverse output under fixed end constraints；目前没有改变外部横向边界协议，也没有新证明任意序列编程。\n\n'
  '计算口径：13 种布局加 7 项数值对照，共 %d 个原生记录；%d 个完成加载保持，%d 个未完成。完成记录中 %d 个有非局部边界交叉，未作为正文肯定性证据。参考算子另有 13 次计算，不计作完成的非线性加载。\n\n'
  '数据：analysis.json、native_provenance.json、sequence_comparison.json 和 direction_figure_frames.json 保留来源与选帧；Native 保存可找到的输入、配准和状态副本，ODB 本体保留在原运行目录。NativeData/NativePartial 为新增记录的后处理。Code 保存计算、绘图、写作和检查脚本。QA 保存排版与证据检查。\n\n'
  '尚未确立：新五缝族的全面速率/网格/缺陷收敛、每个中间态的平衡稳定性、实验重复性及负载下的输出。新增材料参数为论文统一 C10=0.130872 MPa、D1=0.153846 MPa^-1，没有重拟合。资助、利益冲突和最终公开数据版本仍保留作者填写位置。\n'
  )%(outcome['total_registered'],outcome['completed'],outcome['incomplete'],len(outcome['contact_flagged_completed']))
 (OUT/'READ_ME_CN.txt').write_text(note,encoding='utf-8')
 print(json.dumps(outcome,indent=2))
if __name__=='__main__':main()
