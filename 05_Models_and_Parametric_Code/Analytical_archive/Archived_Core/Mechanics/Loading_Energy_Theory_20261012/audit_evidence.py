from pathlib import Path
import json,hashlib,shutil,re,zipfile
from xml.etree import ElementTree as ET
import numpy as np
from content import BLOCKS,CAPTIONS,REFERENCES
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'Geometry_Barrier_Revision_20261012';OUT=ROOT/'QA';OUT.mkdir(exist_ok=True);(ROOT/'Sources').mkdir(exist_ok=True)
sources=[]
for name in ['LOADING_SUMMARY.json','BARRIER_SUMMARY.json','CONTROL_COMPARISON.json','NUMERICAL_QA.json','source_geometry.py','run_channel.py']:
 dest=ROOT/'Sources'/name;shutil.copy2(OLD/name,dest);sources.append(dest.relative_to(ROOT).as_posix())
for name in ['N2_event1_S1','N3_event1_S2','N4_event1_S3']:
 dest=ROOT/'Sources'/f'{name}_barrier_continuation.json';shutil.copy2(OLD/'Channels'/name/'barrier_continuation.json',dest);sources.append(dest.relative_to(ROOT).as_posix())
for name in ['continuum_energy_reference.py','conditional_channel.py','regular_continuum.py','curved_geometry.py']:
 dest=ROOT/'Sources'/name;shutil.copy2(OLD.parent/'Uniform_Slit_Study_20261012'/name,dest);sources.append(dest.relative_to(ROOT).as_posix())
for source_folder in sorted((OLD/'Channels').iterdir()):
 if not (source_folder/'roots.json').exists():continue
 dest=ROOT/'Sources/Channels'/source_folder.name;dest.mkdir(parents=True,exist_ok=True)
 for src in list(source_folder.glob('root_*.npz'))+[source_folder/'roots.json',source_folder/'registration.json']:
  shutil.copy2(src,dest/src.name)
sources+=['loading_analysis.json','coupling_analysis.json','Landscape/landscape.json','content.py','equations.py','references.json','analyse_loading.py','compute_landscape.py','compute_coupling.py']
ev=[dict(id=f'E{j}',path=p,sha256=hashlib.sha256((ROOT/p).read_bytes()).hexdigest(),role='theory' if p.endswith('.py') or p=='references.json' else 'numerical-verification') for j,p in enumerate(sources,1)]
by_path={r['path']:r['id'] for r in ev}
def ids(*ps):return [by_path[p] for p in ps]
claims=[
 ('C1','The reaction difference integrates to the observed evolution of the local barrier.',ids('loading_analysis.json','equations.py')),
 ('C2','The load opening map contains 462 accepted conditional equilibria on the selected sheet.',ids('Landscape/landscape.json','compute_landscape.py')),
 ('C3','All fifteen stationary states retain full tangent inertia after exact opening coordinate condensation.',ids('coupling_analysis.json','compute_coupling.py','Sources/BARRIER_SUMMARY.json')),
 ('C4','The four slit saddle has positive diagonal opening stiffnesses but an unstable coupled S3 S4 block.',ids('coupling_analysis.json')),
 ('C5','The three slit fold fit is consistent with local softening but is not a certified critical point.',ids('loading_analysis.json','Sources/N3_event1_S2_barrier_continuation.json')),
 ('C6','Late four slit critical compression remains mesh sensitive.',ids('Sources/CONTROL_COMPARISON.json')),
 ('C7','Machine compliance and geometry sensitivities follow from the stated conservative energy and smooth branch assumptions.',ids('equations.py','content.py')),
 ('C8','Prior work already establishes tunable sequences, boundary effects and interaction mediated pathways.',ids('references.json','content.py')),
]
figs=[dict(id=f'F{j}',caption=cap,evidence_ids=ids(*ps)) for j,((nm,cap),ps) in enumerate(zip(CAPTIONS,[['Landscape/landscape.json'],['loading_analysis.json'],['coupling_analysis.json'],['Sources/continuum_energy_reference.py','Sources/BARRIER_SUMMARY.json']]),1)]
mapping=dict(claims=[dict(id=c,text=t,status='supported',evidence_ids=e) for c,t,e in claims],evidence=ev,figures=figs,required_assets=[c for c,t,e in claims]+[f['id'] for f in figs])
(ROOT/'manuscript-map.json').write_text(json.dumps(mapping,indent=2),encoding='utf-8')
txt=(ROOT/'manuscript_text.txt').read_text(encoding='utf-8')+'\n\n'+'\n'.join(t+' [claim:'+c+']' for c,t,e in claims)+'\n'+'\n'.join(r['caption']+' [figure:'+r['id']+']' for r in figs)
(ROOT/'draft_annotated.txt').write_text(txt,encoding='utf-8')
land=json.loads((ROOT/'Landscape/landscape.json').read_text());samples=[r for row in land['rows'] for r in row['samples']];coupling=json.loads((ROOT/'coupling_analysis.json').read_text())['channels'];states=[r for item in coupling for r in item['states']]
with zipfile.ZipFile(ROOT/'Manuscript/Loading_Energy_Theory_Results_EN.docx') as z:
 doc=ET.fromstring(z.read('word/document.xml'));ne=len(doc.findall('.//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath'));ni=len([p for p in z.namelist() if p.startswith('word/media/')])
page=(ROOT/'Loading_Energy_Theory_CN.html').read_text(encoding='utf-8');links=re.findall(r'(?:href|src)="([^"]+)"',page);missing=[p for p in links if not p.startswith(('http','#')) and not (ROOT/p).exists()]
qa=dict(conditional_samples=len(samples),accepted=sum(r['accepted'] for r in samples),max_residual=max(r['conditional_residual'] for r in samples),minimum_detF=min(r['min_detF'] for r in samples),condensed_states=len(states),all_complementary_blocks_positive=all(r['remaining_block_positive'] for r in states),all_inertia_match=all(r['full_index']==r['effective_negative_directions'] for r in states),native_equations=ne,embedded_figures=ni,missing_local_links=missing,scope='Numerical consistency and local channels only. No exhaustive competing saddle search, no independent dynamic/experimental validation, no new geometry parameter sweep. Local HTML browser preview was not performed.')
assert qa['accepted']==462 and qa['all_inertia_match'] and ne==12 and ni==4 and not missing
(OUT/'STRUCTURE_AND_NUMERICS.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
print(json.dumps(qa,indent=2))

files=[dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'QA' not in p.parts and p.name!='REPRODUCIBILITY_MANIFEST.json']
(ROOT/'REPRODUCIBILITY_MANIFEST.json').write_text(json.dumps(dict(files=files,scope=qa['scope']),indent=2),encoding='utf-8')
