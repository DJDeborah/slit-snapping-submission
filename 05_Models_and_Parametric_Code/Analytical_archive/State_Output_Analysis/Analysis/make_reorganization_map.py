from pathlib import Path
from collections import Counter
import json, re, hashlib, sys

ROOT = Path(__file__).resolve().parent
SI = json.loads((ROOT/'current_si_inventory.json').read_text(encoding='utf-8'))
MAIN = json.loads((ROOT/'current_main_inventory.json').read_text(encoding='utf-8'))
B = {b['body_block_index']: b for b in SI['blocks']}
def R(a,b): return list(range(a,b+1))
def section(id,title,order): return {'id':id,'title':title,'source_block_order':order}

sections = [
 section('front','Front matter',R(0,3)),
 section('S1','Reference geometry, observables and material registration',R(4,33)+R(45,64)+[93,94]),
 section('S2','Compatible mechanics: energy, equilibrium and interaction',
  [65,69,70]+R(75,78)+[81,82,88]+R(71,74)+[87,79,80]+R(83,86)+R(89,91)+[66,67]
  +[95,96,97,98,68,109,110]+R(99,105)+[108]+R(112,127)
  +R(239,241)+R(222,225)+R(346,353)+R(149,168)),
 section('S3','Continuation, contact release and finite energy transitions',[106,107]+R(181,197)+R(171,180)+[111,169,170]+R(252,255)),
 section('S4','Parameter maps and controlled mechanical interventions',R(139,148)+[92,133]+R(244,247)),
 section('S5','Calibration, experiments and transfer comparisons',[128]+R(34,44)+R(129,132)+R(134,138)+R(218,221)+R(248,251)),
 section('S6','Multiunit assembly, interfaces and unloaded output',[226,227,228,229]),
 section('S7','Architecture symmetry and state-dependent equivalence',R(198,217)),
 section('S8','Ordered multislit geometry at fixed external boundaries',R(256,325)),
 section('S9','Descending reaction and registered material motion',R(326,329)+R(231,238)+[242,243]+R(330,345)+R(354,357)),
 section('S10','Supplementary movies, evidence coverage and reproducibility',R(358,379)+[230]),
 section('references','References',R(380,398)),
 section('section_properties','Document section properties',[399]),
]
flat=[i for s in sections for i in s['source_block_order']]
assert Counter(flat)==Counter(B.keys()), ('Coverage mismatch',Counter(B.keys())-Counter(flat),Counter(flat)-Counter(B.keys()))

heading_changes={
4:('S1','Reference geometry, observables and material registration',1),
6:('S1.1','Reference frames and imposed loading',2),9:('S1.2','Opening and material-motion observables',2),
13:('S1.3','Energy units and normalization',2),17:('S1.4','Event and symmetry conventions',2),
20:('S1.5','Registered numerical and physical cohorts',2),22:('S1.5.1','Material scales and loading protocols',3),
30:('S1.5.2','Continuum core dimensions',3),54:('S1.6','Symbol register',2),
65:('S2','Compatible mechanics: energy, equilibrium and interaction',1),
95:('S2.5','Equilibrium and contact-admissible tangent stiffness',2),
96:('S2.5.1','Complementarity and consistent linearization',3),
108:('S2.6','Internal relaxation and neighbor resistance',2),
346:('S2.7.2','Two-stage axial relaxation with the contact set fixed',3),
149:('S2.8','The separately registered hyperelastic continuum',2),
150:('S2.8.1','Stress, plane-stress tangent and contact discretization',3),
181:('S3.2','Stationary channels, reaction jumps and barrier scaling',2),
171:('S3.3','Conditional stiffness and collective transition directions',2),
175:('S3.3.1','Full-field modes and opening participation',3),
252:('S3.5','Mesh and five-saddle verification',2),
139:('S4','Parameter maps and controlled mechanical interventions',1),
244:('S4.2','Matched model and terminal interventions',2),
128:('S5','Calibration, experiments and transfer comparisons',1),
34:('S5.1','Frozen coefficients, fit assignment and dimensionalization',2),
218:('S5.3','Physical multislit records and provisional model pairings',2),
248:('S5.4','Full-cohort errors and event registration',2),
198:('S7','Architecture symmetry and state-dependent equivalence',1),
199:('S7.1','Complete-unit architecture counting and covariance',2),
256:('S8','Ordered multislit geometry at fixed external boundaries',1),
275:('S8.2','Unloaded reference stiffness and signed transmission',2),
285:('S8.3','Native intervals, contact checks and incomplete controls',2),
322:('S8.4','Scope of geometric output programming',2),
326:('S9','Descending reaction and registered material motion',1),
327:('S9.1','Force descent and observation scale',2),
231:('S9.2','Opposite finite increments of one material point',2),
334:('S9.4','Separated opening groups in the faster particle-free C4 assembly',2),
340:('S9.5','Planar force-loss stages and lateral reversal',2),
358:('S10','Supplementary movies, evidence coverage and reproducibility',1),
360:('S10.1.1','Physical two-slit records: two output definitions',3),
363:('S10.1.2','Four-slit experimental transverse return',3),
366:('S10.1.3','Selected experimental records and projected words',3),
369:('S10.1.4','Controlled five-slit finite-element previews',3),
372:('S10.2','Cohort coverage and limits of comparison',2),
}

