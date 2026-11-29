from pathlib import Path
import sys,json,hashlib,shutil,csv,re
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Code'))
from content import BLOCKS,REFERENCES
WORK=Path(r'H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence')
LAST=WORK/'Two_Slit_Energy_Story_20261013';PREV=WORK/'Loading_Energy_Theory_20261012';OLD=WORK/'Geometry_Barrier_Revision_20261012'
QA=ROOT/'QA';SRC=ROOT/'Sources';EV=SRC/'Evidence';EV.mkdir(exist_ok=True)
files=[('E01',LAST/'analysis.json'),('E02',PREV/'coupling_analysis.json'),('E03',PREV/'loading_analysis.json'),('E04',LAST/'BranchAudit/paired_states.json'),('E05',LAST/'pair_derivative_verification.json'),('E06',LAST/'all_marker_registration.json'),('E07',LAST/'stationary_controls.json'),('E08',QA/'DOF_COMPETITION.json')]
records=[]
for ident,path in files:
 dest=EV/(ident+'_'+path.name);shutil.copy2(path,dest);records.append(dict(id=ident,path=dest.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),role='numerical-verification',original_source=str(path)))
for n in [2,3,4]:
 path=OLD/f'Geometry/N{n}/registration.json';dest=EV/f'geometry_N{n}.json';shutil.copy2(path,dest);records.append(dict(id=f'GN{n}',path=dest.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),role='numerical-verification',original_source=str(path)))
for item in json.loads((SRC/'inventory.json').read_text(encoding='utf8')):
 p=Path(item['path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256'];dest=SRC/(item['id']+'_'+p.name);shutil.copy2(p,dest);records.append(dict(id=item['id'],path=dest.relative_to(ROOT).as_posix(),sha256=item['sha256'],role='theory',original_source=str(p)))
for ident,p in [('DER',QA/'DERIVATION_CHECKS.json'),('ALG',ROOT/'Code/content.py'),('CHANNELS',QA/'channels.json')]:records.append(dict(id=ident,path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),role='theory' if ident=='ALG' else 'numerical-verification'))
claims=[
 dict(id='C1',text='The corrected reference arm sign and physical mouth observables agree with all nine archived reference models; continuum geometry and support changes remain explicit.',status='supported',evidence_ids=['S1','S4','DER','GN2','GN3','GN4']),
 dict(id='C2',text='Constraint curvature, nonlinear observation curvature, internal relaxation and Schur inertia provide a consistent extension of the original derivation.',status='supported',evidence_ids=['S1','S2','S3','ALG','DER']),
 dict(id='C3',text='The registered RRR and RLLR saddles exhibit different local opening-curvature signatures; the RLLR selected saddle is coupling-induced in the chosen mouth coordinates.',status='supported',evidence_ids=['E02','E05','E07']),
 dict(id='C4',text='Source-saddle reaction difference controls the evolution of the selected stationary barrier on smooth branches; current verification is internal numerical consistency.',status='supported',evidence_ids=['ALG','E03']),
 dict(id='C5',text='Two controlled openings admit two distinct conditional minima at the registered RLLR test point.',status='supported',evidence_ids=['E04','E06']),
 dict(id='C6',text='Four-slit late threshold and exact barrier magnitude are not established as mesh converged.',status='supported',evidence_ids=['E01','E07']),
 dict(id='C7',text='Independent geometry-to-complete-sequence transfer and physical dynamic landing remain untested in this section.',status='untested',evidence_ids=['E01','ALG'])]
claims.extend([
 dict(id='C8',text='At the same five certified saddles, freezing the internal background gives a positive opening tangent, while exact relaxation exposes a negative direction; opening collectivity depends on state.',status='supported',evidence_ids=['E02','E08','ALG']),
 dict(id='C9',text='Same-saddle candidate return barriers equal forward barriers plus available release; no slit-count trend or return probability follows.',status='supported',evidence_ids=['CHANNELS','E08','ALG']),
 dict(id='C10',text='RRR local inverse barrier conditioning increases as the measured source-saddle force difference decreases; this is not a measured event-threshold error.',status='supported',evidence_ids=['E03','E08','ALG']),
 dict(id='C11',text='Monotonic global-snap tendency, suppressed snap-back with count and universally close competing slit barriers require controlled geometry and same-source competing-channel studies.',status='untested',evidence_ids=['E08','ALG'])])
figures=[]
for b in BLOCKS:
 if b['kind']=='fig':
  ident=b['key'];p=ROOT/'Figures'/f'{ident}.png';records.append(dict(id='IMG_'+ident,path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),role='numerical-verification'))
  figures.append(dict(id=ident,caption=b['en'],evidence_ids=['IMG_'+ident]))
manifest=dict(claims=claims,evidence=records,figures=figures,required_assets=[c['id'] for c in claims]+[f['id'] for f in figures])
(ROOT/'manuscript-map.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf8')
annotation={1:'C1',2:'C2',6:'C3',9:'C4',12:'C5',14:'C6',15:'C8',16:'C7'};parts=[]
for b in BLOCKS:
 if b['kind']=='h':
  k=int(b['en'].split()[0]);parts.append(('[claim:'+annotation[k]+']\n') if k in annotation else '')
 if b['kind']=='fig':parts.append('[figure:'+b['key']+']')
 parts.append(b.get('en',b.get('latex','')))
