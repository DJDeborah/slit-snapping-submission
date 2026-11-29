from pathlib import Path
import json,csv,hashlib
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def csvwrite(p,rows):
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
events=read(ROOT/'Data/First_Interval_Quantitative_Comparison.json')
er=[]
for n,e in events.items():
    r=dict(case=n,before_frame=e['before_frame'],end_rapid_frame=e['end_rapid_frame'],
        U_before_mm=e['before']['printed_geometry_U_mm'],U_end_mm=e['end_rapid']['printed_geometry_U_mm'],
        delta_Qx_mm=e['delta_Q_S1lower_x_mm'],delta_Qmirror_x_mm=e['delta_Qmirror_S5upper_x_mm'],
        delta_Q_even_x_mm=e['delta_Q_even_x_mm'],delta_Q_odd_x_mm=e['delta_Q_odd_x_mm'],
        delta_central_mouth_centroid_x_mm=e['delta_central_mouth_centroid_x_mm'],
        aperture_increment_Neff=e['finite_aperture_increment_Neff'],aperture_increment_odd_power_fraction=e['finite_aperture_increment_odd_power_fraction'],
        source_P_before_N_depth1=e['before']['source_P_N_depth1'],source_P_end_N_depth1=e['end_rapid']['source_P_N_depth1'],source_reaction_drop_fraction=e['source_reaction_drop_fraction'],
        source_delta_SE_Nmm=e['source_delta_SE_Nmm'],source_delta_WK_Nmm=e['source_delta_WK_Nmm'],source_peak_KE_Nmm=e['source_peak_KE_before_to_displayafter_Nmm'],KE_over_IE_at_peak_KE=e['KE_over_IE_at_peak_KE'],
        source_unassigned_balance_before_Nmm=e['before']['source_work_minus_SE_KE_AE_VD_Nmm'],
        source_unassigned_balance_end_Nmm=e['end_rapid']['source_work_minus_SE_KE_AE_VD_Nmm'],
        source_unassigned_balance_increment_Nmm=e['source_work_minus_delta_SE_delta_KE_Nmm'])
    r.update({f'delta_g{i+1}_mm':x for i,x in enumerate(e['delta_g_mm'])});er.append(r)
csvwrite(ROOT/'Data/First_Interval_Compact_Table.csv',er)

equations=dict(
    reflection=dict(mapping='My:(x,y)->(x,H-U-y)',not_left_right=True,Q='S1 lower lip material node',Qstar='S5 upper lip material node',Xplus='(uQx+uQstarx)/2',Xminus='(uQx-uQstarx)/2',central_output='S3 mouth-centroid x displacement is even'),
    continuum=dict(material_energy='W3=C10*(J^(-2/3)*tr(F^T F)-3)+(J-1)^2/D1',plane_stress='Wps(F2)=stationary/min_lambda3>0 W3(blockdiag(F2,lambda3)); dW3/dlambda3=0',
        full_potential='Pi_delta(phi;U)=t0*integral_Omega_delta Wps(grad phi)dA + I_boundary_delta(U)(phi) + I_nonpenetration_delta(phi)',
        control='U prescribed; reaction P is not an imposed dead load. Do not add -P*U.',
        dynamic_balance='Recorded histories retained. ALLWK-ALLSE-ALLKE-ALLAE-ALLVD is an unassigned remainder; not a barrier.'),
    actual_beam=dict(full_energy='E=.5*q^T*K_delta*q+sum_i b*k_i*w^2*z_i^4*exp(-z_i); z_i=max(theta_i,0)/w',
        K_contains=['carrier axial and bending energy','lip/carrier alignment','quadratic slit opening','signed nearest-neighbour coupling','positive polynomial-angle Ritz bending terms'],
        finite_rotation='Trigonometric geometric closure C_delta(q,U)=0',contact='theta_i>=lb_i',
        caveat='Frozen N2 ordinal eta,k,alpha and effective ports explicitly break My already. Exact delta=0 continuum parity theorem cannot be imposed on these untransformed coefficients.'),
    geometry_family=dict(gaps='ell(delta)=[9-delta,9+delta,9-delta,9+delta] mm',delta_uniform_mm=0,delta_staggered_mm=5.4,canonical_code='RLRLR',covariance='My sends delta to -delta'),
    full_covariance='E_delta(qplus,qminus;U)=E_minusdelta(qplus,-qminus;U); P*A_delta(U)=A_minusdelta(U)',
    exact_elastic_split=dict(E_even='.5*(E_delta(qplus,qminus)+E_delta(qplus,-qminus))',E_odd='.5*(E_delta(qplus,qminus)-E_delta(qplus,-qminus))',
        domain='Finite elastic energy on a common smooth chart; do not subtract +infinity indicators.',selection='E_even even in qminus and delta; E_odd odd in qminus and delta'),
    expansion='E_delta=E_0(qplus,qminus)+delta*Psi_odd(qplus,qminus)+delta^2*Psi_even(qplus,qminus)+...; allowed:delta*b^T*qminus,delta*qplus^T*C*qminus,qplus*qminus^2',
    tangent=dict(HL='H_L=E_qq+sum_a lambda_a*C_a,qq-sum_b mu_b*h_b,qq',
        symmetric_sector_rule='H_plusminus=0 only at an invariant equilibrium with invariant active constraints and invariant feasible tangent/critical cone.',
        relaxed_odd_response='qminus=-delta*H_minusminus^(-1)*b+O(delta^2), away from soft/singular/contact-transition points',
        relaxed_even_curvature='H_plusplus-H_plusminus*H_minusminus^(-1)*H_minusplus',
        not_implied=['earlier snap','more independent snaps','particular left/right output sign','certified odd eigenmode stability','pitchfork or fold classification']),
    finite_U_native_stability='Full contact active pairs/multipliers, residual and consistent tangent absent in saved export. No critical-cone stability certificate reconstructed.')