new_headings=[
 ('S2.1','Actual independent coordinates and finite position maps',69,2),
 ('S2.2','Carrier energy from the director interpolation',71,2),
 ('S2.3','Mouth alignment, direct opening terms and the complete energy',79,2),
 ('S2.4','First variation, consistent tangent and matrix assembly',66,2),
 ('S2.7','Compression stiffness and output transmission',239,2),
 ('S2.7.1','Differentiating a regular equilibrium branch',239,3),
 ('S3','Continuation, contact release and finite energy transitions',106,1),
 ('S3.1','Branch following and the event hierarchy',106,2),
 ('S3.4','Released directions and registered source/candidate states',111,2),
 ('S4.1','Parameter domains, detection criteria and accessibility',140,2),
 ('S5.2','Physical experiments and observer registration',129,2),
 ('S6','Multiunit assembly, interfaces and unloaded output',226,1),
 ('S6.1','Shared interface compatibility and conditional terminal operators',226,2),
 ('S6.2','Saved interface replay and unloaded switching',226,2),
 ('S8.1','Geometric design families and complete case register',257,2),
 ('S9.3','Slow particle-free C4: full loading history',330,2),
 ('S9.6','Derivative diagnostics of the distinct terminal ROM',354,2),
 ('S10.1','Movie groups and their registered observables',359,2),
]

