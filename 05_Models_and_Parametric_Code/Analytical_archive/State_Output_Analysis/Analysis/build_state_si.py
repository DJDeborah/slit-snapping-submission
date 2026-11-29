from pathlib import Path
from collections import Counter
from copy import deepcopy
import json,re,hashlib,zipfile,sys
from lxml import etree as E

sys.stdout.reconfigure(encoding='utf-8')
HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'Manuscripts';OUT.mkdir(exist_ok=True)
PLAN=json.loads((HERE/'si_reorganization_plan.json').read_text(encoding='utf-8'))
MAIN=json.loads((HERE/'current_main_inventory.json').read_text(encoding='utf-8'))
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
W='{'+NS['w']+'}'
def sha(x):return hashlib.sha256(x).hexdigest()
def c14(x):return E.tostring(x,method='c14n')
def text(x):return ''.join(x.xpath('.//w:t/text()',namespaces=NS))
def alltext(x):return ''.join(x.xpath('.//w:t/text()|.//m:t/text()',namespaces=NS))
def load(path):
 with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}
src=Path(PLAN['source']);package=load(src)
assert sha(src.read_bytes())==PLAN['source_sha256']
root=E.fromstring(package['word/document.xml']);body=root.find('w:body',NS);original=list(body)
main_package=load(MAIN['source'])
mr=E.fromstring(main_package['word/document.xml']);mb=list(mr.find('w:body',NS))

def span_replace(el,start,end,new):
 nodes=el.xpath('.//w:t',namespaces=NS);offset=0;started=False
 for n in nodes:
  s=n.text or '';lo=offset;hi=lo+len(s);offset=hi
  if hi<=start or lo>=end:continue
  a=max(0,start-lo);b=min(len(s),end-lo)
  n.text=s[:a]+(new if not started else '')+s[b:];started=True
  if n.text.startswith(' ') or n.text.endswith(' '):n.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
 assert started,(start,end,new,text(el))
def replace_exact(el,old,new):
 s=text(el);i=s.find(old);assert i>=0,(old,s)
 span_replace(el,i,i+len(old),new)
def plain(s,style=None):
 p=deepcopy(original[66]);
 for child in list(p):
  if child.tag!=W+'pPr':p.remove(child)
 pp=p.find('w:pPr',NS)
 if pp is None:pp=E.Element(W+'pPr');p.insert(0,pp)
 # Do not inherit explicit breaks or keep flags from another argument block.
 for child in list(pp):
  if child.tag in (W+'pageBreakBefore',W+'keepNext'):pp.remove(child)
 if style:
  ps=pp.find('w:pStyle',NS)
  if ps is None:ps=E.SubElement(pp,W+'pStyle')
  ps.set(W+'val',f'Heading{style}')
  E.SubElement(pp,W+'keepNext')
 r=E.SubElement(p,W+'r');t=E.SubElement(r,W+'t');t.text=s
 return p
def replace_plain(el,s):
 assert not el.xpath('.//m:oMath',namespaces=NS)
 for child in list(el):
  if child.tag!=W+'pPr':el.remove(child)
 E.SubElement(E.SubElement(el,W+'r'),W+'t').text=s

