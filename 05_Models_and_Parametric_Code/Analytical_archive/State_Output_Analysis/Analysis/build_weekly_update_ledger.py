"""Read-only source and manuscript audit; writes only this Analysis directory.

No simulations, source-document edits, or conversations are initiated.
Thread retrieval records were obtained with read_thread and retained separately.
"""
from pathlib import Path
import csv, hashlib, json, re, xml.etree.ElementTree as ET, zipfile
from datetime import datetime, timezone
from collections import Counter

A = Path(__file__).resolve().parent
W = A.parents[1]
SLIDE = Path(r'H:\OneDriveTemp\D2\Research\slide6')
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math'}

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def save(name, obj):
    (A/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def source(p, role):
    p = Path(p).resolve()
    assert p.is_file(), p
    return {'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
            'bytes': p.stat().st_size, 'role': role}

def paragraphs(p):
    with zipfile.ZipFile(p) as z:
        doc = ET.fromstring(z.read('word/document.xml'))
    return [''.join(t.text or '' for t in n.iter()
                    if t.tag in ('{'+NS['w']+'}t', '{'+NS['m']+'}t'))
            for n in doc.find('w:body', NS).findall('w:p', NS)]

def read_inp(p):
    nodes, sets, blocks = {}, {}, []
    block = None
    for n, line in enumerate(Path(p).read_text(encoding='utf-8-sig').splitlines(), 1):
        s = line.strip()
        if not s or s.startswith('**'):
            continue
        if s.startswith('*'):
            block = {'header': s, 'line': n, 'rows': []}
            blocks.append(block)
        elif block:
            block['rows'].append(s)
    for b in blocks:
        h = b['header'].lower()
        if h == '*node':
            for line in b['rows']:
                a = [x.strip() for x in line.split(',') if x.strip()]
                nodes[int(a[0])] = list(map(float, a[1:]))
        elif h.startswith('*nset'):
            name = re.search(r'nset=([^,\s]+)', b['header'], re.I)[1]
            # Assembly aliases contain set names; preserve already read numerical part set.
            vals = []
            for line in b['rows']:
                bits = [x.strip() for x in line.split(',') if x.strip()]
                if not all(x.isdigit() for x in bits):
                    continue
                v = list(map(int, bits))
                vals.extend(range(v[0], v[1]+1, v[2]) if 'generate' in h else v)
            if vals:
                sets[name] = vals
    return nodes, sets, blocks

def bbox(points):
    return {'min': [min(v[k] for v in points) for k in range(2)],
            'max': [max(v[k] for v in points) for k in range(2)]}

S = {}
def reg(key, path, role):
    S[key] = source(path, role)
    return Path(path)

main = reg('current_main', W/'Submission_Review_20261021/Manuscripts/Reviewed_Main_20261021.docx', 'current manuscript comparison baseline')
si = reg('current_si', W/'Submission_Review_20261021/Manuscripts/Reviewed_Supporting_Information_20261021.docx', 'current SI comparison baseline')
mp, sp = paragraphs(main), paragraphs(si)
reg('thread_records', A/'weekly_thread_read_records.json', 'read-only conversation retrieval, not experimental proof')
reg('thread_inventory', A/'weekly_thread_inventory.json', 'thread selection and retrieval time')
threads = load(S['thread_records']['path'])

reg('exact16_metric', W/'Final_Manuscript_Integration_20261021/Analysis/symmetry_0577_metric_provenance.json', 'previous independent raw-force recomputation and file hashes')
metric = load(S['exact16_metric']['path'])
reg('exact16_summary', metric['source_summary'], 'six orbit pooled residuals')
reg('exact16_code', metric['source_code'], 'original metric definition and cohort registration')
exact_root = Path(metric['raw_folder']).parents[1]
exact_records = []
for p in sorted(exact_root.glob('snap4_*/*.inp')):
    nodes, sets, blocks = read_inp(p)
    bb = bbox(list(nodes.values()))
    ends = {}
    for key, extreme in [('SET_BOTTOM', bb['min'][1]), ('SET_TOP', bb['max'][1])]:
        all_end = {n for n, xy in nodes.items() if abs(xy[1]-extreme)<1e-6}
        selected = set(sets[key])
        ends[key] = {'node_ids': sorted(selected), 'coordinates_mm': [nodes[n] for n in sorted(selected)],
                     'all_nodes_at_extreme_y': sorted(all_end),
                     'complete_discrete_terminal_edge': selected == all_end}
        assert selected == all_end
    exact_records.append({'source': source(p, 'original June30 exact16 input'), 'node_count': len(nodes),
        'ends': ends,
        'boundary_blocks': [b for b in blocks if b['header'].lower().startswith('*boundary')],
        'constitutive_blocks': [b for b in blocks if b['header'].lower().startswith(('*elastic', '*density', '*solid section', '*dynamic', '*fixed mass'))]})
assert len(exact_records) == 16
raw_hash_checks = []
for orbit in metric['rows']:
    for rec in orbit['sources']:
        actual = source(rec['path'], 'raw force record used by the 0.577% metric')
        assert actual['sha256'] == rec['sha256']
        raw_hash_checks.append(actual)

reg('design18', Path(r'D:\slide summer\video_tracking_batch_20260823\parameter_sources\RL_SEED_REDUCED18_STL_MATRIX.csv'), 'nominal six RL representatives by three terminal designs; not metrology')
design_rows = list(csv.DictReader(Path(S['design18']['path']).open(encoding='utf-8-sig')))
assert len(design_rows) == 18
reg('initial_registration', W/'All_Experimental_Sequences_20261009/N4/INITIAL_GEOMETRY_REGISTRATION.csv', 'image-based candidate identity, not certified port registration')
reg('n4_node_registry', W/'All_Experimental_Sequences_20261009/FEM_N4/N4_NATIVE_NODE_REGISTRATION.json', 'native INP and observation registration of historical N4 aperture extraction')
reg('video3_audit', W/'Four_Videos_Editable_20261020/_build/video3/experimental_source_audit.json', '18 valid records and sequence/identity restrictions')
reg('video3_rows', W/'Four_Videos_Editable_20261020/_build/video3/experimental_audit_18.csv', 'native-video audit rows')
reg('video4_manifest', W/'Four_Videos_Editable_20261020/_build/video4/scene_manifest.json', 'planned-experiment label and FEM video sources')
reg('cc_audit', W/'CC_FEM_Experiment_Reaudit_20261021/Audit/lineage_audit.json', 'ongoing six-CC source audit, time-specific snapshot')
reg('cc_notes', W/'CC_FEM_Experiment_Reaudit_20261021/Audit/lineage_notes.txt', 'boundary/material/geometry lineage distinctions')
reg('cc_retired', W/'CC_FEM_Experiment_Reaudit_20261021/Audit/stem_screen_retirement.json', 'retired exploratory jobs are not completed predictions')
reg('cc_metrology', W/'CC_FEM_Experiment_Reaudit_20261021/Metrology/grip_extent_all_initial_views.csv', 'conditional image-based grip geometry; no friction identification')
reg('cc_scale_review', W/'Black_RL_16_Completion_20261021/Guides/SCALE_REVIEW_CC_20261021.txt', 'scale hypothesis, not a recovered slicer file')
reg('cc_generator', SLIDE/'2026-8-3/abaqus_four_slit_6orbit_3bc_partial_clamp_20260823/build_four_slit_18_inputs.py', 'actual full-stem/+x-shoulder selector code')

compact = Path(r'F:\codex\2026-09-14\create-an-image-of\outputs\Experiment_Compact_2026-09-16\Reproduction\n4')
reg('n4_compact_code', compact/'build_compact_n4.py', 'current S8/S11 conditional array source processing')
reg('n4_compact_manifest', compact/'source_manifest.json', 'actual conditional experiment/FEM sources')
reg('n4_geometry_chain', Path(r'F:\codex\2026-09-14\create-an-image-of\work\experiment_final\scale\geometry_fe_print_scale_26.csv'), 'per-record STL/INP and historical 0.8 scale registration')
reg('case16_copy_provenance', W/'Writing_V7_Title_and_Figure6_Revision_20261015/Data/SI/N4_case16/provenance.json', 'S8b CSV copy provenance')
reg('case16_FE', W/'Writing_V7_Title_and_Figure6_Revision_20261015/Data/SI/N4_case16/4slit_16_FE_conditional.csv', 'actual conditional head overlay')
reg('case16_summary', W/'Writing_V7_Title_and_Figure6_Revision_20261015/Data/SI/N4_case16/case_summary.json', 'case16 native camera/machine registration and archive labels')
partial_records = []
for r in csv.DictReader(Path(S['n4_geometry_chain']['path']).open(encoding='utf-8-sig')):
    if r['group'] != '4slit': continue
    p = Path(r['input'])
    nodes, sets, blocks = read_inp(p)
    grips = {}
    for key in ['GRIP_BOTTOM_PARTIAL', 'GRIP_TOP_PARTIAL', 'GRIP_BOTTOM_STEM', 'GRIP_TOP_STEM']:
        pts = [nodes[n] for n in sets[key]]
        grips[key] = {'count': len(pts), 'bounds_mm': bbox(pts), 'mean_x_mm': sum(x[0] for x in pts)/len(pts)}
    partial_records.append({'case':r['case'],'job':r['job'],'source':source(p,'actual historical S8/S11 linked input'),
        'registered_sha256_matches': hashlib.sha256(p.read_bytes()).hexdigest() == r['input_sha256'],
        'grips':grips, 'boundary_blocks':[b for b in blocks if b['header'].lower().startswith('*boundary')],
        'historical_scale':r['reported_print_scale'], 'scale_source':r['scale_source']})
assert len(partial_records) == 18

reg('multislit_analysis', W/'Multislit_Complete_Writing_20261020/analysis.json', 'registered numerical campaign and actual field metrics')
reg('multislit_controls', W/'Multislit_Complete_Writing_20261020/endpoint_controls.json', 'scope of numerical controls')
reg('multislit_status', W/'Multislit_Complete_Writing_20261020/campaign_status.json', 'completed/censored solver status')
reg('matched_print', W/'Paper_Fig7_Fig8_STLs_20261021/design_registration.json', 'five paper-matched geometries; no new 3D FE')
reg('matched_print_qa', W/'Paper_Fig7_Fig8_STLs_20261021/Audit/independent_geometry_and_paper_match.json', 'independent CAD QA, not experiment')
reg('v7_repair', W/'Writing_V7_Equation_Citation_Repair_20261018/QA/final_verification.json', 'equation/citation repair verification inherited by current manuscript')
reg('setup_draft', SLIDE/'2026-10-18 experiment/2026-10-20 integrated Main/01_Experimental_Setup_and_Methods.docx', 'latest common/differential setup prose; not additional tests')

boundary_audit = {
 'scope':'Read-only node-set and source-chain checks; no solver and no inference of real grip friction or geometry.',
 'exact16':{'source_root':str(exact_root), 'count':16, 'records':exact_records, 'raw_force_hash_checks':raw_hash_checks,
   'maximum_pooled_RMS_percent':max(r['recomputed_percent'] for r in metric['rows']),
   'all_terminal_edges_complete':True,
   'interpretation':'The June30 0.577% archive has complete discrete terminal edges, no T-shoulder selector, and is not affected by the August +x-shoulder issue. This boundary check does not establish mesh convergence, quasi-static adequacy, or experimental validity. The original linear-elastic Explicit settings remain attached to the result.'},
 'historical_experimental_overlays':{'count':18,'records':partial_records,
   'interpretation':'Actual source inputs linked to the historical S8/S11 overlays contain full stems plus +x shoulder halves at both ends. Equal nominal CC connector widths do not make these left-right selectors symmetric. Reversing x requires transforming the selector with the geometry. Historical conditional arrays retain their stated 0.8 scale; no new 0.76 calculation is substituted.'}}
save('Independent_Cohort_Boundary_Audit.json', boundary_audit)

def turn(tid, turnid):
    t = next(t for t in threads if t['thread']['id']==tid)
    q = next(q for q in t['turns'] if q['id']==turnid)
    return {'thread_id':tid,'thread_title':t['thread']['title'],'turn_id':turnid,
            'status_at_retrieval':q['status'],'started_at_unix':q['startedAt']}

TEXP='01a15236-322d-7861-880f-52893897f102'; TV7='01a1391d-d398-7f50-b93a-ae81ad9b377e'
TMULTI='01a15245-c626-7dd2-9fc8-4bb5c874fa1a'; TVIDEO='01a1523a-4407-74bd-ad82-65fdaf446c39'
# Discover the exact ID of the video thread from its retained, user-visible title.
TVIDEO=next(t['thread']['id'] for t in threads if t['thread']['title']=='10-19 experiment snapping sequence')
TACTIVE='01a15c3d-d73e-7e20-a562-382b0db93e21'; TSIG='01a13902-cb95-7551-bc9b-31a7065706f9'

entries=[]
def item(i,status,finding,refs,source_ids,where,action):
    entries.append({'id':i,'status':status,'finding':finding,'turn_sources':[turn(*x) for x in refs],
                    'source_ids':source_ids,'current_manuscript_location':where,'action':action})

item('W01','partly_included','Common setup belongs in Methods; distinct record counts are 4 N2, 8 N3, 18 N4. The N4 design matrix is six RL representatives by three terminal designs, not sixteen physical tests.',
 [(TEXP,'01a156f0-c9df-75f3-bbc8-d395aeb29f08'),(TACTIVE,'01a15c58-197b-77d2-82c7-f0a5e1e3628c')],
 ['setup_draft','design18','video3_audit'],{'Main':[129,132],'SI':[129,370]},'Retain common setup, add 6-by-3 provenance; keep measured responses in their Results sections. Do not treat the design matrix as proof of actual scale or six registered physical symmetry classes.')
item('W02','included','The October18 equation/citation repair is inherited; preserve mathematics and native equations during new structural changes.',
 [(TV7,'01a14dc2-f682-7c60-b53b-12f6a242a91d')],['v7_repair'],{'Main':'27 numbered equations'},'Do not reintroduce unrepaired September equations while borrowing its clearer organization.')
item('W03','included','Selected N3 agreement is not cohort-wide; the large RLL–TcBr branch mismatch and approximately26% N4 barrier mesh sensitivity remain material evidence boundaries.',
 [(TV7,'01a149fa-a159-7a92-bfb7-77047eca11a8')],['current_main','current_si'],{'Main':'force-comparison and barrier paragraphs','SI':'S5/S6'},'Keep the localized failed-case and convergence limitations; do not replace them by a generic validated-model statement.')
item('W04','included','The later five-slit campaign contains controlled interval-order and spacing comparisons; it supplies simulated shape/force/motion evidence, not completed new printed tests.',
 [(TMULTI,'01a157a3-1f1b-7190-b8bf-6545cbb518a8'),(TMULTI,'01a1576b-9eab-7123-beba-9f775a94cef0')],
 ['multislit_analysis','multislit_controls','multislit_status'],{'Main':'Figure7 and ordered-spacing section','SI':'S13/S14, S28/S29'},'Keep one focused Main figure plus full controls in SI; do not add old failed variants as completed successful evidence.')
item('W05','new_readiness_only','The October21 five-layout print/casting package now matches selected paper active sections; T grips and finite depth differ from the 2D source boundary, and no new3D FE is registered.',
 [(TMULTI,'01a15cea-ac23-7b62-ae55-b222dba4926f')],['matched_print','matched_print_qa'],{'SI':'S17 readiness boundary'},'May update a manufacturing-readiness sentence/data-companion link. Do not write printed, tested, or validated five-slit variants. Figure labels in the CAD manifest refer to the earlier numbering.')
item('W06','included_with_new_clarification','Final four movie groups comprise five files. Movie3 uses six archive representative clips but only two projected mouth-word orbits; Movie4 is a FEM planned-experiment preview.',
 [(TVIDEO,'01a1592d-771b-76c1-8901-437ae633a76d')],['video3_audit','video3_rows','video4_manifest'],{'SI':'S16','Main':[98]},'Retain observer distinctions and the physical-orbit limitation. Earlier requests for16 experiments referred to the design family, not a new sixteen-record physical cohort.')
item('W07','omitted_critical','Actual historical experiment-overlay inputs constrain full stems and only +x shoulder halves. Symmetric W8/W8 CC connector labels do not imply an x-reflection-invariant boundary selector.',
 [(TACTIVE,'01a15ca7-34c5-7692-9eb3-0056cc1bd62c')],['cc_audit','cc_generator','n4_geometry_chain','n4_compact_code','case16_copy_provenance','case16_FE'],
 {'Main':[98,99,101],'SI':[213,219,221,251]},'State the exact transfer requirement on geometry AND load/constraint selectors. Retain physical images and conditional residuals; do not certify experimental orbit transfer from these overlays.')
item('W08','not_claimable_as_completed','A roughly0.76 in-plane scale and full-T clamp approximation are under investigation; image fits and remembered printing scale are not recovered slicer settings or direct dimensional metrology. Retired stem-only runs and ongoing controls are not completed predictions.',
 [(TACTIVE,'01a15ca7-34c5-7692-9eb3-0056cc1bd62c')],['cc_audit','cc_metrology','cc_scale_review','cc_retired'],{'SI':'S17 and historical comparison scope'},'Do not overwrite historical0.8-scaled arrays with0.76 or report an updated validation result. Record the hypothesis and need for independent dimensional/material/grip registration only.')
item('W09','included_result_source_now_independently_checked','The0.577% pooled within-orbit residual comes from a separate June30 sixteen-input archive. All16 original INPs constrain their complete discrete terminal edges and have no T-shoulder selector.',
 [(TV7,'01a14a0d-91c4-7793-a512-314e9ad05a80')],['exact16_metric','exact16_summary','exact16_code'],{'Main':[99],'SI':[213]},'Retain0.577% as this archive\'s numerical check. Explicitly separate its linear-elastic Explicit cohort, complete end constraints, and force scale from the eighteen experimental-grip overlays. Do not call this an experimental error or infer convergence.')
item('W10','unresolved_not_closed','Physical specimen16 remains a measured video/machine record with provisional architecture/port assignment. The recent user phrase experiment16 clarified the complete16-design family, not the identity of video16.',
 [(TACTIVE,'01a15c3e-72bd-77b0-921f-0e8a87c13d31'),(TACTIVE,'01a15ca7-34c5-7692-9eb3-0056cc1bd62c')],['case16_summary','initial_registration','case16_copy_provenance'],
 {'Main':[98,101],'SI':[219,221]},'Retain native case16 images; do not substitute a candidate whole180 match for certified identity or port mapping.')
item('W11','included_preserve','The fixed-observer finding distinguishes driven input, compressive reaction, mouth opening and same-point signed motion. Missing lateral outputs in prior papers are unknown, not zero.',
 [(TSIG,'01a143ed-64b1-7933-becf-7935ed7b0945'),(TSIG,'01a143c6-3d41-7532-980f-8ddb7d42c277')],['current_main','current_si'],
 {'Main':'same-point mechanism and force-loss sections','SI':'S0/S15/S16'},'Lead significance with the design information absent from opening order; do not revive an unsupported universal first-ever claim or conflate head markers with lip-midpoint output.')

critiques=[
 {'phrase':'normally independent','verdict':'too broad','replacement':'An opening order alone does not determine the reaction or signed output of a connected structure.','reason':'Serial hysterons can interact through a global displacement constraint even without an explicit transverse DOF; force-control and displacement-control baselines differ. A zero-coupling comparator must be defined, not presumed.','primary_source':'https://doi.org/10.1073/pnas.2308414121','access_note':'Primary publisher search result/PMC abstract/full-text indexing inspected; PMC open encountered a challenge. Local claim follows the manuscript mechanical definitions as well.'},
 {'phrase':'coupled leads snapback','verdict':'not a necessary-and-sufficient statement','replacement':'In the registered model, carrier relaxation couples local openings to the reaction and signed output; the realized path also depends on stability, contact and the input protocol.','reason':'Input/internal mixed derivatives, opening-opening interactions, and output Jacobians are different objects. Nonzero interaction alone neither guarantees repeated force loss nor opposite motion. A local negative displacement increment is not proof of a global equilibrium snap-back branch.','local_evidence':'Current Main reduced mechanics plus separately registered Fig7/Fig8 histories.'},
 {'phrase':'nonreciprocal robots','verdict':'prospective application only; nonreciprocity untested','replacement':'The registered advance–withdraw output suggests a passive sequential-motion element driven by one compression stroke.','reason':'Reversal along one driven path is not an exchange-of-input-and-output reciprocity test. No payload, robot cycle, durability or port-exchange experiment is registered.','primary_source':'https://arxiv.org/pdf/1704.03305','source_locator':'Coulais et al., Eq.1 and Fig.1, PDF pages2–3; DOI10.1038/nature21044'},
 {'phrase':'symmetry only even intervals','verdict':'ambiguous and generally false','replacement':'Symmetry transfer requires an operation that preserves the complete geometry and transforms the physical loads, constraints and observers consistently.','reason':'If even means uniform, nonuniform palindromic gaps can retain reflection. If it means an even count, count parity changes possible group actions but is not a general symmetry requirement. n complete units, slit count and interval count must not be conflated. An untransformed asymmetric shoulder selector can break an otherwise valid geometric equivalence.'},
 {'phrase':'validated by experiments','verdict':'scope must be named','replacement':'The model is compared retrospectively with the registered physical records; numerical symmetry, calibrated head motion and planned print variants have separate evidential scopes.','reason':'Distinct configurations are not independent repeats; calibration is not unseen transfer. The N4 identity/grip/scale/material uncertainties prevent certifying the current conditional overlays as predictive validation.'}
]

ledger={'created_utc':datetime.now(timezone.utc).isoformat(),
 'scope':{'window':'2026-10-14 through2026-10-21 Asia/Shanghai','project_id':'a1e65792-e505-4c5b-a8a9-472ea7f69920',
          'threads_read':len(threads),'turns_retrieved':sum(len(t['turns']) for t in threads),
          'pagination_exhausted':all(t['pagination_exhausted'] for t in threads),
          'discovery_limit':50,'exhaustiveness_limit':'The saved latest50-thread inventory and seven selected related threads were inspected, not every account conversation. Earlier turns were retained where pagination reached them. One active same-workspace thread outside the project filter was included.',
          'no_thread_messages_sent':True,'no_new_simulation':True,'no_source_docx_edit':True,
          'audit_limit':'Conversation statements are leads. File hashes verify identity, not physical truth. Boundary-node checks verify input selectors, not actual fixture friction, numerical convergence or experimental validity.'},
 'sources':S,'entries':entries,'outline_critique':critiques,
 'independent_boundary_audit':source(A/'Independent_Cohort_Boundary_Audit.json','all16 historical numerical inputs and18 experiment-overlay inputs'),
 'priority':['W07','W08','W10','W09','W01','W05'],
 'not_restored':['Unsupported six experimentally verified symmetry classes','Universal claim that transverse coupling is necessary for repeated force drops','Nonreciprocal robot demonstration','New five-slit printed validation','Completed0.76 model prediction']}
save('weekly_update_ledger.json',ledger)

repls=[]
def replace(doc,i,new,evidence,why):
    old=(mp if doc=='Main' else sp)[i]
    repls.append({'document':doc,'paragraph_index_zero_based':i,'anchor':old[:110], 'old_text':old,
                  'new_text':new,'evidence_ids':evidence,'reason':why,
                  'application':'Match old_text exactly and verify unique occurrence; do not rely on index after restructuring.'})

replace('Main',98,
 'The distinction changes what can be inferred from an opening pattern. Classes C and E activate the same selected inner slits but have mean peak reactions of 0.159 and 0.377 N, because their carriers and junctions differ. Figure 6b separately records physical four-slit reconfiguration; its complete architecture and port assignment remain unresolved. The historical experimental-grip calculations constrain full stems and one shoulder half, so geometric reflection alone does not establish mechanical equivalence. Movies 2 and 3 document motion without experimentally validating six symmetry classes (Sections S6 and S16).',
 ['current_main','initial_registration','n4_geometry_chain','n4_compact_code'],
 'Keep the physical observation and numerical argument, but add the operative boundary requirement.')
replace('Main',99,
 'A separate sixteen-case CC calculation, with complete constrained terminal edges and no T-shoulder selector, gives at most 0.577% pooled within-orbit RMS force scatter over common reached intervals. This numerical archive is distinct from the eighteen experimental records and their conditional FEM overlays. Its six representatives show five opening topologies; incomplete A shares F\'s observed word. The check supports response transfer within that registered numerical cohort, without equating architecture, path and observed prefix (Section S6).',
 ['exact16_metric','exact16_code'],
 'The independently inspected sixteen-input cohort is not affected by the August shoulder asymmetry; retain its bounded numerical result.')
replace('Main',101,
 'Figure 6. Complete-unit symmetry and physical multislit motion. (a) Six saved RR-seed classes from sixteen placements of complete two-slit units; both seed families and action matrices are in Figure S7. Energy and admissible stability transfer within an exact orbit when the loads and constraints transform with the geometry. (b) Four native stages of physical specimen 16, with matched whole-specimen/lower-slit views and registered shortening. Its complete architecture and port assignment remain unresolved. Figure S8 retains its measured histories and the conditional historical FEM overlay, whose grip selector and scale require separate registration. The photographs establish reconfiguration, not orbit validation.',
 ['current_main','case16_summary','initial_registration','case16_copy_provenance','n4_geometry_chain'],
 'Correct the caption where readers could otherwise mistake geometric orbit membership for validated physical identity.')
replace('Main',129,
 'Experiments. TPU 95A specimens were compressed in an MTS machine and filmed at 30 frames/s. Four two-slit, eight three-slit and eighteen four-slit specimen–boundary records were analyzed retrospectively. The four-slit design matrix contains six nominal RL complete-unit representatives under three terminal designs; these are not sixteen physical tests, independent repeats or an unseen validation set. Marker motion uses fixed reference points and grip-based camera registration. Two-slit force comparisons are calibrated and have independent video/machine clocks. Three-/four-slit synchronization and observer errors are given in Section S3 and Figure S11; the four-slit FEM comparisons retain unresolved specimen identity, grip and scale registration (Section S6).',
 ['design18','video3_audit','setup_draft','n4_geometry_chain'],
 'Clarify the actual cohort without turning nominal geometry groups into verified physical symmetry classes.')

replace('SI',129,
 sp[129].replace('These records were examined', 'The N4 design matrix contains six nominal RL complete-unit representatives under CC, TrBc and TcBr terminal designs; it is separate from the sixteen-member numerical symmetry archive. These records were examined'),
 ['design18','video3_audit','exact16_metric'], 'Distinguish design count, physical record count and numerical cohort.')
replace('SI',213,
 sp[213] + ' Inspection of all sixteen original June30 input decks confirms that SET_BOTTOM and SET_TOP contain every node on their respective discrete terminal edges: both bottom translations are fixed, the top lateral translation is fixed, and the top axial translation is prescribed. These inputs contain no T-shoulder selector. They use the archived linear-elastic Explicit model, and the small residual does not establish mesh convergence, quasi-static adequacy or agreement with the eighteen physical records. The one-sided-shoulder issue in the later experimental-grip inputs therefore does not change this separate historical metric.',
 ['exact16_metric','exact16_code'], 'Record the actual unaffected boundary lineage while preserving the metric definition and limitations.')
replace('SI',219,
 sp[219] + ' The conditional N4 overlays trace to the August experimental-grip inputs: full narrow stems and only the +x shoulder halves are constrained, while the −x shoulder halves remain free. Thus even the CC label, which identifies equal nominal end-connector widths, does not imply a reflection-invariant grip selector. Whole-structure transformations must also transform these selectors, the loading ports and the observers. The archived overlay arrays retain the reported 0.8 geometric scale, for which no independent slicer file was recovered. A later image-based reassessment explores approximately 0.76 in-plane scaling and a different full-T clamp extent; neither is an established metrology result or a completed replacement prediction here. The historical residuals are retained as conditional comparisons rather than recomputed under an unverified correction.',
 ['n4_geometry_chain','n4_compact_code','case16_copy_provenance','case16_FE','cc_audit','cc_scale_review','cc_retired'],
 'Put the newly verified selector and unresolved scale directly beside the affected error numbers; do not silently replace data.')
replace('SI',221,
 sp[221].replace('N4 curves retain the archived material-similitude conversion without a new fit.', 'N4 curves retain the archived material-similitude conversion and reported 0.8 geometric scale without a new fit. Their source inputs constrain full stems and only one shoulder half; physical grip, scale and port registration remain unresolved.'),
 ['case16_copy_provenance','n4_geometry_chain','n4_compact_code'], 'Attach the limitation to the figure carrying the affected conditional overlay.')
replace('SI',251,
 sp[251].replace('until those identities are resolved.', 'until specimen identity, port mapping, physical grip selection and dimensional scale are resolved. The underlying historical FEM inputs constrain the full stems plus only the +x shoulder halves and are distinct from the complete-terminal-edge sixteen-case CC symmetry calculation.'),
 ['n4_geometry_chain','n4_compact_code','exact16_metric'], 'Clarify why archived residual distributions are not certified accuracy.')
replace('SI',370,
 sp[370] + ' The N4 records correspond nominally to six RL representative designs under three terminal designs; this count is not a sixteen-specimen physical symmetry test. Candidate identity matches from undeformed images do not settle the mounted boundary selector or material-point mapping. Newly prepared paper-matched five-slit print files and the ongoing CC grip/scale reassessment are manufacturing and diagnostic work, respectively; they add no completed physical tests or completed replacement validation results to this manuscript.',
 ['design18','initial_registration','matched_print','cc_audit','cc_retired'], 'Keep cohort/status statement consistent with Methods, figure captions and the newest adjacent work.')

assert len([r for r in repls if r['document']=='Main']) == 4
for r in repls:
    pp = mp if r['document']=='Main' else sp
    assert pp.count(r['old_text']) == 1
save('Main_SI_Cohort_Paragraph_Replacements.json',
 {'created_utc':datetime.now(timezone.utc).isoformat(), 'baseline':{'Main':S['current_main'],'SI':S['current_si']},
  'scope':'Four Main paragraphs and six SI paragraphs only; no source DOCX edited. Existing numerical results, equations and figure references are preserved. Long SI additions may be split into adjacent paragraphs by the manuscript editor.',
  'important':'Ongoing0.76 model is not a completed prediction. The June30 sixteen-case0.577% metric is not affected by the August one-sided shoulder selector.',
  'replacements':repls, 'source_registry':'weekly_update_ledger.json#sources',
  'additional_readonly_proof':'Independent_Cohort_Boundary_Audit.json'})

story = '''本轮每周更新与故事结构建议（2026-10-21）

最重要的新更正：当前 N4 历史实验对照真正使用“完整细杆夹持 + 仅+x侧肩夹持”的输入。几何的左右镜像若不同时变换这个选择器，就不是力学等价。实验照片仍是有效观测，但不能据此证明六个物理对称类。

0.577% 不应因此删除：已独立读取 June30 的16个原始 INP，SET_TOP/SET_BOTTOM 覆盖各自完整离散端边；没有 T 肩。该数值只属于它自己的线弹性 Explicit 数值 cohort。它既不是18条实验的误差，也不是case16的身份认证。

建议沿“状态—路径—可观测输出—可转移范围”组织：
1. 开篇两句给同一点在一次压缩中先前进后回撤的观测，再定义输入U、反力P、局部开口和固定输出点。不要先堆分类法。
2. 原两缝模型解释为何相同开口次序不能决定反力和位移方向。把110mm下降例放在同一物理问题下，但保留其计算材料/边界来源。
3. 端部与结构设计说明哪些因素改变可达路径；显示反例和失败转移，不把顺序变化本身等同于机制证明。
4. 稳定性与能量章节回答“离开何态、障碍多大、何态可能接纳”，保留27个公式和分支/网格限制，不把静态候选落点写成已实现动态落点。
5. 完整结构的对称性解释何种响应可以转移。先声明整个边界问题的群作用，再讲六个架构类与五个观测词，最后分开物理照片和数值残差。
6. 多缝的有序间距、横向输出与反力放在同一个受控比较主图；组装反力下降仍只配一张新增主图。细项留SI。禁止柱状图，不为控制面板而扩大拼图。

真正的意义不是“又多一个snap”，而是：设计者不能仅从每条缝的开闭次序推断加载反力或端点运动；完整载体、边界和固定输出的联合描述改变选型。当前证据支持这个有限的设计决定，不支持普遍必需的横向耦合、所有范围的预测或非互易机器人演示。

五个必须收紧的短语：
normally independent → 明确基准；全局位移控制的串联元件也能相互作用。
coupled leads snapback → 说明是哪一混合导数、哪一稳定分支与哪一输出；局部回撤不等于全局平衡snap-back。
nonreciprocal robots → 当前可写单输入advance–withdraw运动元件的前景；未做交换输入输出的非互易测试。
symmetry only even intervals → 改为完整几何与边界的群不变性；非均匀回文间距也可能保留反射，对称性不由“偶数/等距”单独决定。
experimental validation → 分别标记回顾比较、校准、数值核验、尚未完成的制造/实验。

这周新增的是纸稿匹配的五种打印几何与夹持/尺寸再审计，不是完成的五缝新实验。0.76仍是假设；旧0.8转换应原样保留并说明来源，不能悄悄替换。

结构审计和SHA核对不是事实认证；输入节点集核对也不测量真实夹具摩擦、材料或打印尺寸。所有引用路径、哈希和turn来源见weekly_update_ledger.json；可直接替换的4段Main与6段SI见Main_SI_Cohort_Paragraph_Replacements.json。
'''
(A/'weekly_story_recommendations_CN.txt').write_text(story,encoding='utf-8')
print(json.dumps({'entries':len(entries),'source_files':len(S),'threads':len(threads),
                  'exact16_inputs':len(exact_records),'historical_overlay_inputs':len(partial_records),
                  'replacements':len(repls),'outputs':str(A)},ensure_ascii=False))
