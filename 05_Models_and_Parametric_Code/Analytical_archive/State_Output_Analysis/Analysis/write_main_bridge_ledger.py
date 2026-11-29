from pathlib import Path
import json,re
P=Path(__file__).resolve().parent
manifest=json.loads((P/'si_build_manifest.json').read_text(encoding='utf-8'))
eq=manifest['equation_number_map']
main=json.loads((P/'current_main_inventory.json').read_text(encoding='utf-8'))
def entry(id,i,position,text):
 return {'id':id,'source_body_block_index':i,'anchor':main['blocks'][i]['text'],'position':position,'text':text}
paras=[
entry('independent_coordinates',18,'before',
 'The compatible model reconstructs the deformed carrier from axial extensions, section directors and slit rotations. In the registered two-slit representation, eight extensions, eight mean director increments, nine unconstrained section directors and two rotation coordinates per slit give 29 unknowns before two endpoint-closure constraints. Translations follow from the finite position maps; they are not an additional set of independent nodal degrees of freedom. The director interpolation and its integrated energy are given in Section S2.1–S2.2.'),
entry('assembly_before_condensation',27,'after',
 'All segments and mouth connections are assembled on the same coordinate graph before any internal motion is eliminated. Constant coordinate selectors identify the shared directors, so the quadratic structural matrix contains each carrier, alignment and direct-opening contribution once. The root terms are then added, and the nonlinear finite-position closure is imposed. Generalized forces are the first energy derivatives. Their consistent tangent includes the closure-multiplier curvature as well as the structural energy Hessian (Sections S2.3–S2.5).'),
entry('force_vs_stability',31,'after',
 'At fixed input, stationarity cancels first-order virtual work; local stability concerns the second variation on feasible perturbations. The columns of Z span the linearized compatible directions, so projection by Z gives the constrained tangent. This fixed-input test differs from differentiation along a loaded equilibrium branch. A negative force–shortening slope can coexist with stability under imposed shortening, while a negative curvature proves instability only when its direction respects the active contact constraints.'),
entry('conditional_elimination',36,'before',
 'Relaxation is conditional on the occupied branch and its contact set. We first enforce compatibility, then minimize over the internal carrier and terminal coordinates with the openings retained. A positive-definite internal Hessian gives a local conditional minimum and the Schur complement below; nonsingularity alone would define only a stationary elimination. The resulting interaction therefore includes the deformation allowed by the complete specimen, rather than an independently prescribed pair spring.'),
entry('release_and_fold',46,'after',
 'A vanishing contact reaction makes opening feasible but does not by itself prove a finite snap. The released direction must be tested against the complete constrained curvature, and a finite event requires a connected candidate with its own reaction and output. Conversely, a fold concerns loss of regularity on a specified free chart. Keeping these tests distinct separates contact unloading, instability and the motion observed during a transition.'),
]

assembly=(
 'Adding slits does not introduce a second interaction law. Carrier segments and mouth connections are assembled on one compatible coordinate graph, with each shared interface translation and rotation represented once. The total energy is then subjected to the actual external grips and evolving contact set. Conditional elimination is performed only after assembly; summing independently clamped cell responses would suppress the interface motion that redistributes loading. The general derivation and saved interface-replay test are retained in Sections S2 and S6. '
 'Verification is separated from transfer. The existing three-slit comparisons include analytical and finite-element trajectories registered to the same experimental head observers. For the selected RLR–TrBc bottom head, their RMS errors are 0.48 and 0.63 mm, respectively. The RLL–TcBr record follows another measured branch and gives 17.44 and 18.23 mm, so the comparison does not establish uniform predictive accuracy. The frozen RL 8/6 terminal-width transfer has separate mouth-trajectory errors of 1.792 and 1.350 mm. These checks retain their original calibration assignments; the physical-terminal family fits are retrospective, and the four-slit overlays remain conditional on unresolved specimen, grip and scale registration (Section S5).')
