"""Resample the registered N3 LLL physical-gap family. The archived system supplies geometry, grip sets and nonlinear ROM. All writes are local to the output directory."""
from pathlib import Path
import sys, os, json, hashlib, argparse
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):os.environ[key]="1"
sys.dont_write_bytecode=True
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
WORK=Path("H:/OnedriveBackup/OneDrive - sjtu.edu.cn/Documents/ChatGPT/8-27 open sequence")
ARC=WORK/"Standalone_Parametric_Study_20261011/N3_Maps"
sys.path.insert(0,str(ARC))
from scan_physical_gap_neck import ms,cm,geometry_qa,write_inp
from scipy.linalg import solve
WIDTHS=(1.92,2.56,3.20)
def evaluate(w,g,step=.1):
    wtag=f"Wneck{round(w*100):03d}"
    old=ARC/"Branches"/f"{wtag}_G{round(g*1000):03d}"/"ports_CAD"
    base_inp=ms.ROOT/"fem_configuration/S2_baseline/SINGLE_S2_REGISTERED_BASELINE.inp"
    bjson=ARC/"Physical_Inputs"/(wtag+"_G240")/"same_input_boundary_stiffness.json"
    tag=f"{wtag}_G{g:.7f}"+("_fine" if step!=.1 else "")
    tmp=HERE/"_tmp"/tag;tmp.mkdir(parents=True,exist_ok=True)
    if (old/"result.json").exists() and any(abs(g-i)<1e-10 for i in [.03,.06,.12,.24]) and step==.1:
        z=ms.read(old/"result.json"); d=pd.read_csv(old/"branch.csv")
        m=ms.model(2,Path(z["inp_path"]),bjson,ports="CAD"); cert=z["certificates"];provenance="archive"
        audit=z["audit"]; input_sha=z["inp_sha256"]
    else:
        case=cm.Case(3,ms.BASEJOBS[2],base_inp)
        p=cm.BASE.copy();p[0]=w/2.56;p[8]=g/.24
        xy,bot,top,qa=geometry_qa(case,p);assert qa["valid"]
        endids=np.unique(np.concatenate([c for c in case.conn if min(case.xy0[c,1])<0 or max(case.xy0[c,1])>100]))
        p0=p.copy();p0[8]=1
        assert np.array_equal(case.geometry(p0)[endids],xy[endids])
        inp=tmp/"morphed.inp";write_inp(case,xy,bot,top,inp)
        m=ms.model(2,inp,bjson,ports="CAD")
        d,cert,audit=ms.run_adaptive(m,step=step,umax=5.,verbose=False,allow_unbracketed=False)
        input_sha=ms.sha(inp);provenance="new"
    assert audit["complete_requested_loading"] and abs(d.U.max()-5)<1e-8
    c=[e for e in cert if e["verified_instability"]];assert len(c)==1 and c[0]["event"]=="release_2"
    c=c[0];u=c["U_event_mm"];pb=c["before"]["reaction_model"];pa=c["after"]["reaction_model"];ch=c["chart_after"]
    q=np.fromstring(c["after"]["q"],sep=";");y,_,ev,err,good,_=m.solve_chart(q,ch,u)
    assert good and ev>0 and err<1e-8 and np.linalg.norm(y[:m.N]-q)<1e-6
    J=m.jacobian(y,ch,u);R=np.zeros(len(y));R[m.N+1]=-1/m.scale_length_mm
    K=solve(J,R)[m.N+1]/(m.scale_length_mm*.8)
    h=1e-4
    fd=(m.solve_chart(q,ch,u+h)[0][m.N+1]-m.solve_chart(q,ch,u-h)[0][m.N+1])/(2*h*m.scale_length_mm*.8)
    assert abs(K-fd)<1e-9
    # Positive reference for every reported slope is the same event's pre-reaction.
    F=d.reaction_model.to_numpy();U=.8*d.U.to_numpy();dU=np.diff(U)
    mask=(dU>1e-8)&(d.chart.to_numpy()[1:]==d.chart.to_numpy()[:-1])&(d.sample_role.to_numpy()[1:]=="regular")&(d.sample_role.to_numpy()[:-1]=="regular")&(U[:-1]>u*.8)
    neg=mask & (np.diff(F)<-1e-12)
    before=.8*(m.observables(np.fromstring(c["before"]["q"],sep=";"))["gap"]-m.initial_obs["gap"])
    return dict(wh=w,g0=g,step=step,origin=provenance,U_event=.8*u,chart_after=ch,P_before=pb,P_after=pa,P4=F[-1],
        D_pct=100*(pb-pa)/pb,G_pct=100*(c["before"]["energy"]-c["after"]["energy"])/c["before"]["energy"],
        K_after=K/pb,K_fd=fd/pb,recovery_ratio=(F[-1]-pa)/(pb-pa),S3_before=before[2],
        post_negative_fraction=dU[neg].sum()/dU[mask].sum(),covered_post_length=dU[mask].sum(),
        max_kkt=d.kkt.max(),input_sha256=input_sha,stability_before_release=c["released_eigen"],stability_target=ev)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--point",type=float,nargs=2);ap.add_argument("--step",type=float,default=.1);args=ap.parse_args()
    cases=[args.point] if args.point else [(w,g) for w in WIDTHS for g in (.03,.06,.12,.24,.075,.09,.105)]
    out=HERE/"runs";out.mkdir(exist_ok=True)
    for w,g in cases:
        path=out/(f"W{w:.2f}_G{g:.7f}_h{args.step:g}.json")
        if path.exists():continue
        row=evaluate(w,g,args.step);path.write_text(json.dumps(row,indent=2));print(w,g,row["K_after"],row["post_negative_fraction"],flush=True)
if __name__=="__main__":main()