# Exact, context-dependent replacements.  Mathematical XML and spacing arrays
# must never pass through a generic number/citation substitution.
si_ref_replacements={
12:[('Section S7','Section S9.2'),('Sections S11–S14','Section S8')],
16:[('Section S12','Section S8.2')],
23:[('Section S1.2','Section S1.5.2')],26:[('Section S1.3','Section S5.1')],
115:[('Section S2','Section S2.5')],126:[('Section S2','Section S2.6')],
127:[('Sections S1 and S2','Sections S1.3 and S2.6')],166:[('Section S1','Section S1.5.1')],
178:[('Section S2','Section S2.6')],182:[('Section S1','Sections S1.1–S1.3')],
197:[('Section S5','Section S3.3')],217:[('Section S6','Section S7')],
230:[('Section S1','Section S5.1')],235:[('Section S6','Section S6.2')],
236:[('Section S5','Sections S2.8 and S3.4')],241:[('Sections S2–S5','Sections S2.5–S2.8')],
243:[('Section S7','Section S9.2')],245:[('Sections S1–S6','Sections S2–S5')],
261:[('Section S6','Section S7')],
262:[('Sections S11–S14','Section S8'),('Sections S1–S10','Sections S1–S7')],
274:[('Section S13','Section S8.3')],324:[('Section S6','Section S6')],
329:[('Section S7','Section S9.2')],353:[('Section S2','Section S2.5')],
373:[('Sections S1, S3, S6 and S9','Sections S1 and S5')],
}
main_ref_replacements={
14:[('Section S1','Sections S1 and S5')],17:[('Section S0','Section S1')],
28:[('Section S1','Sections S2.1–S2.3')],32:[('Section S1','Section S4.2')],
34:[('Section S1','Sections S2.1–S2.3')],42:[('Section S2','Section S2.6')],
47:[('Section S2','Sections S2.5–S2.6')],49:[('Sections S2, S5 and S7','Sections S2.5, S3.4 and S9.2')],
50:[('Sections S5, S7 and S15','Sections S3.4 and S9')],51:[('Section S15','Section S9.6')],
54:[('Section S3','Section S5.2')],56:[('Section S6','Sections S5.3–S5.4')],
68:[('Section S5','Section S2.8')],69:[('Section S5','Sections S3.2–S3.5')],
79:[('Section S5','Section S3.2')],86:[('Section S5','Section S3')],
92:[('Section S6','Section S7')],98:[('Sections S6 and S16','Sections S5.3, S7 and S10.1')],
99:[('Section S6','Section S7.1')],102:[('Section S6','Section S6')],105:[('Section S6','Section S6.2')],
107:[('Section S11','Section S8.1')],108:[('Section S13','Section S8.3')],
115:[('Sections S11–S14','Section S8')],118:[('Section S15','Section S9.3')],
119:[('Section S15','Sections S9.4–S9.5')],121:[('Section S15','Section S9')],
127:[('Sections S1 and S2','Sections S1, S2 and S5.1')],
128:[('Sections S5, S11–S14','Sections S2.8, S3 and S8')],129:[('Section S3','Section S5')],
130:[('Section S15','Section S9'),('Section S0','Section S1'),('Section S17','Section S10.2')],
}

replacement_ops=[]
for doc,inventory,changes in [('SI',SI,si_ref_replacements),('Main',MAIN,main_ref_replacements)]:
 byid={x['body_block_index']:x for x in inventory['blocks']}
 for i,pairs in changes.items():
  for old,new in pairs:
   assert old in byid[i]['text'],(doc,i,old)
   replacement_ops.append({'document':doc,'operation':'replace_exact_text_in_block','source_body_block_index':i,
    'source_block_xml_sha256':byid[i]['xml_sha256'],'old_text':old,'new_text':new})

replacement_ops.append({'document':'SI','operation':'replace_plain_paragraph','source_body_block_index':21,
 'source_block_xml_sha256':B[21]['xml_sha256'],
 'new_text':'This Supporting Information follows the derivation from registered geometry and observables (Section S1), through compatible energy, equilibrium and interaction (Section S2), to continuation and finite transitions (Section S3). Parameter interventions and calibrated physical comparisons are separated in Sections S4 and S5. Shared interfaces and complete-unit symmetry are developed in Sections S6 and S7; the distinct five-slit cohort is documented in Section S8. Section S9 distinguishes descending reaction from material-point motion across the registered examples. Section S10 gives the movie and evidence registers. Main equations retain unprefixed numbers; SI equations carry the prefix S.'})

equation_order=[];figure_order=[];table_order=[]
for i in flat:
 t=B[i]['text']
 m=re.search(r'\((S\d+)\)\s*$',t)
 if m and B[i]['omml_count']:equation_order.append(m.group(1))
 m=re.match(r'^Figure\s+(S\d+)\.',t)
 if m:figure_order.append(m.group(1))
 m=re.match(r'^Table\s+(S\d+)\.',t)
 if m:table_order.append(m.group(1))
assert len(equation_order)==64 and len(set(equation_order))==64
assert len(figure_order)==31 and len(set(figure_order))==31
eqmap={old:f'S{i+1}' for i,old in enumerate(equation_order)}
figmap={old:f'S{i+1}' for i,old in enumerate(figure_order)}