# Additional explanatory bridges connect the previously distributed derivation.
bridges={
 'S2.1':[
 'The registered full terminal model has 29 independent coordinates before closure: eight axial extensions aₑ, eight mean director increments βₑ, nine unconstrained section-director increments and the two coordinates (τᵢ, ϑᵢ) at each of two slits. An axial extension is aₑ=Lₑεₑ. Nodal translations are reconstructed from these variables rather than added as independent unknowns. The two finite endpoint-closure equations reduce the compatible dimension to 27 before contact restrictions. A fixed affine conversion maps the legacy stored coordinates to the physical mean lip rotations and reference-relative openings used below.'
 ],
 'S2.4':[
 'Matrix assembly precedes any relaxation. In the physical coordinates, each constant selector extracts aₑ, βₑ and the adjacent section directors from the same global vector. Its quadratic element matrix follows by twice differentiating the integrated energy in Equation (S8): the axial coefficient is EYAₑ/Lₑ, while the bending block acts on βₑ and the two endpoint directors, before division by E*. The alignment squares and complete direct-opening form are assembled using their own constant coordinate selectors. Each connection is counted once; shared directors are single global unknowns. The archived root potentials are then added to this structural quadratic energy.',
 'The first variation of this assembled energy gives generalized forces, whereas its Hessian gives their incremental change. For a constant linear selector, the local force and matrix are assembled by the transpose selector and its congruence, respectively. A nonlinear local coordinate map requires the additional force-weighted second derivative shown below. In this registered director model the structural energy is quadratic in the physical variables, while finite positional geometry also enters through the nonlinear closure. The closure-multiplier curvature must therefore remain in the Lagrangian Hessian; adding a separate corotational chord-stiffness correction to it would change the model.'
 ],
 'S2.5':[
 'At a fixed imposed U, an admissible virtual perturbation changes the specimen coordinates without changing the input. Stationarity cancels first-order virtual work. The second variation of the Lagrangian is the tangent quadratic form, and one half of this form is the second-order term in the potential expansion. If the columns of Z span the linearized bilateral and strictly active constraints, a compatible perturbation is Z times a reduced coordinate vector; the reduced Hessian is the congruence by Z. This local stability test is distinct from differentiation of an equilibrium path with respect to U.'
 ],
 'S2.6':[
 'Condensation is performed after the finite geometric constraints have been enforced. The internal block must be positive definite for the eliminated state to be a conditional minimum. Nonsingularity alone supports an implicit stationary elimination but does not establish that minimum. All derivative blocks are evaluated at the same registered equilibrium and on the same contact chart. At weak contact the remaining unilateral cone, rather than an unrestricted matrix eigenvalue alone, determines whether a negative direction is feasible.'
 ],
 'S6.1':[
 'The extension from two slits to an assembled chain uses the same compatible-energy construction. Adjacent components share the actual interface translations and rotations; they are not assigned independently clamped end motions. Element and mouth energies are summed on the assembled coordinate graph, after which the external grip conditions and current contact set are imposed. Residual and tangent contributions must be evaluated at this same assembled state. This distinguishes an assembly calculation from superposition of isolated force–displacement curves.',
 'A component may instead be condensed to its retained interface coordinates by minimizing over its internal coordinates on a specified stable branch. The resulting terminal tangent is the Schur complement of that component Hessian. When retained port coordinates are nonlinear functions of the assembly variables, the assembly Hessian additionally contains the port-force-weighted curvature of that map. This representation replaces the resolved component; it is not added to an already resolved copy. The tests below isolate the consequences of a freely adapting interface from those of prescribing an archived interface trajectory.'
 ]}

# Apply the independently audited cohort corrections before changing references.
cohort_file=HERE/'Main_SI_Cohort_Paragraph_Replacements.json'
cohort_applied=[]
if cohort_file.exists():
 for op in json.loads(cohort_file.read_text(encoding='utf-8'))['replacements']:
  if op['document']!='SI':continue
  matches=[(i,e) for i,e in enumerate(original) if text(e)==op['old_text']]
  assert len(matches)==1,op['anchor']
  i,e=matches[0];replace_plain(e,op['new_text']);cohort_applied.append({'source_si_block':i,'reason':op['reason']})

# Existing references are changed only in named spans. Ordered physical arrays
# and literature brackets are not candidates for replacement.
for op in PLAN['cross_reference_replacements']:
 if op['document']!='SI':continue
 el=original[op['source_body_block_index']]
 if op['operation']=='replace_plain_paragraph':replace_plain(el,op['new_text'])
 else:replace_exact(el,op['old_text'],op['new_text'])
# A mixed Main/SI reference list does not begin with S and is intentionally
# outside the generic SI-reference parser. Resolve it explicitly.
replace_exact(original[15],'Equations (16) and (S40)','Equation (S40)')
for h in PLAN['heading_replacements']:
 el=original[h['source_body_block_index']];replace_plain(el,h['new_text'])
 pp=el.find('w:pPr',NS)
 if pp is None:pp=E.Element(W+'pPr');el.insert(0,pp)
 ps=pp.find('w:pStyle',NS)
 if ps is None:ps=E.SubElement(pp,W+'pStyle')
 ps.set(W+'val',f'Heading{h["heading_level"]}')

# Preserve the three Main equations that would otherwise lose their exact form
# when Main is condensed. Their native OMML is copied, not reconstructed.
transfers=[{'main_old':'4','main_block':23,'after_si_block':82,'key':'M4','intro':'The chord rotation increment and the separate lip–section mismatch are defined explicitly by'},
 {'main_old':'10','main_block':38,'after_si_block':120,'key':'M10','intro':'Equivalently, the total differential of the relaxed opening resistance at a fixed contact chart is'},
 {'main_old':'12','main_block':44,'after_si_block':240,'key':'M12','intro':'After carrier relaxation, the same branch formula specializes to the actually open slit coordinates O. The derivatives of xᵢ below are taken after that internal relaxation, with contacting openings fixed:'}]