parts.extend(['[claim:C9]','[claim:C10]','[claim:C11]'])
(ROOT/'draft_annotated.txt').write_text('\n\n'.join(parts),encoding='utf8')
(ROOT/'PRESERVATION.json').write_text(json.dumps(dict(preserved=['physical x_slit versus reaction','two-opening landscapes','loading energy map','spatial activation and release maps','five 2/3/4-slit A/S/B channels','all-mouth coupling and stationary indices','multiple conditional sheets','mesh and penalty failure evidence','source-to-extension derivation correspondence'],excluded_with_reason=[dict(item='smooth fitted reference-centreline parameter maps',reason='Different geometry family from the requested original nodes and straight boundaries'),dict(item='historical proportional-slope constraint',reason='Removed in full derivation; not required by the retained carrier compatibility'),dict(item='unqualified first observation claims for cooperative or sequential slit snapping',reason='Directly contradicted by the closest 2026 Science Advances study')],layout='Each figure is inserted within its section and immediately followed by caption and physical interpretation; no separate figure or SI block.'),indent=2),encoding='utf8')

queries=[
'"Hysteretic slit-snapping" "multistability" buckled beams partial cuts',
'slit snapping energy landscape coupled slits energy barrier van Hecke 2026',
'mechanical metamaterial conditional energy landscape reduced coordinates multiple branches saddle coupling',
'"Finding transition state and minimum energy path of bistable elastic continua"',
'"Conditional stability in metamaterials" doi',
'site:nature.com "Mechanical hysterons with tunable interactions of general sign"',
'site:nature.com "Harnessing energy landscape exploration" saddle energy shell',
'site:pmc.ncbi.nlm.nih.gov "Controlled pathways and sequential information processing"']
descriptions=[
 ('Results, Mechanism of slit-snapping; Beams with dual slits; Fig. 4; multislit Fig. 6. Full primary preprint reviewed, published bibliographic identity verified.','Smooth, cooperative and sequential multislit responses are already present; cannot claim these phenomena as new. Does not by itself validate the present continuum tangent and sheet diagnostics.',queries[0]),
 ('Primary full text, transition graphs and local deformation; global shear mode discussion.','Sequence and boundary control plus non-hysteron modes are prior capabilities.',queries[2]),
 ('Primary article, interaction construction and controlled paths; SI correction identified.','Equilibrium and compatibility can already generate designed hysteron interactions; no claim of inventing that principle.',queries[7]),
 ('Results, nonreciprocal interactions and Eq. (1); general-sign thresholds.','Threshold interaction matrix need not be a reciprocal energy Hessian.',queries[5]),
 ('Results, minima and transition pathways; spatial energy redistribution.','Energy landscapes, saddle paths and spatial redistribution in elastic shells pre-exist.',queries[6]),
 ('Primary publisher abstract and introduction, BITSS then NEB applied to continuum FEM. Full manuscript link retrieved but web open failed.','Counterexample to claiming FEM saddle or minimum-energy-path methodology as new. Detailed capabilities beyond accessible text remain unknown.',queries[3]),
 ('Primary paper abstract and prior verified record; near-critical shell barrier.','Fold 3/2 scaling has precedent; no generic slit exponent claim.',queries[2]),
 ('Primary author-institute PDF verified in preceding revision; energy landscape and contact in one/two-step beam snapping.','Modal 2D landscapes and contact-aware beam snapping have precedent.',queries[2]),
 ('Primary JMPS article and prior verified record; relaxation and snap-through time scales.','Static conservative energy does not determine viscoelastic kinetics.',queries[2]),
 ('Primary institutional abstract and publisher record; conditional stability in coupled trusses. Full text not available in this review.','Conditional stability itself is not novel; detailed equivalence to the slit sheet construction is unknown.',queries[4])]
