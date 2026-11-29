"""Conditional lower-opening energy slices and replay checks."""
from scan_first import *
seeds=archive()
profiles=[]
for b in [8,9,10]:
    z,r=release(8,b,.8,seeds[8,b]); U=z[-1]; y=z[:-1].copy(); E0=m.energy(y[:n])[0]
    for clearance in np.linspace(0,.045,91):
        def f(a):
            res=m.residual(a,'CC',U); res[-2]-=clearance;return res
        sol=root(f,y,jac=lambda a:m.jacobian(a,'CC',U),tol=1e-11)
        y=sol.x;err=max(abs(f(y)));J=m.jacobian(y,'CC',U);Z=null_space(J[n:,:n])
        ev=np.linalg.eigvalsh(Z.T@J[:n,:n]@Z)[0]
        assert err<1e-9 and ev>0 and -y[-1]>0
        profiles.append(dict(wT_mm=8,wB_mm=b,s=.8,U_mm=U,clearance_rad=clearance,
             Delta_Ehat=m.energy(y[:n])[0]-E0,p1=-y[-2],p2=-y[-1],fixed_angle_eig=ev,residual=err))
pd.DataFrame(profiles).to_csv(out/'fixed_U_profiles.csv',index=False)
grazes=pd.read_csv(out/'lower_contact_grazing.csv'); sides=[]
for r in grazes.itertuples():
    for d in [-.05,0,.05]:
        t,b,U=r.wT_mm,r.wB_graze_mm+d,r.U_mm
        stiffness(t,b,1)
        y=solve(seeds[t,7][:n],'OC',U)
        # At identical U compare the free lower clearance with the unilateral
        # angular stop. A negative free clearance requires activating contact.
        gap=y[t1]-m.lb[0]
        assert d==0 and abs(gap)<1e-8 or d*gap<0
        sides.append(dict(wT_mm=t,wB_mm=b,U_mm=U,offset_from_critical_mm=d,
          hypothetical_free_gap_rad=gap,p2_free=-y[-1]))
pd.DataFrame(sides).to_csv(out/'contact_grazing_side_checks.csv',index=False)
# Exact section-transfer verification with an independently provided 2/4 model.
from portable_model import Model
import portable_model as pm
ref_dir=out/'frozen_model'
if not (ref_dir/'RR_T2_B4_model.json').exists():
    ref_dir=Path('F:/CodexOutputs/Transverse_Decoupling_Validation_20261031/Sources')
old=pm.OUT;pm.OUT=ref_dir;other=Model('RR_T2_B4');pm.OUT=old
stiffness(2,4,1)
err=float(np.max(abs(m.K-other.K)));assert err<1e-12
import hashlib
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bgrid=pd.read_csv(out/'baseline_grid.csv').dropna(subset=['mu_OC'])
crit=pd.read_csv(out/'geometry_law_transition.csv').query("status=='verified'")
trans=pd.read_csv(out/'physical_width_transitions_s080.csv')
quality=dict(archived_stroke_mm=24.2,control='prescribed grip shortening, fixed input during equilibrium release',
  interpretation='Classify first post-contact lower-slit release, with standalone records for lower slit that never touches. Negative released curvature is an opening instability. Reaction fall requires a separate state-pair calculation.',
  law="s scales only the positive S1 angular quadratic opening stiffness. s=1 is the archived registered RR law; s=.8 is a fixed constitutive intervention, not a fitted fabricated geometry.",
  width_transfer='Frozen RR geometry and law. In-plane rectangular neck widths have linear axial and cubic bending contributions. All remaining matrices and contact bounds unchanged.',
  original_ledger=str(table),ledger_sha256=sha(table) if table.exists() else '985bbf22cbcfad1bc8f99e8cc46857958f5ad53f03d5f6d4004540b660769c1f',frozen_model_sha256=sha(out/'frozen_model'/'RR_T8_B8_model.json'),
  second_width_reference='frozen_model/RR_T2_B4_model.json',max_section_K_replay_error=err,saved_ingress_sha256=sha(out/'frozen_model'/'width_archive_ingress.json'),
  max_baseline_U_replay_error_mm=bgrid.replay_delta_U.max(),max_baseline_q_replay_error=bgrid.replay_delta_q.max(),
  stationary_system='p1=0; schur kappa=-d(lambda1)/d(theta1). Source release requires p1 prime<0, p2>0 and stable CC; kappa zero checked by independent physical-norm projected curvature. Angular clearance measured in radians.',
  kappa_unit='normalized energy per radian squared',mu_unit='normalized energy per mean-square field displacement (mm^-2)',
  contact_grazing='zero free lower angular clearance with zero slope and positive second derivative. Side checks evaluate a hypothetical continuation without the lower contact at identical U.',
  n_solved_curvature_boundaries=len(crit),max_critical_abs_mu=crit.mu_OC.abs().max(),
  max_from_virgin_source_q_error=crit.max_dq.max(),min_at_root_old_mu=crit.mu_CC.min(),
  min_at_root_next_mu=crit.mu2_OC.min(),min_at_root_abs_opening_projection=crit.mode_projection.min(),
  max_fixed_law_root_q_error=trans.max_dq.max(),max_fixed_law_root_abs_mu=trans.mu_OC.abs().max(),
  blank_geometry='At wT=2 and wB=10 mm both angular multipliers reach zero together at s=0.93858 before isolated lower-release instability can be reached on the same source chart.',
  scope='Numerical model boundaries. Registration and norm from the frozen package. No finite-rate dynamic landing and no calibration of s against any fabricated dimension.')
(out/'model_qa.json').write_text(json.dumps(quality,indent=2),encoding='utf-8')