def ranges(ids):
 out=[]
 for i in ids:
  if out and out[-1][1]+1==i:out[-1][1]=i
  else:out.append([i,i])
 return out
for s in sections:
 s['source_ranges_in_target_order']=ranges(s['source_block_order'])
 s['blocks']=[{'source_body_block_index':i,'source_paragraph_index':B[i]['paragraph_index'],
   'type':B[i]['type'],'xml_sha256':B[i]['xml_sha256'],'omml_count':B[i]['omml_count'],
   'drawing_count':B[i]['drawing_count'],'text_anchor':B[i]['text'][:180]}
   for i in s['source_block_order']]

plan={'source':SI['source'],'source_sha256':SI['sha256'],'scope':'Reorder every current SI body block exactly once; no scientific paragraph, equation, image or table deleted.',
 'block_index_definition':'Zero-based children of w:body, including w:tbl and final w:sectPr; use current_si_inventory.json. These are not python-docx paragraph indices.',
 'sections':sections,'ordered_source_body_blocks':flat,
 'heading_replacements':[{'source_body_block_index':i,'new_text':f'{num}. {title}','heading_level':level} for i,(num,title,level) in heading_changes.items()],
 'heading_insertions':[{'before_source_body_block_index':i,'new_text':f'{num}. {title}','heading_level':level,'id':num} for num,title,i,level in new_headings],
 'cross_reference_replacements':replacement_ops,
 'equation_number_map':eqmap,'figure_number_map':figmap,'table_number_map':{n:n for n in table_order},
 'old_section_to_new':{
 'S0':['S1.1–S1.4'],'S1':['S1','S2.1–S2.4','S4.2','S5.1'],
 'S2':['S2.5–S2.7','S3.1','S3.4'],'S3':['S5.2','S4.2'],'S4':['S4.1'],
 'S5':['S2.8','S3.2–S3.5'],'S6':['S5.3','S6','S7','S2.7.1','S10'],
 'S7':['S9.2','S2.7.1'],'S8':['S4.2'],'S9':['S5.4'],'S10':['S3.5'],
 'S11':['S8.1'],'S12':['S8.2'],'S13':['S8.3'],'S14':['S8.4'],
 'S15':['S9','S2.7.2'],'S16':['S10.1'],'S17':['S10.2']},
 'preservation_audit':{'source_blocks':len(B),'target_existing_blocks':len(flat),'unique_target_blocks':len(set(flat)),
   'missing':sorted(set(B)-set(flat)),'duplicate':[],'native_math_objects':sum(B[i]['omml_count'] for i in flat),
   'numbered_equations':len(equation_order),'figures':len(figure_order),'drawings':sum(B[i]['drawing_count'] for i in flat),
   'tables':sum(B[i]['type']=='tbl' for i in flat),'scientific_deletions':[]},
 'builder_rules':[
 'Copy/move XML blocks from the same base package so drawing rIds, styles and all relationships remain valid.',
 'Keep the final w:sectPr last. Replace headings only at the listed heading blocks; preserve all other native OMML subtrees.',
 'SI mathematics moves in order: compare the multiset of C14N math hashes, not positional equality. Main equations 1–27 stay in their current order.',
 'Apply figure/equation/section cross-reference changes only in named reference spans and their captions/labels. Never use a bare integer/bracket replacement, which can corrupt spacing vectors such as [17,21,23,18].',
 'Equation and figure renumber maps apply to Main-to-SI references as well as SI internal references. They do not alter shared literature citation numbers.',
 'Store the pre-edit text/hash in the output manifest. New bridge paragraphs are additive. There are no authorized scientific deletions in this plan.',
 'Render every page after building; movement invalidates prior page-level visual QA.']}
(ROOT/'si_reorganization_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
print('Plan coverage PASS:',plan['preservation_audit'])
print('Equation map',eqmap)
print('Figure map',figmap)