# Import the three complete source figures that are condensed in Main. The
# image bytes are unchanged; relationships and drawing IDs belong to this SI.
figtransfers=[
 {'main_old':'5','image_block':85,'caption_block':86,'after_si_block':255,'key':'S105'},
 {'main_old':'4','image_block':63,'caption_block':64,'after_si_block':247,'key':'S104'},
 {'main_old':'2','image_block':48,'caption_block':49,'after_si_block':357,'key':'S102'},
 {'main_old':'8','image_block':120,'caption_block':121,'after_si_block':357,'key':'S108'}]
REL='http://schemas.openxmlformats.org/package/2006/relationships'
RNS='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
rels=E.fromstring(package['word/_rels/document.xml.rels'])
mrels=E.fromstring(main_package['word/_rels/document.xml.rels'])
main_rels={x.get('Id'):x for x in mrels}
next_rid=max(int(x.get('Id')[3:]) for x in rels if x.get('Id','').startswith('rId'))+1
imported_figs={};image_imports=[]
for tr in figtransfers:
 im=deepcopy(mb[tr['image_block']]);cap=deepcopy(mb[tr['caption_block']])
 replace_exact(cap,'Figure '+tr['main_old']+'.','Figure '+tr['key']+'.')
 if tr['main_old']=='2':replace_exact(cap,'Sections S2, S5 and S7','Sections S2.5, S3.4 and S9.2')
 if tr['main_old']=='8':replace_exact(cap,'Section S15','Section S9')
 if tr['main_old']=='5':replace_exact(cap,'Section S5','Section S3')
 for el in im.iter():
  for attr in ('embed','link'):
   key='{'+RNS+'}'+attr
   if key not in el.attrib:continue
   oldid=el.get(key);rel=main_rels[oldid]
   assert rel.get('TargetMode')!='External'
   target=rel.get('Target');source_name='word/'+target
   new_target='media/preserved_main_'+tr['main_old']+'_'+Path(target).name
   package['word/'+new_target]=main_package[source_name]
   newid='rId'+str(next_rid);next_rid+=1
   newrel=deepcopy(rel);newrel.set('Id',newid);newrel.set('Target',new_target);rels.append(newrel);el.set(key,newid)
   image_imports.append({'old_main_figure':tr['main_old'],'source':source_name,'new_target':new_target,'image_sha256':sha(main_package[source_name])})
 # Word expects drawing nonvisual IDs to be unique within the combined document.
 for el in im.iter():
  if E.QName(el).localname=='docPr':el.set('id',str(9000+int(tr['main_old'])));el.set('name','Preserved Main Figure '+tr['main_old'])
 imported_figs[tr['key']]=(im,cap)
package['word/_rels/document.xml.rels']=E.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
recovered_path=HERE/'recovered_multislit_si_insertions.json'
recovered=json.loads(recovered_path.read_text(encoding='utf-8')) if recovered_path.exists() else None
if recovered:
 recovered=deepcopy(recovered)
 recovered['paragraphs'][0]+=' Its reference-relative opening is denoted ϑ in the present notation (θ in that archive), while the contact-zero coordinate remains θ=ϑ−ϑᶜ. O3 names a four-slit configuration rather than the number of slits.'
 recovered['paragraphs'][1]=recovered['paragraphs'][1].replace('with axial coefficient EA/L and bending block (EI/L)[[4,2],[2,4]].','with axial coefficient EA/L and rotational diagonal and off-diagonal coefficients 4EI/L and 2EI/L, respectively.').replace('E0=33.539877 MPa','33.539877 MPa')
 recovered['paragraphs'][1]+=' The generalized force and complete element tangent follow Equation (S6) with these finite-chord deformation measures, before the compatibility and contact terms are applied.'
 recovered['paragraphs'][3]=recovered['paragraphs'][3].replace('These are model-local instability results, not native FEM eigenmode validation.', 'In contrast, the RRL–TcBr S3 release at U=1.504484 mm retains a positive released stiffness of 0.148524 N/mm, compared with 0.382237 N/mm before release; contact release therefore need not trigger instability. These are model-local stability results, not native FEM eigenmode validation.').replace('In the separately identified four-slit O3 model,','In the separately identified four-slit O3 model, whose effective reference geometry was selected retrospectively,')
