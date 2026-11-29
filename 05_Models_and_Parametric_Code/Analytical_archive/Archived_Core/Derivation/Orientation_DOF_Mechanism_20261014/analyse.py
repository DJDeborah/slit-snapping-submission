"""Same-state curvature audit; no new FEM, fitting, or geometry change."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
from scipy.linalg import null_space
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
SOURCE = Path(r'H:/OneDriveTemp/D2/Research/slide6/2026-9-18 Full Mathematical Derivation/Midpoint_Model_Evidence_20261014')
sys.path.insert(0, str(SOURCE/'Code'))
from ablation import Reduced

def inertia(a, tol=1e-10):
    eig = np.linalg.eigvalsh(a)
    return dict(negative=int(sum(eig < -tol)), zero=int(sum(abs(eig) <= tol)), positive=int(sum(eig > tol)))

inputs = [SOURCE/'Code/ablation.py', SOURCE/'Sources/portable_model.py']
results = []
for case in ['RL_T8_B8', 'RR_T2_B4']:
    for variant in ['full', 'one_element']:
        inp = SOURCE/'Data'/f'{case}_{variant}_events.json'
        inputs.append(inp)
        inputs.append(SOURCE/'Sources'/f'{case}_model.json')
        ev = next(e for e in json.loads(inp.read_text())['events'] if e['kind']=='release' and e['slit']==2)
        m = Reduced(case, variant)
        r = m.solve(m.P.T@np.array(ev['source']['q']), ev['U_mm'], 'OC')
        _, J, Hc = m.geo(r['z'], ev['U_mm'])
        HE = m.energy(r['z'])[2]
        HG = np.einsum('k,kij->ij', r['lm'][:2], Hc)
        HL = HE+HG
        C = np.vstack([J,m.T]); D = np.vstack([np.zeros((2,2)),np.eye(2)])
        L = C.T@np.linalg.solve(C@C.T,D)
        Z = null_space(C); Hb = Z.T@HL@Z
        Q = L-Z@np.linalg.solve(Hb,Z.T@HL@L)
        K = Q.T@HL@Q
        eig,vec = np.linalg.eigh(K); v = vec[:,0]
        if v[1]<0: v=-v
        dz = Q@v; dq = m.P@dz
        components = {k:float(dq@a@dq) for k,a in m.m.components.items()}
        components['local_nonlinear_law'] = float(dz@HE@dz)-sum(components.values())
        material = float(dz@HE@dz); geometric=float(dz@HG@dz); total=float(dz@HL@dz)
        Zfree = null_space(J)
        free_inertia = inertia(Zfree.T@HL@Zfree)
        internal_inertia, reduced_inertia = inertia(Hb),inertia(K)
        assert free_inertia == {k:internal_inertia[k]+reduced_inertia[k] for k in free_inertia}
        assert np.max(abs(J@dz))<1e-10 and np.max(abs(m.T@Q-np.eye(2)))<1e-10
        assert abs(material+geometric-total)<1e-12
        assert abs(total-eig[0])<1e-12
        assert internal_inertia['negative']==0 and internal_inertia['zero']==0
        qa=np.array(ev['source']['q']);qb=np.array(ev['target']['q'])
        finite_changes={k:float(.5*(qb@a@qb-qa@a@qa)) for k,a in m.m.components.items()}
        finite_changes['local_nonlinear_law']=float(ev['delta_energy'])-sum(finite_changes.values())
        results.append(dict(case=case, variant=variant,U_mm=ev['U_mm'],source_chart='OC',
            source_residual=r['residual'],contact_resistance=r['p'].tolist(),
            old_chart_min_eigenvalue=r['lambda_min'],internal_min_eigenvalue=float(np.linalg.eigvalsh(Hb)[0]),
            internal_inertia=internal_inertia,full_released_inertia=free_inertia,reduced_inertia=reduced_inertia,
            K_rel_theta=K.tolist(),opening_mode=v.tolist(),full_mode=dq.tolist(),
            material_directional_curvature=material,geometric_directional_curvature=geometric,
            total_directional_curvature=total,material_components=components,
            geometric_over_material=geometric/material,total_over_material=total/material,
            finite_candidate_energy_changes=finite_changes,
            scope='Local contact-release source. Both openings retained; all compatible internal coordinates conditionally relaxed. Negative direction is feasible since theta2 increases and theta1 is already open. Inertia is for the released linear tangent, not an unconstrained contact test elsewhere. Finite target is a static candidate landing, not a new dynamics result.'))

# An exact identity explains where the chirality sign is present in the mouth law.
rng=np.random.default_rng(20261014);errs=[];gaperrs=[]
for _ in range(100):
    tau,pm,pp,theta=rng.normal(size=4);k=10**rng.uniform(-5,-2)
    mean=(pm+pp)/2;delta=pp-pm
    for sigma in [-1,1]:
        direct=.5*k*((tau-sigma*theta/2-pm)**2+(tau+sigma*theta/2-pp)**2)
        rearranged=k*(tau-mean)**2+.25*k*(sigma*theta-delta)**2
        errs.append(abs(direct-rearranged))
    ell=abs(rng.normal());hy=abs(rng.normal());angle=theta/2
    def rot(a):return np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    def gap(sigma):
        arm=np.array([sigma*ell,0.])
        return (np.array([0.,hy])+rot(sigma*angle)@arm-rot(-sigma*angle)@arm)[1]
    gaperrs.append(abs(gap(1)-gap(-1)))

for case in ['RL_T8_B8', 'RR_T2_B4']:
    for variant in ['rotation_slaved', 'straight']:
        inputs.append(SOURCE/'Data'/f'{case}_{variant}_events.json')
out=dict(calculation='New postprocessing of frozen equilibrium event data; same-state directional-curvature and exact local-condensation checks.',
    energy_units='Archived normalized energy. Directional curvatures use unit Euclidean norm in the two opening angles, not a full-field modal mass norm. Only signs, inertia and explicitly normalized ratios are compared.',
    results=results,algebra_checks=dict(equal_mouth_stiffness_identity_max_error=max(errs),equal_arm_local_gap_mirror_error=max(gaperrs)),
    sources=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(set(inputs))])
(ROOT/'curvature_audit.json').write_text(json.dumps(out,indent=2),encoding='utf8')

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
fig,axes=plt.subplots(1,3,figsize=(12,3.8),layout='constrained')
variants=['full','one_element','rotation_slaved','straight']
labels=['Two elements/span','One curved element/span','Midpoint angle averaged','Straight carriers']
colors=['#235f8c','#39a392','#d78b36','#89959e']
for ax,case,title in zip(axes[:2],['RL_T8_B8','RR_T2_B4'],['a  RL upper release / lateral return','b  RR upper release / state exchange']):
    for j,var in enumerate(variants):
        es=json.loads((SOURCE/'Data'/f'{case}_{var}_events.json').read_text())['events']
        found=[e for e in es if e['kind']=='release' and e['slit']==2]
        if found:
            u=found[0]['U_mm'];ax.barh(j,u,color=colors[j],height=.6);ax.text(u+.25,j,f'{u:.3f}',va='center',fontsize=9)
        else:
            ax.plot(23.6,j,marker='>',color=colors[j]);ax.text(4,j,'No exchange to 24.2 mm',va='center',fontsize=9)
    ax.set(yticks=range(4),yticklabels=labels if case.startswith('RL') else [],xlabel='Prescribed shortening U (mm)',title=title,xlim=(0,25 if case.startswith('RR') else 16))
    ax.invert_yaxis()
ax=axes[2];names=['RL','RR'];xs=np.arange(2)
full=[r for r in results if r['variant']=='full']
for offset,values,color,label in [(-.24,[1,1],'#235f8c','Elastic'),(0,[r['geometric_over_material'] for r in full],'#d78b36','Geometric'),(.24,[r['total_over_material'] for r in full],'#962f46','Total')]:
    ax.bar(xs+offset,values,.23,color=color,label=label)
ax.axhline(0,color='#444444',lw=.7);ax.set(xticks=xs,xticklabels=names,title='c  Curvature along the opening escape',ylabel='Curvature / positive elastic contribution');ax.legend(frameon=False,fontsize=9,loc='upper center',bbox_to_anchor=(.5,-.12),ncol=3)
for ext in ['png','pdf','svg']:fig.savefig(ROOT/f'orientation_dof_evidence.{ext}',dpi=220,bbox_inches='tight')
print(json.dumps({'algebra_checks':out['algebra_checks'],'events':[{k:r[k] for k in ['case','variant','U_mm','material_directional_curvature','geometric_directional_curvature','total_directional_curvature','internal_inertia','reduced_inertia']} for r in results]},indent=2))
