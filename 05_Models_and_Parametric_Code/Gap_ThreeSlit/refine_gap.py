"""Locate the post-S2 tangent sign change using full virgin-to-4-mm paths at each trial gap."""
from run_gap import *
from scipy.optimize import brentq
from concurrent.futures import ProcessPoolExecutor
def one(w):
    store=HERE/"runs"
    def calc(g,step=.1):
        p=store/f"W{w:.2f}_G{g:.7f}_h{step:g}.json"
        if not p.exists():
            x=evaluate(w,g,step);p.write_text(json.dumps(x,indent=2))
        return json.loads(p.read_text())
    limits={1.92:(.075,.09),2.56:(.09,.105),3.2:(.105,.12)}
    a,b=limits[w]
    s=brentq(lambda g:calc(g)["K_after"],a,b,xtol=2e-7)
    nominal=calc(s)
    near_lo=calc(s-.0001);near_hi=calc(s+.0001)
    assert near_lo["K_after"]<0<near_hi["K_after"]
    short=calc(s,.05)
    return dict(wB=w,gstar=s,bracket_low=s-.0001,bracket_high=s+.0001,K_low=near_lo["K_after"],K_high=near_hi["K_after"],K_star=nominal["K_after"],U_event=nominal["U_event"],D_pct=nominal["D_pct"],K_fine=short["K_after"],U_fine=short["U_event"],D_fine=short["D_pct"])
if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        out=list(pool.map(one,WIDTHS))
    pd.DataFrame(out).to_csv(HERE/"gap_zeros.csv",index=False);print(out)

