"""Apply the final six-figure Main crosswalk to the restructured SI.

Run build_state_si.py first. This edits text nodes only, never native math,
ordered physical arrays, tables, images or literature citation brackets.
"""
from pathlib import Path
from collections import Counter
from lxml import etree as E
import json,re,zipfile,hashlib,sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1];A=ROOT/'Analysis'
mf=A/'si_build_manifest.json';manifest=json.loads(mf.read_text(encoding='utf-8'))
path=Path(manifest['output']);before_hash=hashlib.sha256(path.read_bytes()).hexdigest()
assert before_hash==manifest['output_sha256'],'Rebuild before reapplying, or resolve an intervening edit.'
with zipfile.ZipFile(path)as z:package={n:z.read(n) for n in z.namelist()}
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
r=E.fromstring(package['word/document.xml']);body=r.find('w:body',NS);blocks=list(body)
origin={x['source_si_block']:i for i,x in enumerate(manifest['origins']) if 'source_si_block'in x}
def txt(e):return ''.join(e.xpath('.//w:t/text()',namespaces=NS))
def h(e):return hashlib.sha256(E.tostring(e,method='c14n')).hexdigest()
math_before=Counter(h(e) for e in r.xpath('//m:oMath',namespaces=NS))
draw_before=Counter(h(e) for e in r.xpath('//w:drawing',namespaces=NS))
tables_before=Counter(h(e) for e in r.xpath('//w:tbl',namespaces=NS))
vectors_before=Counter(re.findall(r'\[(?:\d+\s*,\s*){2,}\d+\]',txt(r)))
edits=[]
def replace(el,old,new,source=None):
 s=txt(el);assert s.count(old)==1,(source,old,s)
 start=s.index(old);end=start+len(old);offset=0;done=False
 for n in el.xpath('.//w:t',namespaces=NS):
  v=n.text or '';lo=offset;hi=lo+len(v);offset=hi
  if hi<=start or lo>=end:continue
  a=max(0,start-lo);b=min(len(v),end-lo)
  n.text=v[:a]+(new if not done else '')+v[b:];done=True
  if n.text.startswith(' ')or n.text.endswith(' '):n.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
 assert done
 edits.append({'source_si_block':source,'old_text':old,'new_text':new})
def op(i,old,new):replace(blocks[origin[i]],old,new,i)

# Explicit semantic references. New Main energy/symmetry figures contain
# different selections, so a numerical replacement alone would be incorrect.
full_energy=manifest['transferred_main_figures']['5']
full_parameter=manifest['transferred_main_figures']['4']
full_release=manifest['transferred_main_figures']['2']
full_assemblies=manifest['transferred_main_figures']['8']
op(94,'Main Figure 1 supplies','Main Figure 1a,b supplies')
op(91,'Main Figure 1 defines','Main Figure 1a,b defines')
op(107,'Main Figure 2a,b','Main Figure 1d,e')
op(182,'Main Figure 5a–c shows the three N2/N3 channels; Figure S3 adds the two N4 channels, each continued beyond B. Its accompanying sections identify the same stationary states.',
 f'Main Figure 3 pairs the N2-second, N3-first and selected N4-first profiles with their source, saddle and candidate configurations. Figure {full_energy} retains all three original N2/N3 profiles and the loading-dependent landscapes; Figure S3 retains the two N4 channels, each continued beyond B. The accompanying sections identify the same stationary states.')
op(183,'For the N2-first, N2-second and N3-first channels in Main Figure 5a–c,',f'For the archived N2-first, N2-second and N3-first channels in Figure {full_energy}a–c,')
op(189,'Main Figure 5 supplies the three N2/N3 profiles and loading-dependent landscapes.',f'Figure {full_energy} retains the three N2/N3 profiles and loading-dependent landscapes. Main Figure 3 pairs the selected N2-second, N3-first and N4-first profiles with their actual stationary configurations.')
op(195,'the diamonds in Figure 5 identify those checks',f'the diamonds in Figure {full_energy}d–i identify those checks')
op(197,'Main Figure 5b,c','Main Figure 3b,d')
op(170,'Main Figure 5b','Main Figure 3a,b')
op(141,'Main Figure 4 therefore separates the event maps from the continuum width slices.',f'Figure {full_parameter} retains the complete event maps and the separate continuum width slices. Main Figure 2e,f selects the neck-width maps alongside the physical-terminal comparisons.')
op(146,'Main Figure 4e,f',f'Figure {full_parameter}e,f')
op(131,'Figure 3a–d','Main Figure 2a–d')
op(137,'Main Figure 3 shows','Main Figure 2a–d shows')
op(219,'Specimen 16 supplies Main Figure 6b at native frames 0, 100, 600 and 1342.',
 'The archived specimen-16 configuration sequence uses native frames 0, 100, 600 and 1342; its head histories and provisional FEM overlay are retained here. This physical record is separate from the complete-terminal-edge numerical symmetry family in Main Figure 4.')
