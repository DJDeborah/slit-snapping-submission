from pathlib import Path
import json,hashlib,shutil,sys,re
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,r'F:\CodexOutputs\日常小问题\Submission_Figures_20261117\_tmp\python_packages')
import numpy as np
from docx import Document
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
D=O/'Data/referenced_evidence';D.mkdir(exist_ok=True)
sources=json.loads((O/'Evidence/sources.json').read_text(encoding='utf-8'))
extra=[
O/'Data/kink_height_recomputed.csv',
O/'_tmp/pretilt_original_fields.png',
Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Ju29b_Revision_20261129\Figures\Figure_S29.png'),
Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Ju29b_Revision_20261129\_tmp\panels\five_reference.png')]
records=[];ids={}
for j,p in enumerate(list(map(Path,sources))+extra,1):
 if not p.exists():raise FileNotFoundError(p)
 dest=D/(f'E{j:03d}_'+p.name)
 if p.suffix=='.npz':
  with np.load(p) as z:np.savez_compressed(dest,U_physical_mm=z['U_physical_mm'],F_compressive_native_N=z['F_compressive_native_N'])
 else:shutil.copy2(p,dest)
 eid=f'E{j:03d}';ids[str(p)]=eid
 records.append({'id':eid,'path':str(dest.relative_to(O)).replace('\\','/'),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'role':'theory' if p.suffix=='.py' else 'numerical-verification','source_path':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'note':'Force arrays copied without filtering.' if p.suffix=='.npz' else 'Unmodified source copy.'})
for p in (O/'Data/kink_original').glob('*.py'):
 eid='K'+str(len(records));records.append({'id':eid,'path':str(p.relative_to(O)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'role':'theory'})
def match(*patterns):
 return [eid for p,eid in ids.items() if any(x in p for x in patterns)]
uses={
1:match('geometry.png'),2:match('kinematics.png'),3:match('SI_01.pickle'),
4:match('Figure_S02.pickle','SI_S7_continued'),5:match('S5_fields','S5_tangent','SI_13.pickle'),
6:match('Figure_S29.png'),7:match('Figure_01_Geometry'),
8:match('kink_','FE_anchor','theta3_reachable','theta12_reachable','objective_gap_timeseries','analytical_switch'),
9:match('pretilt_'),
10:match('fields.npz','RL_T6p78125'),
11:match('physical','image','geometry_meta'),
12:match('SI_itineraries'),
13:match('SI6a','SI6b','S16_complete'),
14:match('M7_site','five_reference'),
15:match('S4_slice','five_slit_all'),
16:match('SI_32_revised')}
figs=json.loads((O/'Evidence/final_manifest.json').read_text(encoding='utf-8'))
claims=[{'id':'C'+str(n),'text':figs[n-1]['context'],'status':'supported','evidence_ids':uses[n]} for n in [3,4,5,8,9,10,14,15,16]]
manifest={'claims':claims,'evidence':records,'figures':[{'id':'F'+str(z['number']),'caption':z['caption'],'evidence_ids':uses[z['number']]} for z in figs],'required_assets':['C'+str(n) for n in [3,4,5,8,9,10,14,15,16]]+['F'+str(n) for n in range(1,17)]}
draft=[];d=Document(O/'01_SI_Focused_with_Derivation.docx')
for p in d.paragraphs:
 text=''.join(p._p.xpath('.//w:t/text()|.//m:t/text()'))
 m=re.match(r'Figure S(\d+)\.',text)
 if m:text+=' [figure:F'+m[1]+']'
 for z in claims:
  if text==z['text']:text+=' [claim:'+z['id']+']'
 draft.append(text)
(O/'manuscript-map.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/draft_annotated.md').write_text('\n\n'.join(draft),encoding='utf-8')
(O/'Evidence/semantic_review.json').write_text(json.dumps({
'reviewed_boundaries':[
'FEM anchors only reach approximately 8% strain; 8–40% cells are model continuation.',
'F3 and F4 are terminal tip-closed observations, not measured release strains.',
'Collective/split-angle model theta and FEM tip aperture have distinct axes and are not assigned a numerical mutual-error score.',
'One-slit parameter transfer does not establish arbitrary multi-slit dynamic landings.',
'The narrow-neck transient mismatch is retained rather than smoothed or replaced by a different registration.',
'First-release maps describe solved samples and do not prove a stable intermediate stage at all cells.',
'Original field colours, mesh geometry, root holes and source observations retained; no STL-consistency claim added.',
'Cross-references use Main Figures 1–5 only; no modifications made to the other chat manuscript.'],
'untested':['STL-to-Abaqus congruence not newly verified','FEM continuation from 8% to 40% not available','Original kink .inp paths in anchor table are no longer present; evidence is the archived objective table']},ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Code/README.md').write_text('Rebuild order: build_focused_figures.py → refine_final_plates.py → polish_captions.py → build_focused_documents.py → export_word.ps1 → render_qa.py. Use the pinned runtime and packages documented in plot_support.py. Source originals are read-only; output paths are local F:\\CodexOutputs. The one-time patch helpers are historical and must not be rerun. Source paths and SHA-256 values are retained in Evidence/sources.json and manuscript-map.json. Native analytical curves and meshes are preserved. Data/referenced_evidence contains unmodified source copies; fields.npz snapshots contain only the exact U and reaction arrays used for the plots.\n',encoding='utf-8')
print('Evidence files',len(records),'figures',len(figs))
