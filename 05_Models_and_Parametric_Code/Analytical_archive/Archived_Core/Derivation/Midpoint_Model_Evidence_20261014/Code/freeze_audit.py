from analyse import *
from content import BLOCKS
provenance()
evidence=[]
for ident,path,role in [
 ('rl','Data/RL_T8_B8_full_events.json','numerical-verification'),('rr','Data/RR_T2_B4_full_events.json','numerical-verification'),('rrstraight','Data/RR_T2_B4_straight_h0.1.json','numerical-verification'),
 ('one','Data/RR_T2_B4_one_element_events.json','numerical-verification'),('rlone','Data/RL_T8_B8_one_element_events.json','numerical-verification'),('bc','Data/critical_events.csv','numerical-verification'),
 ('errors','Data/FEM_mouth_errors.csv','numerical-verification'),('markers','Data/visible_opening_markers.csv','numerical-verification'),('mechanism','Data/relaxed_tangent_mechanism.json','numerical-verification'),
 ('old','Sources/RESULTS_SUMMARY_中文.md','numerical-verification'),('origin','Sources/revised_sections.md','theory'),('derivation','Sources/Pure_Derivation.md','theory'),('femrl','Sources/RL_T8_B8_F_A050_MN.csv','calibration'),('femrr','Sources/RR_T2_B4_F_A050_MN.csv','calibration'),
 ('noV','Data/RL_T8_B8_full_noV_events.json','numerical-verification'),('qa','QA/numerical_audit.json','numerical-verification')]:
 p=ROOT/path;assert p.exists(),p;evidence.append({'id':ident,'path':path,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'role':role})
