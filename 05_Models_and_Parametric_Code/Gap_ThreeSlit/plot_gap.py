from pathlib import Path
import numpy as np,pandas as pd,json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm,LinearSegmentedColormap
DROOT=Path(__file__).resolve().parent
A=Path("F:/CodexOutputs/Parametric_Study_Figure6_20261030/Evidence")
D=pd.DataFrame(json.loads(f.read_text()) for f in (DROOT/"runs").glob("*.json")).sort_values(["wh","g0","step"])
D.to_csv(DROOT/"all_gap_solutions.csv",index=False)
r=pd.read_csv(DROOT/"gap_zeros.csv");w=[1.92,2.56,3.2]
g=[.03,.06,.075,.09,.105,.12,.24]
G=D[(D.step.eq(.1)) & D.g0.isin(g)]
assert len(G)==21
O=G[G.origin.eq("archive")];out=[]
for var in ["D_pct","U_event","K_after","G_pct","S3_before","recovery_ratio"]:
    Y=O.pivot(index="wh",columns="g0",values=var).to_numpy();T=((Y-Y.mean())**2).sum()
    B=Y.mean(axis=0)-Y.mean();C=Y.mean(axis=1)-Y.mean();Bv=Y.shape[0]*(B**2).sum()/T;Cv=Y.shape[1]*(C**2).sum()/T
    out.append(dict(observable=var,gap_percent=100*Bv,neck_percent=100*Cv,interaction_percent=100*(1-Bv-Cv)))
pd.DataFrame(out).to_csv(DROOT/"balanced_grid_effects.csv",index=False)
plt.rcParams.update({"font.family":"Times New Roman","mathtext.fontset":"stix","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.titlesize":11.6,"svg.fonttype":"none","pdf.fonttype":42})
cols=["#3d627b","#147d7d","#b36b31"];fig,axs=plt.subplots(2,3,figsize=(12,7))
fig.subplots_adjust(left=.075,right=.985,bottom=.115,top=.85,hspace=.64,wspace=.42)
fig.text(.075,.965,"A larger force drop can be followed by reloading",fontsize=16,weight="bold")
fig.text(.075,.92,"Three left-facing slits   ·   80 mm core   ·   top neck 6.4 mm   ·   gap varied at all three slits   ·   one finite S2 transition on each path",fontsize=10.4)
curve_file=DROOT/"source_reaction_curves.csv"
if not curve_file.exists():
    pd.read_csv(A/"position_gap_N3_GAP_NECK_COMPLETE_PATHS.csv",usecols=["hinge_neck_width_mm","g0_nominal_vertical_mm","U_physical_mm","reaction_model"]).to_csv(curve_file,index=False)
P=pd.read_csv(curve_file)
ax=axs[0,0]
for gg,c in zip([.03,.06,.12,.24],["#c4873e","#946185","#257880","#2a4c71"]):
    b=O[(O.wh.eq(2.56)) & (O.g0.eq(gg))].iloc[0];p=P[np.isclose(P.hinge_neck_width_mm,2.56)&np.isclose(P.g0_nominal_vertical_mm,gg)]
    ax.plot(p.U_physical_mm,p.reaction_model/b.P_before,color=c,lw=1.35,label=f"{gg:.2f}")
    ax.scatter(b.U_event,b.P_after/b.P_before,s=16,c=c,edgecolor="white",linewidth=.2,zorder=4)
ax.set(title="Reaction at a fixed 2.56 mm neck",xlabel="Grip compression (mm)",ylabel="Reaction / pre-event reaction")
ax.legend(title="Gap (mm)",frameon=False,ncol=2,fontsize=8.4,title_fontsize=8.4,handlelength=1.4,loc="lower right")
ax=axs[0,1]
for ww,c in zip(w,cols):
    a=G[G.wh==ww];ax.plot(a.g0,a.D_pct,"o-",ms=4,color=c,lw=1.4,label=f"{ww:.2f}")
ax.set(title="Reaction loss at the event",xlabel="Initial gap (mm)",ylabel=r"$100(P^{-}-P^{+})/P^{-}$ (%)")
ax.legend(title="Neck (mm)",title_fontsize=8.4,frameon=False,fontsize=8.4)
ax=axs[0,2]
for ww,c in zip(w,cols):
    a=G[(G.wh==ww) & G.g0.between(.059,.125)];ax.plot(a.g0,a.K_after,"o-",ms=4,color=c,lw=1.4)
    rr=r[np.isclose(r.wB,ww)].iloc[0];ax.scatter(rr.gstar,0,marker="D",s=30,c=c,edgecolor="black",linewidth=.5,zorder=6)
ax.axhline(0,color=".5",lw=.7);ax.set(title="Tangent just after S2 opens",xlabel="Initial gap (mm)",ylabel=r"$K^+/P^-$ (mm$^{-1}$)")
ax=axs[1,0];colmap=LinearSegmentedColormap.from_list("sg",["#287a8d","#eee7d8","#bf7535"])
# Zoom onto the sign change rather than obscuring it behind the large negative extremes.
for _,p in G[G.g0.between(.06,.12)].iterrows():
    ax.scatter(p.g0,p.wh,c="#367e90" if p.K_after<0 else "#ba763b",s=45,marker="s")
ax.plot(r.gstar,r.wB,color="#42484a",ls=":",lw=1);ax.scatter(r.gstar,r.wB,facecolor="white",edgecolor="#242b30",marker="D",s=36,zorder=5)
for _,p in r.iterrows():ax.annotate(f"{p.gstar:.4f}",(p.gstar,p.wB),xytext=(3,7),textcoords="offset points",fontsize=8)
ax.set(title="Gap where the post-event tangent vanishes",xlabel="Initial gap (mm)",ylabel="Bottom neck width (mm)",xlim=(.053,.131),ylim=(1.67,3.47),yticks=w)
ax.text(.02,.96,"Blue: softens    Ochre: reloads",transform=ax.transAxes,va="top",fontsize=8.3)
ax=axs[1,1]
for ww,c in zip(w,cols):
    a=G[G.wh.eq(ww)];ax.plot(a.g0,a.U_event,"o-",ms=4,color=c,lw=1.4)
ax.set(title="Compression at finite S2 release",xlabel="Initial gap (mm)",ylabel="Grip compression (mm)")
ax=axs[1,2]
de=pd.DataFrame(out).set_index("observable").loc[["D_pct","U_event","K_after","S3_before"]];names=["Force drop","Event U","Tangent","S3 gap¹"];bottom=np.zeros(4)
for key,c,label in [("gap_percent","#287d85","Gap"),("neck_percent","#cea263","Neck"),("interaction_percent","#71667b","Interaction")]:
    ax.barh(np.arange(4),de[key],left=bottom,height=.55,color=c,label=label);bottom+=de[key].to_numpy()
ax.set(title="Variation over the original 3 × 4 grid",xlabel="Fraction of sampled variation (%)",yticks=range(4),yticklabels=names,xlim=(0,100))
ax.legend(frameon=False,fontsize=8.5,ncol=3,columnspacing=.7,loc="upper center",bbox_to_anchor=(.53,-.24))
for a,dt in zip(axs.flat,"abcdef"):a.text(-.18,1.1,dt,transform=a.transAxes,weight="bold",fontsize=15)
fig.text(.075,.035,"Diamond: zero from a new equilibrium solve.  ¹S3 mouth-distance change relative to the unloaded state, measured just before the S2 event.",fontsize=9)
for ext in ("pdf","svg","png"):fig.savefig(DROOT/f"Gap_transition.{ext}",dpi=220,facecolor="white")
print(pd.DataFrame(out).round(2).to_string(index=False))

