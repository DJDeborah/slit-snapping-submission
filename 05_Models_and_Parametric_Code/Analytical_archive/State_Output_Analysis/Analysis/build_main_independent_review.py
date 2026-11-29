"""Independent content review; does not edit the manuscript."""
from pathlib import Path
import hashlib,json,zipfile,xml.etree.ElementTree as ET

A=Path(__file__).resolve().parent
W=A.parents[1]
p=W/'State_Architecture_Revision_20261021/Manuscripts/State_Based_Main_20261021.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
with zipfile.ZipFile(p) as z:doc=ET.fromstring(z.read('word/document.xml'))
ps=doc.find('w:body',ns).findall('w:p',ns)
text=[''.join(t.text or '' for t in x.iter() if t.tag in ['{'+ns['w']+'}t','{'+ns['m']+'}t']) for x in ps]
issues=[]
def issue(i,priority,kind,why,new,evidence):
 old=text[i]
 assert text.count(old)==1
 issues.append({'paragraph_index_zero_based':i,'priority':priority,'kind':kind,'anchor':old[:125],
   'old_text_including_linearized_native_math':old,'proposed_text':new,'reason':why,'evidence':evidence,
   'apply_note':'Match text/anchor rather than index after edits. Preserve any existing native math objects; proposed text is not an instruction to replace math by plain text.'})

issue(92,'required','mathematical_condition',
 'Positive internal conditional stiffness alone does not guarantee the open-site inverse produces a nonnegative quadratic form. The statement also silently assumes nonnegative fixed-opening stiffness; a negative fixed-opening term is a distinct route to negative tangent.',
 'The preceding results specify where the structure moves; an actuator must also meet the reaction required for each action. On a regular equilibrium branch with a positive-definite open-site tangent, opening relaxation subtracts a nonnegative quadratic form from the fixed-opening compression stiffness (Equations (S63) and (S64)). When that fixed-opening stiffness is nonnegative, the tangent becomes negative only if the relaxation term exceeds it. This force condition differs from the contact-resistance condition selecting the next release and the output map selecting motion. The mixed term in Equation (2) contributes together with carrier and terminal deformation and closure curvature; no single monomial is claimed necessary.',
 ['Main Equations(5)–(6); Schur complement algebra', 'Conditional Schur formula Cbar−k_U^T K_OO^{-1} k_U requires K_OO positive definite for the correction to be nonnegative.'])

issue(67,'required','model_cohort_conflation',
 'The antecedent “this extension” points to the newly recovered finite-chord N3 model, but the quoted experimental head residuals come from the older analytical pipeline. The recovered N3 manifest explicitly marks its legacy analytical comparison as unusable as validation of the new nodal model. Its mean-mouth FEM fit is a different observer and cohort.',
 'Separate historical experimental comparisons retain a different analytical-model and observer registration. At the selected N3 RLR–TrBc lower head, the archived analytical and FEM RMS errors are 0.48 and 0.63 mm; RLL–TcBr follows a different measured branch and gives 17.44 and 18.23 mm. A further frozen RL 8/6 terminal-width transfer gives mouth-trajectory errors of 1.792 and 1.350 mm. These comparisons retain their original calibration assignments and do not validate the finite-chord mouth fit described above, establish uniform accuracy or constitute an unseen experimental test set (Sections S3 and S6).',
 [str(A/'Recovered_N3_O3_Source_Audit.json'),
  r'H:\OneDriveTemp\D2\Research\slide6\2026-9-23\Multislit_Calibration_Matching_2026-09-25\N3_Printed\Results\Calibrated\PG3_RRR_TcBr_S43D10_manifest.json#metadata.print_test.legacy_model_usable_as_latest_validation',
  'Reviewed SI historical N3 head residual paragraph; experimental versus numerical mouth comparison are distinct.'])

issue(104,'recommended','cross_model_energy_scope',
 'The manuscript correctly registers director, finite-chord and hyperelastic continuum models separately, but an unqualified concluding “one energy” can imply one common numerical model across them.',
 'A continuous carrier selects sequential slit instability through the deformation it can accommodate. Compatible relaxation determines how one opening changes its neighbors\' resistance; contact-admissible curvature distinguishes continuous release from instability. The connected configurations then determine reaction and output changes. Within each registered model, these quantities derive from its assembled energy but play different design roles, as demonstrated by kinematic restrictions, terminal comparisons and collective continuum modes.',
 ['Main paragraphs18,51,66 explicitly distinguish numerical formulations.'])

issue(61,'recommended','asymptotic_scope',
 'A quadratic barrier versus input distance additionally needs regular first-order vanishing of the contact resistance and a finite nonzero negative released curvature. Negative released curvature alone does not determine the loading exponent.',
 'The loading dependence further separates triggers. Near a regular contact release, linearly vanishing opening resistance and a finite negative released curvature give a quadratic barrier in the remaining distance to release; a nondegenerate interior fold gives the three-halves law. The selected reduced channels have fitted exponents 2.002 and 1.501, respectively (Section S5) [43]. Static channels quantify access and stationary state differences; inertia, relaxation and imperfections additionally affect transition timing [44, 45, 46, 47, 48].',
 ['Local expansion ΔΠ=p(U)s+κs²/2 with p proportional to Uc−U and κ<0 finite gives B‡=−p²/(2κ).'])

