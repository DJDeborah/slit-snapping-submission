"""Refine the zeros of p2' at U=6 mm on neighboring integer widths on the same regular OC branch."""
from compute_interaction import *
from scipy.optimize import brentq
from copy import deepcopy
import argparse
def width_model(fam,t,b):
    z=json.loads((GRID/"results"/(fam+"_T8_B8.json")).read_text())
    g=deepcopy(z["geometry"]);g.update(top=t,bottom=b,c_top=t/10,c_bottom=b/10,job="INTERPOLATED_"+fam)
    for sec in g.get("boundary_sections",[]):
        w=t if sec["side"]=="top" else b
        t0=sec["terminal"]; t0.update(width_mm=w,xmin_mm=t0["center_x_mm"]-w/2,xmax_mm=t0["center_x_mm"]+w/2)
        sec["declared_actual_width_mm"]=w
    z["geometry"]=g;return restore(z)
def source(f,t,b):
    d=pd.read_csv(GRID/"paths"/f"{f}_T{t}_B{b}.csv");s=d[np.isclose(d.U,6) & d.chart.eq("OC")]
    assert len(s)==1;return np.fromstring(s.iloc[0].q,sep=";")
def main():
    D=pd.read_csv(HERE/"interaction_all.csv");D=D[D.U_mm.eq(6)]
    results=[];checks=[]
    for (fam,b),G in D.groupby(["family","wB"]):
        G=G.sort_values("wT")
        for a,c in zip(G.itertuples(),list(G.itertuples())[1:]):
            if c.wT!=a.wT+1 or a.total*c.total>=0:continue
            qa=source(fam,a.wT,b);qc=source(fam,c.wT,b)
            def fun(t,detail=False):
                m=width_model(fam,t,b);q=qa*(c.wT-t)+qc*(t-a.wT)
                y,_,eig,err,valid,_=m.solve_chart(q,"OC",6)
                assert valid and eig>1e-8 and err<2e-9
                v=tangent(m,y,6)
                return (m,y,v,eig,err) if detail else v["total"]
            assert max(abs(fun(a.wT)-a.total),abs(fun(c.wT)-c.total))<1e-9
            tstar=brentq(fun,a.wT,c.wT,xtol=2e-9)
            m,y,v,eig,err=fun(tstar,True)
            results.append(dict(family=fam,wB=b,wT_star=tstar,left_t=a.wT,right_t=c.wT,U_mm=6,eig=eig,residual=err,**v))
            if b==8:
                for step in (.2,.1):
                    d,cert,audit=ext.run_adaptive(m,step=step,umax=6.)
                    ss=d[(abs(d.U-6)<1e-8) & (d.chart=="OC")]; assert len(ss)
                    q=np.fromstring(ss.iloc[-1].q,sep=";")[:m.N];err=np.max(abs(q-y[:m.N]))
                    assert err<1e-7
                    checks.append(dict(family=fam,wB=b,tstar=tstar,step=step,delta_q=err,chart=d.chart.iloc[-1],events=[(c["event"],c["U_event_mm"]) for c in cert]))
    pd.DataFrame(results).to_csv(HERE/"net_rate_zero.csv",index=False)
    (HERE/"root_ingress.json").write_text(json.dumps(checks,indent=2,default=lambda value: value.item()))
    print([(r["family"],r["wB"],round(r["wT_star"],5)) for r in results])
if __name__=="__main__":main()

