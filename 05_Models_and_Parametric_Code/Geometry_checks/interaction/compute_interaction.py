"""Incremental upper-contact resistance along archived OC branches, separated by a unit lower-angle constraint."""
from pathlib import Path
import json, os, sys, hashlib
for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[name]="1"
sys.dont_write_bytecode=True
import numpy as np, pandas as pd
from scipy.optimize import root
HERE=Path(__file__).resolve().parent
GRID=Path("F:/codex/2026-09-14/create-an-image-of/outputs/Section6_Literature_Revision_2026-09-22/boundary/data")
BASE=Path("H:/OneDriveTemp/D2/Research/slide6/2026-9-8")
sys.path[:0]=[str(BASE/"corrected_matched_model"),str(BASE/"corrected_matched_model/branch_diagnostic"),str(BASE/"TcBr_TrBc_extension")]
import extension_model as ext
REFERENCE=Path("F:/CodexOutputs/Transverse_Storyline_20261102/Sources/S08_interaction_at_U6_verified.csv")

def restore(z):
    job=z["geometry"]["job"]
    ext.GEOMETRIES[job]=z["geometry"]
    return ext.BoundaryBeam(job,z["parameters"],pr=2)

def tangent(m,y,U):
    n=m.N
    jac=m.jacobian(y,"OC",U)
    b=np.zeros(len(y));b[n+1]=-1/ext.S
    v=np.linalg.solve(jac,b)
    # Freeze the currently free lower angle about the actual state, without re-closing S1.
    e=np.zeros(len(y));e[m.TIDX[0]]=1
    A=np.block([[jac,e[:,None]],[e[None,:],np.zeros((1,1))]])
    R=np.zeros((len(y)+1,2));R[:-1,0]=b;R[-1,1]=1
    vc=np.linalg.solve(A,R)
    p2=-y[n+2]
    net=-v[n+2];direct=-vc[n+2,0];K21=-vc[n+2,1]
    return dict(p2=p2,lower_angle_rate=v[m.TIDX[0]],cross_stiffness_21=K21,
                total=net,frozen_lower=direct,induced=net-direct,
                product_residual=(net-direct)-K21*v[m.TIDX[0]],
                K_axial=v[n+1]/ext.S)

def main():
    ans=[];status=[];art=[];valid=[]
    for fam in ("RR","RL"):
        for t in range(2,11):
            for b in range(2,11):
                key=f"{fam}_T{t}_B{b}"
                rp=GRID/"results"/(key+".json");cp=GRID/"paths"/(key+".csv")
                for p in (rp,cp):
                    art.append(dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
                z=json.loads(rp.read_text());assert z["status"]=="complete",key
                m=restore(z);df=pd.read_csv(cp)
                R1=[c["U_event_mm"] for c in z["certificates"] if c["event"]=="release_1" and c["chart_before"]=="CC"]
                u1=R1[0] if R1 else np.inf
                pick=df[df.sample_role.eq("regular") & df.U.between(3.99,12.01) & (np.abs(df.U-np.round(df.U))<1e-7)]
                for _,r in pick.iterrows():
                    U=float(r.U)
                    meta=dict(family=fam,wT=t,wB=b,U_mm=round(U),chart=r.chart,after_CC_release_1=(U>u1))
                    eligible=r.chart=="OC" and U>u1 and r["lambda_min"]>0
                    status.append(dict(**meta,eligible=eligible))
                    if not eligible:continue
                    q=np.fromstring(r.q,sep=";")[:m.N]
                    J,_=m.derivatives(q);C=np.vstack([J,m.active("OC")[0]])
                    lm=np.linalg.lstsq(C.T,-m.energy_egh(q)[1],rcond=None)[0];y=np.r_[q,lm]
                    err=np.linalg.norm(m.residual(y,"OC",U),np.inf)
                    assert err<5e-8,(key,U,err)
                    v=tangent(m,y,U); assert v["p2"]>0 and abs(v["product_residual"])<1e-10
                    ans.append(dict(**meta,**v,max_residual=err,source_stability=r["lambda_min"]))
                    if t==8 and b==8 and abs(U-6)<1e-7:
                        valid.append((fam,v))
    D=pd.DataFrame(ans);D.to_csv(HERE/"interaction_all.csv",index=False)
    S=pd.DataFrame(status);S.to_csv(HERE/"state_mask.csv",index=False)
    ref=pd.read_csv(REFERENCE)
    checks=[]
    for fam,v in valid:
        a=ref[ref.case.eq(fam+"_T8_B8")].iloc[0]
        checks.append(dict(family=fam,max_abs_reference_error=max(abs(v[k]-a[l]) for k,l in [("p2","r2"),("induced","interaction_load2"),("total","dp2_dU"),("cross_stiffness_21","K12")])))
    assert len(checks)==2 and max(i["max_abs_reference_error"] for i in checks)<1e-8,checks
    (HERE/"audit.json").write_text(json.dumps(dict(checks=checks,max_residual=D.max_residual.max(),max_schur_error=D.product_residual.abs().max(),state_counts=S.groupby(["family","U_mm"]).eligible.sum().to_string(),reference=str(REFERENCE),archive=art),indent=2))
    print("U6",D.query("U_mm==6").groupby("family")[["induced","total","cross_stiffness_21","lower_angle_rate"]].agg(["count","min","max"]).to_string(),flush=True)
    for U in sorted(D.U_mm.unique()):
        print(U,[(fam,len(G),sum(G.induced>0),sum(G.total>0),sum(np.sign(G.induced)!=np.sign(G.total))) for fam,G in D[D.U_mm==U].groupby("family")])
if __name__=="__main__":main()

