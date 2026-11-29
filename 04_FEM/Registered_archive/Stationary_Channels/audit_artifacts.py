from pathlib import Path
import json,hashlib,re,zipfile
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent
(ROOT/'Sources').mkdir(exist_ok=True)
(ROOT/'Sources/previous_smooth_postprocess.py').write_bytes((ROOT.parent/'Uniform_Slit_Study_20261012/postprocess_uniform.py').read_bytes())
(ROOT/'Sources/previous_smooth_results.json').write_bytes((ROOT.parent/'Uniform_Slit_Study_20261012/UNIFORM_RESULTS.json').read_bytes())
source=[('E1','Geometry/N2/registration.json'),('E2','Geometry/N3/registration.json'),('E3','Geometry/N4/registration.json'),('E4','LOADING_SUMMARY.json'),('E5','BARRIER_SUMMARY.json'),('E6','NUMERICAL_QA.json'),('E7','CONTROL_COMPARISON.json'),('E8','Channels/N3_event1_S2/barrier_continuation.json'),('E9','Sources/previous_smooth_postprocess.py'),('E10','source_geometry.py'),('E11','run_channel.py')]
for i,p in enumerate(sorted((ROOT/'Channels').glob('*/roots.json')),12):source.append((f'E{i}',str(p.relative_to(ROOT))))
ev=[dict(id=i,path=p,sha256=hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),role='numerical-verification' if i not in ['E9','E10','E11'] else 'theory') for i,p in source]
claims=[('C1','Original nodal boundaries and straight spans are retained without a fitted centreline.',['E1','E2','E3','E10']),('C2','Three registered loading paths are recomputed with the declared common material and ideal core clamps.',['E4','E6']),('C3','Five conditional channels have complete free-tangent indices 0,1,0.',['E5','E11']+[i for i,p in source[11:]]),('C4','The middle-opening local barrier decreases across the computed coexistence interval.',['E8']),('C5','The late four-slit transition threshold remains mesh-sensitive.',['E7']),('C6','The previous ribbons encode opening increments and the previous maps encode sampled developed-aperture states.',['E9'])]
figfiles=['R1_Original_Geometries','R4_Original_Loading','R5_State_Observable_Bridge','R6_Barrier_Evolution']+[f'Barrier_{n}' for n in ['N2_event1_S1','N2_event2_S2','N3_event1_S2','N4_event1_S3','N4_event2_S2']]+['R7_Spatial_Energy']
figs=[dict(id=f'F{i}',caption=p,evidence_ids=['E1','E2','E3','E4','E5','E8']) for i,p in enumerate(figfiles,1)]
mapping=dict(claims=[dict(id=i,text=t,status='supported',evidence_ids=e) for i,t,e in claims],evidence=ev,figures=figs,required_assets=[i for i,t,e in claims]+[f['id'] for f in figs])
(ROOT/'manuscript-map.json').write_text(json.dumps(mapping,indent=2),encoding='utf-8')
draft=(ROOT/'manuscript_text.txt').read_text(encoding='utf-8')+'\n\n'+'\n'.join(t+' [claim:'+i+']' for i,t,e in claims)+'\n'+'\n'.join(f['caption']+' [figure:'+f['id']+']' for f in figs)
(ROOT/'draft_annotated.txt').write_text(draft,encoding='utf-8')
page=(ROOT/'Geometry_and_Barrier_Explanation_CN.html').read_text(encoding='utf-8');refs=re.findall(r'(?:src|href)="([^"]+)"',page);missing=[r for r in refs if not r.startswith(('http','#')) and not (ROOT/r).exists()]
with zipfile.ZipFile(ROOT/'Manuscripts/Registered_Geometry_Energy_Results_EN.docx') as z:
 doc=ET.fromstring(z.read('word/document.xml'));eq=len(doc.findall('.//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath'));images=len([n for n in z.namelist() if n.startswith('word/media/')])
qa=dict(missing_local_references=missing,native_equations=eq,embedded_images=images,local_browser_visual_preview='Not performed; local file URL policy respected',numerical_scope='Five local transition channels, not an exhaustive saddle network; late N4 threshold not mesh-converged')
(ROOT/'QA').mkdir(exist_ok=True);(ROOT/'QA/ARTIFACT_STRUCTURE.json').write_text(json.dumps(qa,indent=2));assert not missing and eq==2 and images==10
print(qa)