write(ROOT/'Data/Full_Energy_Parity_Equations.json',equations)

claims=[
 dict(claim='My does not forbid transverse motion; single-point output combines even and odd parts.',evidence=['02_Transverse_Output_Parity','Near_Common_Input_Native_Frames'],numbers='At nearU5.5, central transverse output=12.407/12.975mm but Q=2.266/-0.065mm.',limit='Top-bottom reflection; no inference from left-right reflection or current ink-marker pairing.',next_test='Transform whole BVP and follow both Q and Qstar.'),
 dict(claim='The inner-cut translation changes first-event aperture recruitment and signed material output.',evidence=['First_Interval_Quantitative_Comparison'],numbers='DeltaQx=+.538779/-1.357090mm; Neff=1.00397/1.59055; S2 increment=.144289/4.883401mm.',limit='One combined rapid interval; not an additional resolved sequential snap or full-field unstable-mode participation.',next_test='Matched uniform/+delta/-delta records with exact material labels.'),
 dict(claim='In this controlled pair, onset timing changes little while reaction loss and output change substantially.',evidence=['First_Interval_Compact_Table'],numbers='Interval startU=3.974888/3.971353mm; reaction losses43.9549%/68.2426%.',limit='Saved dynamic intervals with exploratory output detector, not equilibrium critical displacement.',next_test='Refine loading duration and event field time resolution; tangent continuation for equilibrium claims.'),
 dict(claim='Unloaded elasticity allows even-odd mixing after the registered symmetry-breaking translation.',evidence=['Unloaded_Parity_Stiffness.json'],numbers='Relative crossblock~8.65e-14 versus.0588255; mirrored child .0594566.',limit='Unloaded small-signal stiffness; cannot infer finite-input branch/event/landing.',next_test='Obtain equilibrium residual, active-contact pairs and Lagrangian tangent along the reached branch.'),
 dict(claim='First rapid intervals release stored elastic energy while work input continues.',evidence=['First_Interval_Quantitative_Comparison','Native_Transverse_Energy_States'],numbers='Source DeltaSE=-.030929/-.184032Nmm, DeltaWK=+.031469/+.025613Nmm; peakKE/IE=.03241/.08341.',limit='Moving U, implicit dynamics, unreported energy channels; not fixed-U barrier or intrinsic dissipation.',next_test='Same-U source/saddle/candidate stationary energies and a completed energy-channel audit.')]
write(ROOT/'Data/Claims_Evidence_Limits.json',claims)