issue(34,'recommended','duplicate_argument',
 'Its first sentence repeats paragraph33 almost verbatim. Deleting only this repetition strengthens the resistance→release→stability sequence without removing evidence.',
 'A regular release occurs when the total resistance vanishes; the local slit contribution can still be positive because carrier and terminal relaxation cancel it. A zero contact resistance therefore establishes access to an opening direction, not a finite snap. Stability must be tested on the critical cone of feasible perturbations:',
 ['Main paragraphs33–34; no evidence deletion.'])

issue(43,'optional','section_balance',
 'The exact N3 failure numbers recur in paragraph67 and SI. Section2.2 is clearer when it concludes its own two-slit calibration scope; keep the complete failed-case values in2.4 andSI.',
 'The force comparisons use one fitted displacement/force mapping across the four cases, and the two-slit video and machine records have independent clocks (Figure S3). They establish boundary-dependent participation and opposing head motions, rather than independent absolute-force prediction or synchronized force–motion jumps.',
 ['Main paragraph67 preserves the17.44/18.23mm failure; the SI retains the full cohort.'])

issue(21,'optional','derivative_coordinate_definition',
 'The coefficient is correct specifically for the mixed derivative with respect to opening ϑi and director difference Δφi. Naming only “opening–director derivative” leaves the derivative variable ambiguous.',
 'The mixed derivative with respect to ϑi and Δφi is −kαiσi/2: reversing R to L at fixed rotations changes the alignment energy by EαiR−EαiL=−kαiϑiΔφi. Carrier bending and terminal deformation determine the rotation difference actually reached. The complete normalized energy is',
 ['Direct differentiation of native Main Equation(2). Preserve its existing inline native R−L formula.'])

issue(76,'optional','observation_terminology',
 '“Opening topology” risks implying a full path or topological classification. The evidence here is a reached opening word/prefix, including incompleteA; the paper otherwise makes this distinction carefully.',
 text[76].replace('five observed opening topologies','five observed opening words'),
 [str(A/'Independent_Cohort_Boundary_Audit.json'),str(A/'weekly_update_ledger.json')])

result={
 'source_docx':{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()},
 'review_scope':'Independent full Main scientific/argument review including native equation text. SI cross-reference numbering is explicitly pending and not reported as a problem. No DOCX edits and no new simulations.',
 'overall':'The six-section argument is coherent and preserves the significance of joint force/motion while substantially improving cohort boundaries. Two required qualifications prevent a mathematical overstatement and an old/new model-validation conflation; further recommendations improve precision and remove repetition.',
 'actionable_replacements':issues,
 'positive_findings':[
   'Equation2 mixed term and R/L energy difference are algebraically correct; no universal only-coupling theorem is asserted.',
   'Conditional relaxation, contact release, critical-cone instability, source/saddle/candidate and dynamic landing are distinguished.',
   'Independent 16-case terminal-edge symmetry cohort is correctly separated from18 physical records and one-sided-shoulder overlays.',
   'New five-slit and assembly prototypes are not described as completed physical experiments.',
   'Fixed mean-mouth, head and individual lip-point outputs are registered separately; Figure5 explicitly saysQ is not a two-lip average.',
   'Two force drops, lower later peaks and negative every-stored-step increments are distinguished;120mm ROM reloading is retained.',
   'N4 barrier mesh sensitivity and N3 failed physical comparison remain visible.',
   'The newly recovered finite-chord comparison admits its excluded-terminal degradation instead of presenting calibration as general prediction.',
   'Nonreciprocity and loaded switching remain untested prospects rather than demonstrated devices.'
 ],
 'six_section_balance':[
   {'section':'2.1','job':'Compatible mechanism→resistance→feasible stability','note':'Remove paragraph34 first-sentence duplication; otherwise the theoretical backbone remains explicit.'},
   {'section':'2.2','job':'Terminal and design controls→event access/useful aperture','note':'N3 failure can remain only in2.4+SI to avoid interrupting this argument.'},
   {'section':'2.3','job':'Stationary barriers→released energy→force/output','note':'Keep the asymptotic assumptions and mesh boundary.'},
   {'section':'2.4','job':'Assembly/finite-chord transfer→complete symmetry→interface constraints','note':'Most conceptually dense section; explicit separation of experimental head residuals from new numerical mouth calibration is essential.'},
   {'section':'2.5','job':'One fixed-word controlled geometry comparison→opening/output operators','note':'Clear single-figure argument; no additional figure needed.'},
   {'section':'2.6','job':'Joint force decline and output reversal→bounded switching target','note':'Strong significance lead; retain discrete sampling versus equilibrium/dynamic distinctions.'}
 ],
 'preservation_review':{'main_figures':6,'core_topics_lost':[],
   'critical_SI_dependencies':['complete old numbered derivations','same-state restrictions and no-root-correction controls','allN3/N4 comparisons','barrier mesh/contact convergence','exact16 source registration','finite-chord model/source register','allmultislitmesh/penalty/censoredcontrols','raw two-rail/C4forcehistory and dynamicqualifications'],
   'limitation':'This Main review verifies narrative preservation and source distinctions. It does not certify the later SI merge or source-to-render layout; those require their separate QA.'},
 'counts':{'required':sum(x['priority']=='required' for x in issues),'recommended':sum(x['priority']=='recommended' for x in issues),'optional':sum(x['priority']=='optional' for x in issues)}}
(A/'Main_Independent_Review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result['counts']))
