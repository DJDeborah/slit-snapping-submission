from pathlib import Path
import json,csv
OUT=Path(__file__).resolve().parents[1];R=OUT/'Research'
def dump(n,x): (R/n).write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def main():
 rows=[
 ['SLIT2026','"Hysteretic slit-snapping" multistability partial cuts curvature interaction','Hysteretic slit-snapping and multistability in buckled beams with partial cuts','https://pmc.ncbi.nlm.nih.gov/articles/PMC12904158/','10.1126/sciadv.aeb9750','Dual-slit location study; targeted multiple-slit examples.','Already demonstrates sequential snapping, curvature-mediated promotion/inhibition, and left/right buckling transitions. Generic slit programming and spacing dependence cannot be claimed as new.'],
 ['HYST2024','"Controlled pathways" "serially coupled mechanical hysterons"','Controlled pathways and sequential information processing in serially coupled mechanical hysterons','https://ir.amolf.nl/pub/10995/','10.1073/pnas.2308414121','Abstract and author repository record.','Serial force and length compatibility enable interacting pathways; not a continuous slit carrier with contact and registered transverse output.'],
 ['GEOM2025','"Geometric Control and Memory" hysteretic elements interaction geometry','Geometric Control and Memory in Networks of Hysteretic Elements','https://slam-leiden.nl/Publications/2025/HeckePRL/PhysRevLett.134.188201.pdf','10.1103/PhysRevLett.134.188201','Abstract; sections Interactions and mapping and 2D networks.','Explicit geometry-to-interaction maps and nonpairwise effects are established. Our contribution is a mechanically specific continuous-carrier model and controlled output comparison, not the general idea of geometric coupling.'],
 ['KIRI2026','"Programmable Sequential 4D Actuation in Multistable Kirigami Metamaterials"','Programmable Sequential 4D Actuation in Multistable Kirigami Metamaterials','https://advanced.onlinelibrary.wiley.com/doi/10.1002/advs.77412','10.1002/advs.77412','Sections2.4 and2.7; publication date2026-08-24 verified in PubMed42636019.','Checkerboard/stripe arrangements change multistable pathways and lateral deformation. A generic topology-to-output novelty claim is therefore too broad; these are modular thermoplastic kirigami arrays, not the present identical-slit permutation test.']
 ]
 fields=['study_id','query','engine','searched_on','title','url','doi','decision','passage','capability_note']
 with (R/'search-ledger.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for i,q,t,u,d,p,c in rows:w.writerow(dict(study_id=i,query=q,engine='web.run search and primary full text',searched_on='2026-10-20',title=t,url=u,doi=d,decision='include',passage=p,capability_note=c))
 dump('gap.json',dict(domain='Contact-constrained interacting slit beams under compression',
   gap_statement='For this continuous-carrier model, derive how compatible relaxation connects contact-event selection to a registered finite output, and test the insufficiency of slit-side words and spacing histograms using controlled permutations. The literature search supports a bounded modeling and design question, not a universal priority claim.',
   search_scope=dict(date='2026-10-20',families=['slit curvature interactions','serial hysteron pathways','geometric interaction maps','kirigami topology and sequential shape'],full_text=['SLIT2026 author preprint https://arxiv.org/html/2509.07696v1','GEOM2025 author PDF','KIRI2026 publisher'],limitations='Focused closest-prior-work review; not an exhaustive systematic review. PMC direct opens hit a browser check; primary author/publisher pages and indexed primary passages were used.'),
   cutoff_date='2026-10-20',claim_type='bounded',
   counterexample_queries=[r[1] for r in rows]+['slit kirigami spacing arrangement snap through output shape programmable sequence'],
   nearest_studies=[
    dict(study_id=r[0],capability=r[6],unresolved='The precise conjunction of a compatible continuous-carrier/contact model and identical slit-word/spacing-multiset output comparison is not established by the inspected passage.',assessment='partial') for r in rows],
   decisive_test='Preserve slit count, local cuts, material, end constraints, drive and gap multiset; permute gap order and compare actual held mouth vectors, signed material-point displacement and pre/post-event shapes. Retain failed contact, mesh, direction and imperfection controls.'))
 dump('significance.json',dict(
   question='What must be specified beyond an opening-side word or terminal aperture pattern to obtain a desired sequence of transverse motions?',
   decision='Choose and verify the ordered layout, intermediate shapes and signed output path in addition to the slit activation pattern and endpoint.',
   baseline='A fixed-position direction-only sample bank, or a rule based only on local opening and scalar coupling sign.',
   mechanism='Carrier relaxation changes both conditional aperture stiffness and the kinematic transfer from opening increments to a chosen material output.',
   observable='Registered mouth-distance vector, participation, signed Q displacement, native pre/post-event sections; separate local K and J operators.',
   scope='Exploratory 2D CPS3 native calculations with fixed grips and common neo-Hookean material; no new physical tests or general sequence synthesis.',
   claim='Ordered spacing is necessary to specify the output in the tested family, while similar terminal aperture patterns can conceal collective versus two-interval motion paths. Opening interaction and motion transmission are distinct quantities.',
   evidence_tier='calibrated',
   evidence=[dict(id='NATIVE',role='calibrated',source='Numerical cohort using the manuscript-assigned material parameters; actual Abaqus ODBs and all statuses retained. The contract tier means model-based within the existing parameter assignment, not a new fitted calibration or independent experiment.'),
             dict(id='TRANSFER',role='theory',source='Reference elastic constrained-minimization derivation and direct saddle-point verification in reference_transfer.json.')],
   rivals=[dict(explanation='Observed sign change depends on numerical branch selection rather than robust geometry selection.',discriminating_test='Refine mesh and apply opposite signed reference imperfections; report incomplete controls as unresolved.'),
           dict(explanation='Apparent multiple snaps are contact crossing or transient oscillation.',discriminating_test='Audit boundary crossings at every saved field and strengthen normal penalty; inspect inter-event kinetic relaxation.'),
           dict(explanation='Reference coupling correlation is mistaken for finite-snap causation.',discriminating_test='Keep K and J as local operators; require reached-branch/full-path comparisons for finite output claims.')],
   falsifier=dict(metric='maximum absolute difference in held mouth distance for the two gap permutations under completed controls',comparator='<',threshold=0.1),
   controls=['Common H,W,depth,material,cuts,kerf,grips and drive','Same gap multiset for permutation pair','Same3R2L population for direction exchanges','No refitting of constitutive parameters'],
   calibration_cases=['Published-in-draft material parameter assignment; no new data fit'],holdout_cases=[],
   threshold_note='Exploratory0.1mm equivalence scale, declared after inspecting the original pair; not a preregistered significance threshold.'))
 (R/'editorial_decision.txt').write_text(
 'The manuscript gap is the mechanical chain from contact-constrained compatible relaxation to a useful output. Existing work already establishes slit multistability, geometry-programmed pathways and shape change. The new campaign extends the paper with controlled output specifications; it is not a standalone claim that geometric order was previously unknown.\n'
 'Use geometry-programmed transverse output under fixed end constraints. Do not use programmable transverse boundary conditions unless an actual prescribed boundary variable is changed. A free material point is an observer, not a boundary condition.\n'
 'A held state from an implicit dynamic run is not an eigenvalue-certified stable equilibrium. An observed rapid interval is not an independently settled stage unless the intermediate state is verified. Preserve the existing two-slit energy/continuum evidence separately from the new five-slit exploration.\n',
 encoding='utf-8')
if __name__=='__main__':main()