recovered=json.loads((P/'recovered_multislit_si_insertions.json').read_text(encoding='utf-8'))
assembly=recovered['main_bridge'].replace('(Section S6)','(Section S6.3)')
ledger=[
 {'main_old':'1','si':['S4','S5'],'status':'Equivalent observer formulas plus A definition in S1.2; retain core Main observer definition.'},
 {'main_old':'2','si':[eq['S7']],'status':'Same quadratic director plus differential position map; text explains integration.'},
 {'main_old':'3','si':[eq['S8']],'status':'Same integrated beam energy.'},
 {'main_old':'4','si':['S9','S10'],'status':'Exact Main OMML transferred as S10; SI S9 gives variation.'},
 {'main_old':'5','si':[eq['S12']],'status':'Same alignment energy; orientation mixed derivative next.'},
 {'main_old':'6','si':[eq['S15']],'status':'Same complete energy plus closure.'},
 {'main_old':'7','si':[eq['S18'],eq['S23']],'status':'General gap complementarity and angular Lagrangian; same normalized sign convention stated.'},
 {'main_old':'8','si':[eq['S23'],eq['S21']],'status':'Angular constraint Hessian and projected KKT tangent; affine angular-contact Hessian vanishes.'},
 {'main_old':'9','si':[eq['S24'],eq['S25']],'status':'Opening Schur exact; kU mixed derivative remains explained in source block122 with native inline equations.'},
 {'main_old':'10','si':['S29'],'status':'Exact Main OMML transferred.'},
 {'main_old':'11','si':[eq['S28']],'status':'Same open-coordinate and contact-resistance derivative.'},
 {'main_old':'12','si':['S30','S31'],'status':'General output identity plus exact Main OMML transferred as S31.'},
 {'main_old':'13','si':[eq['S19'],eq['S20']],'status':'Critical cone and positivity test, with full-coordinate perturbation and complete Lagrangian Hessian.'},
 {'main_old':'14','si':[eq['S29'],eq['S33']],'status':'Same constitutive density and plane-stress condensation.'},
 {'main_old':'15','si':[eq['S39']],'status':'Higher-precision same pair tangent with both eigenvalues.'},
 {'main_old':'16','si':[eq['S40']],'status':'Same volume metric generalized mode problem plus normalization.'},
 {'main_old':'17','si':[eq['S42']],'status':'Same source/saddle/candidate energies.'},
 {'main_old':'18','si':[eq['S42']],'status':'Same derivative identities.'},
 {'main_old':'19','si':[eq['S45']],'status':'Equivalent contact barrier k<0; k=-κ gives Main form.'},
 {'main_old':'20','si':[eq['S44']],'status':'Same fold asymptote with distinct coefficient names af/cf.'},
 {'main_old':'21','si':[eq['S47']],'status':'General Burnside formula; 16,0,4,4 fixed counts stated immediately before.'},
 {'main_old':'22','si':[eq['S48']],'status':'Same general count plus n=1–4 values.'},
 {'main_old':'23','si':[eq['S49']],'status':'Same energy/contact covariance with k group-action notation.'},
 {'main_old':'24','si':[eq['S50'],eq['S51']],'status':'Full and relaxed Hessian congruences; source/saddle/candidate energy preservation stated immediately after.'},
 {'main_old':'25','si':[eq['S55']],'status':'Same common threshold interval plus binary readout.'},
 {'main_old':'26','si':[eq['S60'],eq['S61']],'status':'Krel exact expression retained in derivation paragraph between S63 and S64; native display remains in Main unless separately transferred.'},
 {'main_old':'27','si':[eq['S62']],'status':'Same observer transfer.'},
]
d={'main_bridge_paragraphs':paras,'assembly_verification_bridge':{'text':assembly,'word_count':len(assembly.split()),'placement':'Beginning of new Main 2.4 Multislit assembly and symmetry','scope':'The separately registered finite-chord N3/O3 sources have now been independently recovered and checked. They are distinct from director-model and experimental head-error comparisons. W8→W10 is not established; do not relabel RL8/6 as W8→W10.'},'equation_preservation_ledger':ledger,'section_reference_map':manifest['old_section_to_new'],'equation_number_map':eq,'figure_number_map':manifest['figure_number_map'],'transferred_main_figures':manifest['transferred_main_figures'],'not_automatic':[
 'The 9/22 Main uses 37 corotational coordinates, while its SI also contains the 29-coordinate director model. The current implementation is the latter; do not copy the former coordinate count or chord law as its derivation.',
 'Do not add the generic EA integral axial/transverse coupling as a newly claimed implemented term. Use actual alignment mixed derivative, direct opening form and nonlinear closure.',
 'General component assembly is valid at a common state with correct shared coordinates; independently clamped cells are not compatible assembly components.',
 'The 110-mm continuum descending equilibria, 120-mm terminal ROM, particle-free C4 dynamics and five-slit reference operators remain distinct registered models.',
 'W8→W10 remains unverified. The recovered O3 descent is a model-local fixed-input route after retrospective geometry identification. Existing physical-terminal family fits are in-sample; selected numerical transfers do not create an unseen physical test set.'
]}
(P/'main_mechanics_bridges_and_preservation_ledger.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
print('Assembly paragraph words:',len(assembly.split()))