significance=dict(
 question='Which part of the multislit response changes when axial reflection is explicitly broken?',
 decision='Specify both recruited openings and signed material output instead of selecting a design by a snap threshold or final aperture word alone.',
 baseline='A five-slit uniform RLRLR parent with equivalent clamped end faces and homogeneous material.',
 mechanism='Joint translation of the inner cuts breaks My, permits odd forcing and even-odd compatible-deformation coupling, and redistributes finite opening participation along the reached path.',
 observable='First rapid-interval mouth increments, finite-increment Neff, fixed-material Qx and its reflected pair even/odd outputs, reaction loss, stored and kinetic energy histories.',
 scope='Two completed native implicit-dynamic numerical records; source H100/W12.5/depth1, fields mapped0.6. No response fitting, new FEM solve, matched manufactured uniform control or equilibrium critical-point certification.',
 claim='For this registered pair the main recorded change is aperture recruitment and signed transverse output of the first release, while onset core shortening is nearly unchanged.',
 evidence_tier='holdout',
 evidence=[dict(id='E1',role='holdout',source='Completed uniform15 and staggered6 native ODB fields and histories, reused without output fitting; source hashes in QA/Native_Mechanism_Registration.json.'),dict(id='E2',role='holdout',source='Unloaded continuum aperture operator and independently mirrored mesh, original symmetry report Data/Unloaded_Parity_Stiffness.json; linear scope only.')],
 rivals=[dict(explanation='The recruitment/output difference is mainly a transient-rate or contact discretization effect rather than a transferable quasi-static mechanism.',discriminating_test='With identical registered geometry/material/end faces, double ramp duration and refine contact/mesh, compare the sign of DeltaQx and S2/S4 increments; current evidence does not exclude this rival.'),dict(explanation='Frozen ordinal beam coefficients, fixture asymmetry or print inhomogeneity create additional odd forcing.',discriminating_test='Use an exactly symmetric coefficient assignment as an independently labelled control and uniform/+delta/-delta specimens with identical printed material/end fixtures, rather than choosing coefficients to match the observed branch.')],
 falsifier=dict(metric='Exploratory future test: normalized change of the first-interval DeltaQx under doubled ramp duration or mesh refinement',comparator='>',threshold=.1),
 controls=['Same slit code, slit span, C10/D1, complete end-face constraints and prescribed source protocol across the existing numerical pair.','A matched negative-delta finite nonlinear path has not yet been computed; the unloaded mirror control is separately bounded.'],
 calibration_cases=[],holdout_cases=['native_uniform15','native_staggered6'],
 threshold_status='Exploratory prospective10% transfer criterion, not retrospectively chosen to accept the existing result.')
write(ROOT/'significance.json',significance)

registration=read(ROOT/'QA/Native_Mechanism_Registration.json')
rows=list(csv.DictReader((ROOT/'Data/Native_Transverse_Energy_States.csv').open(encoding='utf-8-sig')))
native=read(ROOT/'Data/Near_Common_Input_Native_Frames.json');derived=read(ROOT/'Data/Equal_Input_Smooth_Interpolation_DERIVED.json')
u=[r for r in rows if r['case']=='uniform15']
qa=dict(native_states=len(rows),uniform_states=len(u),staggered_states=len(rows)-len(u),no_new_solve=True,no_response_fit=True,
 event_detector='Inherited exploratory archive rule: max_i abs(g_i[k]-g_i[k-1])>.75 source-mm per stored interval; hits grouped if separated<.16s. Mapped threshold.45mm; an observable detector, not a physical critical-point condition.',
 Q_plus_odd_reconstruction_error_mm=max(abs(float(r['Q_S1lower_x_mm'])-float(r['Q_even_x_mm'])-float(r['Q_odd_x_mm'])) for r in rows),
 uniform_max_abs_Q_odd_mm=max(abs(float(r['Q_odd_x_mm'])) for r in u),
 near_common_native_max_nonlocal_crossings=max(r['proper_nonlocal_boundary_crossing_count'] for r in native),
 derived_common_input_no_cross_snap=True,derived_common_input_max_U_bracket_mm=max(r['bracket_U_mm'][1]-r['bracket_U_mm'][0] for r in derived),
 conditional_printed_KE_not_generated=not any('conditional_printed_ALLKE' in k for k in rows[0]),
 history_field_max_time_mismatch_s=registration['history_field_max_time_mismatch_s'],
 finite_U_stability_not_claimed=True,barrier_not_claimed=True,uniform_matched_experiment_not_claimed=True,
    reviewed_figures=['01_First_Interval_Recruitment_Output_Energy.png','02_Transverse_Output_Parity.png','Word_Mechanism.png'],
 visual_QA='PNG inspected. Fixed label overlap and shortened panel titles. Transverse parity figure axes/correspondence clear. Main figures stop before detected proper nonlocal crossing, with screening limitation retained.',
 hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['Data','Figures'] for p in (ROOT/folder).iterdir() if p.is_file()})
write(ROOT/'QA/Final_Mechanism_QA.json',qa)
print(json.dumps({k:v for k,v in qa.items() if k!='hashes'},ensure_ascii=False,indent=2))