ins={}
for h in PLAN['heading_insertions']:ins.setdefault(h['before_source_body_block_index'],[]).append(h)
result=[];origins=[]
heading_replacements={x['source_body_block_index']:x for x in PLAN['heading_replacements']}
for i in PLAN['ordered_source_body_blocks']:
 for h in ins.get(i,[]):
  result.append(plain(h['new_text'],h['heading_level']));origins.append({'new_heading':h['id']})
  for s in bridges.get(h['id'],[]):result.append(plain(s));origins.append({'new_bridge':h['id']})
 result.append(original[i]);origins.append({'source_si_block':i})
 if i in heading_replacements:
  hid=heading_replacements[i]['new_text'].split('.')[0]
  # S2.5 and S2.6 need exact full subsection keys.
  hid=heading_replacements[i]['new_text'].split(' ',1)[0].rstrip('.')
  for s in bridges.get(hid,[]):result.append(plain(s));origins.append({'new_bridge':hid})
 for tr in transfers:
  if tr['after_si_block']!=i:continue
  result.append(plain(tr['intro']));origins.append({'transfer_intro':tr['key']})
  p=deepcopy(mb[tr['main_block']]);replace_exact(p,'('+tr['main_old']+')','('+tr['key']+')')
  result.append(p);origins.append({'source_main_block':tr['main_block'],'key':tr['key']})
 for tr in figtransfers:
  if tr['after_si_block']!=i:continue
  im,cap=imported_figs[tr['key']]
  result.extend([im,cap]);origins.extend([{'source_main_figure':tr['main_old'],'part':'image'},{'source_main_figure':tr['main_old'],'part':'caption'}])
 if i==229 and recovered:
  result.append(plain('S6.3. '+recovered['heading'],2));origins.append({'new_heading':'S6.3'})
  for n,s in enumerate(recovered['paragraphs']):
   result.append(plain(s));origins.append({'recovered_multislit_paragraph':n,'source_register':str(recovered_path)})

# Derive final equation and figure numbering from their actual target order.
eqmap={};figmap={};equation_paragraphs=[]
for el,origin in zip(result,origins):
 if el.xpath('.//m:oMath',namespaces=NS):
  m=re.search(r'\((S\d+|M\d+)\)\s*$',text(el))
  if m:eqmap[m.group(1)]=f'S{len(eqmap)+1}';equation_paragraphs.append((el,m.group(1)))
 m=re.match(r'Figure (S\d+)\.',text(el))
 if m:figmap[m.group(1)]=f'S{len(figmap)+1}'
assert len(eqmap)==67 and len(figmap)==35

def refs_transform(s,kind,mapping):
 # Match a named reference list, including mixed parenthesis conventions.
 pattern=rf'\b({kind}s?\s+)((?:\(?S\d+\)?[a-z]?(?:[–-][a-z])?)(?:(?:\s*[–-]\s*|\s*,\s*|\s+and\s+)\(?S?\d+\)?[a-z]?(?:[–-][a-z])?)*)'
 def sub(m):
  raw=m.group(2)
  # Expand numerical ranges before renumbering; a reordered set is not a new range.
  raw=re.sub(r'\(?S(\d+)\)?\s*[–-]\s*\(?S?(\d+)\)?',lambda q:', '.join('S'+str(n) for n in range(int(q[1]),int(q[2])+1)),raw)
  return m.group(1)+re.sub(r'S\d+',lambda q:mapping[q[0]],raw)
 return re.sub(pattern,sub,s)

reference_changes=[]
for idx,el in enumerate(result):
 # Number labels are handled separately; references inside OMML are immutable.
 before=text(el);after=refs_transform(refs_transform(before,'Equation',eqmap),'Figure',figmap)
 if before!=after:
  # Use each regex span in reverse to preserve run formatting and math positions.
  import difflib
  for tag,a,b,c,d in reversed(list(difflib.SequenceMatcher(None,before,after,autojunk=False).get_opcodes())):
   if tag!='equal':
    if a==b:
     # zero-width additions are safely attached to an adjacent character
     if a<len(before):span_replace(el,a,a+1,after[c:d]+before[a])
     else:span_replace(el,a-1,a,before[a-1]+after[c:d])
    else:span_replace(el,a,b,after[c:d])
  reference_changes.append({'target_block':idx,'before':before,'after':after})
for el,old in equation_paragraphs:
 replace_exact(el,'('+old+')','('+eqmap[old]+')')