claims=[
 {'id':'C1','text':'Distributed curved carriers recover the tested RR competitive switch missed by our straight-carrier restriction with identical parameters.','status':'supported','evidence_ids':['rr','rrstraight','femrr','errors']},
 {'id':'C2','text':'Full model improves the selected RL upper threshold versus the straight restriction, which also produces reversal.','status':'supported','evidence_ids':['rl','bc','markers','femrl']},
 {'id':'C3','text':'An explicit independent midpoint is necessary or sufficient for the phenomena.','status':'disputed','evidence_ids':['one','rlone','old','noV']},
 {'id':'C4','text':'Relaxed local slit-angle negative modes distinguish the co-opening RL direction from the competing RR direction at their critical states.','status':'supported','evidence_ids':['mechanism','derivation']},
 {'id':'C5','text':'Every full-model observable is more accurate than every reduced variant.','status':'disputed','evidence_ids':['errors']},
 {'id':'C6','text':'Terminal swap reverses the identity of the first slit to open.','status':'untested','evidence_ids':['bc']},
 {'id':'C7','text':'All global competing saddles and dynamic landing states are resolved.','status':'untested','evidence_ids':['qa']},
]
figs=[]
fmap=[['derivation','femrl','rl','rlone'],['rl','errors','femrl','noV'],['rr','rrstraight','femrr'],['bc'],['bc','markers'],['mechanism']]
for i,b in enumerate([b for b in BLOCKS if b['kind']=='fig']):figs.append({'id':f'F{i+1}','caption':b['en'],'evidence_ids':fmap[i]})
manifest={'claims':claims,'evidence':evidence,'figures':figs,'required_assets':[x['id'] for x in claims+figs]}
(ROOT/'manuscript_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
# An internal tagged review source links each retained narrative finding, never exposed in the manuscript.
review='\n\n'.join('[claim:'+x['id']+'] '+x['text'] for x in claims)+'\n\n'+'\n\n'.join('[figure:'+x['id']+'] '+x['caption'] for x in figs)+'\n\n'+'\n\n'.join(b.get('en',b.get('latex','')) for b in BLOCKS)
(ROOT/'QA/tagged_review_source.txt').write_text(review,encoding='utf8')
contract={'question':'Which added analytical capability explains the measured two-slit programmes, and is an explicit midpoint necessary?',
 'decision':'Retain distributed relaxation and contact stability in the manuscript claim; reject midpoint-necessity and universal-superiority claims.',
 'baseline':'Published symmetric two-coordinate slit-truss scope is distinguished from our own straight-carrier multi-slit nested restriction.',
 'mechanism':'Compatible finite-rotation deformation changes relaxed contact resistance and the one-sided critical cone; Schur condensation exposes the collective opening direction.',
 'observable':'Release shortening, contact word, two mouth displacements, two apertures, projected curvature, relaxed opening mode.',
 'scope':'Five archived two-slit configurations, previously identified frozen effective laws, existing FEM; neither an exhaustive model-class impossibility proof nor blind experiment.',
 'claim':'The curved model recovers the selected RR switch omitted by the straight restriction and improves the selected RL threshold; a single curved element also does so.',
 'evidence_tier':'calibrated','evidence':[{'id':e['id'],'role':'calibrated' if e['role']=='calibration' else e['role'],'source':e['path']} for e in evidence],
 'rivals':[{'explanation':'A unique effect of an explicit midpoint','discriminating_test':'One global quadratic carrier per span, removing midpoint independence while retaining curved kinematics.'},{'explanation':'An added root potential causes every new event','discriminating_test':'Set local V to zero without changing the kinematics; the early RL additional fold disappears but the late events persist.'},{'explanation':'More coordinates automatically reduce every FEM error','discriminating_test':'Report all three native-frame displacement comparisons, including RR T8/B8 where the slaved variant fits the upper displacement better.'}],
 'falsifier':{'metric':'Exploratory control: number of upper-release competitive switches in the straight RR T2/B4 path by U=24.2 mm','comparator':'>=','threshold':1},
 'controls':['Identical reference geometry and coefficients within each kinematic quartet','Slaved midpoint rotation','One curved element','Straight carrier','Full with V removed','Step refinement','CPS4/CPS4R comparison'],
 'calibration_cases':['Previously identified RR/RL effective-law families; no claim that the present representative set is entirely held out'],'holdout_cases':[]}
(ROOT/'significance_contract.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf8')
(ROOT/'QA/render_fallback.txt').write_text('Packaged render_docx.py failed because bundled LibreOffice soffice.exe was unavailable. Final PNGs were exported through an owned hidden Word.Application instance, closed after export, then rendered by bundled Poppler. No user Word document was edited.\n',encoding='utf8')
(ROOT/'REPRODUCE.txt').write_text('Model Capability Evidence 2026-10-14\n\nRead Model_Capability_CN.html or Model_Capability_EN.html. Editable manuscripts are in Manuscripts/.\n\nScientific environment: Python with numpy scipy pandas matplotlib. From Code/, run run_batch.py (20 paths), check_batch.py (6 step checks and 3 local-potential controls), refine_events.py, analyse.py, mechanism.py. The primary frozen model and native FEM histories are copied with SHA-256 provenance into Sources/. analyse.py provenance refresh expects original sources; skip provenance() when running away from the original host.\n\nData/critical_events.csv gives polished static events. Data/visible_opening_markers.csv separates interpolated visible markers and native FEM brackets. Data/FEM_mouth_errors.csv contains both all-frame and common stable-frame metrics. Data/relaxed_tangent_mechanism.json contains the local two-angle stiffness, not global barriers.\n\nNo new FEM calculation or parameter fitting is included. Finite transitions are candidate static landings. The literal published symmetric two-coordinate model is not relabelled as our multi-slit straight restriction.\n\nWord generation: use the Codex bundled Python with python-docx, lxml and the copied latex2mathml vendor. Code/build_documents.py uses the installed Office MML2OMML.XSL to retain editable equations. Render via the bundled renderer or the recorded hidden Word fallback.\n',encoding='utf8')
print('frozen',len(evidence),'evidence records')