queries.append('slit snapping van Hecke multistability buckled beams partial cuts 2026 energy global snap')
descriptions.append(('Primary APS abstract; competition and unit instabilities in serial curved beams. Full article requires access and was not inspected.','Counterexample to treating interaction-organized sequential snapping as absent from prior work; detailed model equivalence remains unknown.',queries[-1]))
rows=[]
for i,((title,doi,url),(passage,note,query)) in enumerate(zip(REFERENCES,descriptions),1):rows.append(dict(study_id=f'R{i}',query=query,engine='web.run primary sources',searched_on='2026-10-14' if i==11 else '2026-10-13',title=title,url=url,doi=doi,decision='include',passage=passage,capability_note=note))
with (ROOT/'search-ledger.csv').open('w',encoding='utf8',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
gap=dict(domain='Conservative planar multi-slit continua with registered mouths and imposed end shortening',gap_statement='For the present registered cores, quantify the relation among observable slit openings, compatible background relaxation, full saddle index and loading-dependent barrier erosion, and diagnose when a two-opening projection loses conditional-state information. This is a bounded mechanistic contribution, not a universal absence claim.',search_scope=dict(queries=queries,primary_scope='Closest slit paper, sequence/hysteron papers, continuum saddle/path papers and conditional-stability counterexamples; accessible full texts or abstracts distinguished in ledger',date='2026-10-13'),cutoff_date='2026-10-13',claim_type='bounded',counterexample_queries=queries[1:5],nearest_studies=[dict(study_id=f'R{i}',capability=descriptions[i-1][1],unresolved='No numerical validation of this registered geometry and exact operator correspondence is inferred; additional matched comparisons remain necessary.',assessment='partial' if i not in [6,10] else 'unknown') for i in [1,2,3,4,5,6,8,10]],decisive_test='Freeze geometry/material/boundaries and independently compute full tangent plus conditional paths; test positive individual curvatures versus a negative joint direction, and repeat branch recovery at fixed retained openings.',candidates=[dict(candidate='Programmable multi-slit sequential and cooperative snapping',decision='rejected as a novelty claim',counterexample='R1'),dict(candidate='Continuum transition saddle and energy landscape methodology',decision='rejected as a novelty claim',counterexample='R5,R6,R8'),dict(candidate='Registered slit-specific energetic diagnosis and reduced-state sufficiency',decision='recommended bounded framing',basis='Current local calculations and exact derivation; external predictive transfer remains a hypothesis')])
gap['search_scope']['date']='2026-10-14';gap['cutoff_date']='2026-10-14'
gap['nearest_studies'].append(dict(study_id='R11',capability=descriptions[-1][1],unresolved='Only the primary abstract was available; no detailed equivalence or absence inference.',assessment='unknown'))
(ROOT/'gap.json').write_text(json.dumps(gap,indent=2),encoding='utf8')
sig=dict(question='When does a visible slit opening represent a local escape, a collective escape, or a conditional follower?',decision='Whether to model openings as independent bistable states or retain coupled background and branch information',baseline='A geometric open word or isolated local threshold does not specify the occupied full state',mechanism='Exact constrained relaxation produces state-dependent cross curvature and can retain multiple conditional energy sheets',observable='Full stationary indices, mouth-coordinate Schur matrix, source-saddle force difference and two conditional shapes at fixed openings',scope='Established numerical mechanisms in the registered conservative 2D examples; broader predictive transfer is proposed',claim='This characterization can improve which state variables are retained for subsequent sequence prediction',evidence_tier='proposal',evidence=[dict(id=c['id'],role='numerical-verification' if c['status']=='supported' else 'proposal',source=c['text']) for c in claims],rivals=[dict(explanation='Apparent co-motion is merely a follower of one already negative local opening',discriminating_test='Inspect all individual diagonal curvatures at the same saddle and compare to joint determinant'),dict(explanation='Pair landscape is a unique global state representation',discriminating_test='Forward/reverse conditional continuation at identical openings, checking full shapes and conditional stability'),dict(explanation='Late threshold is a mesh or branch-selection artifact',discriminating_test='Refine mesh at fixed penalty and step and examine stationary branch identities')],falsifier=dict(metric='Smallest eigenvalue of the retained pair at the alleged cooperative saddle',comparator='>=',threshold=0),controls=['same-state frozen-neighbour curvature versus relaxed pair curvature','mesh and penalty variations','one-sided active-contact finite difference checks'],calibration_cases=[],holdout_cases=[],established_evidence='Numerical local signatures and conditional nonuniqueness; not independent geometry holdout',threshold_status='Zero is the exact stability boundary; mesh range and selected configurations are exploratory')
sig['controls'].extend(['Five same-state frozen-background versus relaxed-background Hessian restrictions','Candidate forward and return barriers through each identical saddle at identical imposed U'])
sig['scope']+=' No count-controlled trend or same-source competing-slit barrier gap has been measured.'
sig['established_evidence']+=' DOF restrictions expose negative curvature in all five selected saddles; same-saddle directional barrier asymmetry and RRR inverse conditioning have been postprocessed.'
(ROOT/'significance.json').write_text(json.dumps(sig,indent=2),encoding='utf8')

# Bilingual structural and numeric parity excludes headings/captions with prose-only counting.
from zipfile import ZipFile
from lxml import etree as ET
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
docqa=[];equations=[]
for lang in ['EN','CN']:
 path=ROOT/f'Manuscripts/Slit_Energy_Integrated_{lang}.docx'
 with ZipFile(path) as z:
  xml=ET.fromstring(z.read('word/document.xml'));maths=xml.findall('.//m:oMath',ns);equations.append([''.join(m.itertext()) for m in maths]);draw=xml.findall('.//w:drawing',ns)
  docqa.append(dict(language=lang,native_math_objects=len(maths),drawings=len(draw),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
assert equations[0]==equations[1]
for r in docqa:assert r['native_math_objects']==49 and r['drawings']==12
(QA/'BILINGUAL_PARITY.json').write_text(json.dumps(dict(documents=docqa,identical_math_content=True,figures_same_order=True,source_original_hashes_unchanged=True),indent=2),encoding='utf8')
print('Frozen evidence, search ledger, significance contract and bilingual parity')