# Replace old Main equation references that are now fully contained in SI.
# Other Main numbering is intentionally left for the root's final crosswalk.
main_equation_to_si={'2':eqmap['S7'],'3':eqmap['S8'],'4':eqmap['M4'],'8':eqmap['S23'],'10':eqmap['M10'],'12':eqmap['M12']}
for el in result:
 s=text(el)
 for old,new in main_equation_to_si.items():
  for form in ('Main Equation ('+old+')','Main Equation '+old):
   if form in text(el):replace_exact(el,form,'Equation ('+new+')')

for child in list(body):body.remove(child)
for el in result:body.append(el)
assert body[-1].tag==W+'sectPr'
package['word/document.xml']=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
dest=OUT/'State_Based_Supporting_Information_20261021.docx'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
 for n,data in package.items():z.writestr(n,data)

before_root=E.fromstring(load(src)['word/document.xml'])
base_math=Counter(sha(c14(m)) for m in before_root.xpath('//m:oMath',namespaces=NS))
out_math=Counter(sha(c14(m)) for m in root.xpath('//m:oMath',namespaces=NS))
trans_math=Counter(sha(c14(m)) for tr in transfers for m in mb[tr['main_block']].xpath('.//m:oMath',namespaces=NS))
assert not base_math-out_math
def exhash(m):return sha(E.tostring(m,method='c14n',exclusive=True))
base_ex=Counter(exhash(m) for m in before_root.xpath('//m:oMath',namespaces=NS))
out_ex=Counter(exhash(m) for m in root.xpath('//m:oMath',namespaces=NS))
transfer_ex=Counter(exhash(m) for tr in transfers for m in mb[tr['main_block']].xpath('.//m:oMath',namespaces=NS))
# Main and SI have different unused namespace declarations. Exclusive C14N
# removes only that inherited declaration noise for cross-document transfers.
assert out_ex==base_ex+transfer_ex
assert not Counter(sha(c14(x)) for x in before_root.xpath('//w:drawing',namespaces=NS))-Counter(sha(c14(x)) for x in root.xpath('//w:drawing',namespaces=NS))
assert Counter(sha(c14(x)) for x in before_root.xpath('//w:tbl',namespaces=NS))==Counter(sha(c14(x)) for x in root.xpath('//w:tbl',namespaces=NS))
all_source=[x['source_si_block'] for x in origins if 'source_si_block'in x]
assert Counter(all_source)==Counter(range(400))
oldvec=re.findall(r'\[(?:\d+\s*,\s*){2,}\d+\]',alltext(before_root))
newvec=re.findall(r'\[(?:\d+\s*,\s*){2,}\d+\]',alltext(root))
assert Counter(oldvec)==Counter(newvec),(Counter(oldvec)-Counter(newvec),Counter(newvec)-Counter(oldvec))
manifest={'source':str(src),'source_sha256':sha(src.read_bytes()),'output':str(dest),'output_sha256':sha(dest.read_bytes()),
 'equation_number_map':{k:v for k,v in eqmap.items() if k.startswith('S')},'transferred_main_equations':{t['main_old']:eqmap[t['key']] for t in transfers},
 'figure_number_map':{k:v for k,v in figmap.items() if int(k[1:])<100},'transferred_main_figures':{t['main_old']:figmap[t['key']] for t in figtransfers},'image_imports':image_imports,'old_section_to_new':PLAN['old_section_to_new'],'origins':origins,'bridges':bridges,
 'reference_changes':reference_changes,'main_equation_to_si_references':main_equation_to_si,'cohort_corrections':cohort_applied,'recovered_multislit_insertion':recovered,
 'audit':{'source_blocks_preserved_exactly_once':True,'scientific_deletions':[],'source_native_math':sum(base_math.values()),'new_native_math':sum(out_math.values()),'math_multiset_preserved':True,'added_native_math':sum(trans_math.values()),'numbered_equations':len(eqmap),'figures':len(figmap),'drawing_multiset_preserved':True,'added_complete_main_figures':len(figtransfers),'table_multiset_preserved':True,'physical_spacing_vectors_unchanged':True,'requires_full_render':True}}
(HERE/'si_build_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(HERE/'state_si_text.txt').write_text('\n\n'.join(f'[{i}] {alltext(e)}' for i,e in enumerate(result)),encoding='utf-8')
print(json.dumps({k:manifest[k] for k in ['output','output_sha256','audit','equation_number_map','transferred_main_equations','figure_number_map']},ensure_ascii=False,indent=2))