op(213,'A separate archived clamped–clamped sixteen-case complete-unit calculation gives a smaller within-orbit force discrepancy under its own protocol and force scale.',
 'The archived clamped–clamped sixteen-case complete-unit calculation shown in Main Figure 4 has a native initial bounding height of 83.6302 mm and its own material, loading protocol and force scale.')
op(213,'It belongs to the independently registered higher-force archive and is not pooled with the curves of Main Figure 6 or the preceding continuation residuals.',
 f'This is the statistic for the numerical cohort plotted in Main Figure 4, whose native peak forces are approximately 39–223 N. It is not pooled with the separate 220-mm RR/RL demonstration matrices in Figure {manifest["figure_number_map"]["S7"]} or with the preceding continuation residuals.')
op(217,'Equal letters across families do not identify their energies.',
 'Equal letters across families do not identify their energies. This 220-mm RR/RL demonstration atlas is distinct from the 83.6302-mm, sixteen-case CC cohort plotted in Main Figure 4.')
op(329,'Main Figure 2','Main Figure 6a,b')
op(243,'The main force and mean-mouth histories and both-slit enlargements remain in Figure 2.',
 f'Main Figure 6a,b connects force and mean-mouth transport with the registered material-point motion. Figure {full_release} retains the complete force and mouth histories together with both-slit enlargements.')
op(331,'Main Figure 8a','Main Figure 6c')
op(331,'Main Figure 8b','Main Figure 6d')
op(332,'Main Figure 8a,b','Main Figure 6c,d')
op(343,'Main Figure 8c,d',f'Figure {full_assemblies}c,d')
op(357,'Main Figure 2','Main Figure 6a,b')

# All retained Main equation identifiers are now unambiguous.
eqmap={1:1,5:2,6:3,7:4,9:5,11:6,13:7,15:8,17:9,18:10,21:11,23:12,24:13,26:14,27:15,25:16}
for i,el in enumerate(blocks):
 s=txt(el)
 matches=list(re.finditer(r'\bMain Equation\s*\((\d+)\)',s))
 for m in reversed(matches):
  old=int(m[1]);assert old in eqmap,(i,old,s)
  new='Main Equation ('+str(eqmap[old])+')'
  if m[0]!=new:replace(el,m[0],new)
op(350,'Equation (11)','Main Equation (6)')

math_after=Counter(h(e) for e in r.xpath('//m:oMath',namespaces=NS))
assert math_before==math_after
assert draw_before==Counter(h(e) for e in r.xpath('//w:drawing',namespaces=NS))
assert tables_before==Counter(h(e) for e in r.xpath('//w:tbl',namespaces=NS))
assert vectors_before==Counter(re.findall(r'\[(?:\d+\s*,\s*){2,}\d+\]',txt(r)))
texts=[''.join(b.xpath('.//w:t/text()|.//m:t/text()',namespaces=NS)) for b in blocks]
eqs=[int(x) for t in texts for x in re.findall(r'\(S(\d+)\)\s*$',t)]
figs=[int(x) for t in texts for x in re.findall(r'^Figure S(\d+)\.',t)]
assert eqs==list(range(1,68));assert figs==list(range(1,36))
refs=[]
for i,e in enumerate(blocks):
 t=txt(e)
 if re.search(r'\b(?:Main )?(?:Equation|Figure)s?\s+\(?\d+',t):
  refs.append({'target_body_block_index':i,'origin':manifest['origins'][i],'text':t})
assert not re.search(r'\bMain Figure (?:7|8)\b','\n'.join(texts))
assert not re.search(r'\bFigure 5[a-z]\b','\n'.join(texts))
package['word/document.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as z:
 for n,v in package.items():z.writestr(n,v)
after_hash=hashlib.sha256(path.read_bytes()).hexdigest()
manifest['before_main_crossrefs_sha256']=before_hash
manifest['output_sha256']=after_hash
manifest['main_crossref_update']={'script':str(Path(__file__)),'main_equation_map':eqmap,'edits':edits,'native_math_unchanged':True,'drawing_multiset_unchanged':True,'table_multiset_unchanged':True,'ordered_arrays_unchanged':True}
mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
audit={'source_sha256':before_hash,'output_sha256':after_hash,'edits':edits,'main_reference_paragraphs':refs,'equations_in_reading_order':eqs,'figures_in_reading_order':figs,'native_math_count':sum(math_after.values()),'all_native_math_unchanged':True,'all_drawings_unchanged':True,'all_tables_unchanged':True,'all_ordered_arrays_unchanged':True,'status':'SI Main cross-references updated semantically. Full visual QA remains required.'}
(A/'SI_final_crossref_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
(A/'SI_remaining_Main_crossrefs.json').write_text(json.dumps({'source_sha256':after_hash,'entries':refs},ensure_ascii=False,indent=2),encoding='utf-8')
(A/'state_si_text.txt').write_text('\n\n'.join(f'[{i}] {t}'for i,t in enumerate(texts)),encoding='utf-8')
print(json.dumps({'output_sha256':after_hash,'equations':len(eqs),'figures':len(figs),'text_edits':len(edits),'native_math_count':sum(math_after.values()),'main_reference_paragraphs':len(refs),'transferred_main_figures':manifest['transferred_main_figures']},indent=2))
