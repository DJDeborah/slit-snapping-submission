"""Plot only regular, lower-released OC states of the registered 120 mm families."""
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm,LinearSegmentedColormap
ROOT=Path(__file__).resolve().parent
plt.rcParams.update({"font.family":"Times New Roman","mathtext.fontset":"stix","axes.spines.right":False,"axes.spines.top":False,"font.size":10,"axes.titlesize":12,"pdf.fonttype":42,"svg.fonttype":"none"})
D=pd.read_csv(ROOT/"interaction_all.csv");D=D[D.U_mm.eq(6)]
zeros=pd.read_csv(ROOT/"net_rate_zero.csv")
fig,axes=plt.subplots(2,3,figsize=(12.3,6.8),gridspec_kw={"width_ratios":[1,1,1.3]})
fig.subplots_adjust(left=.07,right=.985,bottom=.185,top=.828,wspace=.39,hspace=.60)
cmap=LinearSegmentedColormap.from_list("reserve",["#277293","#f5f4e9","#aa592b"]);norm=TwoSlopeNorm(0,-2.75,2.75)
for j,f in enumerate(("RR","RL")):
    a=D[D.family.eq(f)]
    for i,(col,tit) in enumerate([("induced","Effect of lower opening"),("total","Net upper-reserve rate")]):
        ax=axes[j,i]
        xx,yy=np.meshgrid(range(2,11),range(2,11));ax.scatter(xx,yy,marker="x",lw=.7,s=9,color="#b8bebf")
        sc=ax.scatter(a.wT,a.wB,c=a[col]*1e4,cmap=cmap,norm=norm,s=68,marker="s",linewidth=.35,edgecolor="white")
        if i==1:
            b=zeros[zeros.family.eq(f)]
            ax.scatter(b.wT_star,b.wB,s=27,facecolor="none",edgecolor="black",lw=1,marker="o")
        ax.set(xlim=(1.6,10.4),ylim=(1.6,10.4),xticks=[2,4,6,8,10],yticks=[2,4,6,8,10],xlabel="Upper neck width (mm)",ylabel="Lower neck width (mm)")
        ax.set_title(f+"    "+tit,loc="left",pad=6)
        ax.set_aspect("equal",adjustable="box")
    ax=axes[j,2];s=a[a.wB.eq(8)].sort_values("wT")
    for col,color,marker,label in [("induced","#376f98","o","Opening-induced"),("frozen_lower","#b06c35","s","Lower angle held"),("total","#253e43","D","Sum")]:
        ax.plot(s.wT,s[col]*1e4,color=color,lw=1.35,marker=marker,ms=3.8,label=label)
    z=zeros[(zeros.family==f)&(zeros.wB==8)].iloc[0].wT_star
    ax.axhline(0,lw=.65,color=".5");ax.scatter(z,0,s=44,facecolor="white",edgecolor="black",zorder=5)
    ax.annotate(f"{z:.3f} mm",xy=(z,0),xytext=(z+.45,-.58 if j==0 else .53),arrowprops={"arrowstyle":"-","lw":.7},fontsize=9)
    ax.set(xlabel="Upper neck width (mm)",ylabel=r"Reserve rate ($10^{-4}$ mm$^{-1}$)",xticks=[2,4,6,8,10],xlim=(1.7,10.3))
    ax.set_title(f+"    Lower neck fixed at 8 mm",loc="left",pad=6)
    if j==0:ax.legend(loc="lower right",frameon=False,fontsize=9)
for ax,letter in zip(axes.flat,"abcdef"):ax.text(-.16,1.12,letter,transform=ax.transAxes,weight="bold",fontsize=15)
fig.text(.07,.969,"Lower-slit opening changes the reserve against upper-slit release",fontsize=16,weight="bold")
fig.text(.07,.921,"120 mm grip span   ·   U = 6 mm   ·   lower slit free after its release, upper slit in contact   ·   RR and RL have separately calibrated laws",fontsize=10.5)
fig.text(.07,.037,"×   Outside the selected regular branch at this stroke     ○   Solved zero of the net rate",fontsize=9)
cax=fig.add_axes([.655,.042,.20,.014]);cb=fig.colorbar(sc,cax=cax,orientation="horizontal",ticks=[-2.5,0,2.5]);cb.ax.tick_params(labelsize=8)
fig.text(.64,.067,"Reserve depleted",fontsize=8.5);fig.text(.818,.067,"Reserve built up",fontsize=8.5)
for ext in ("pdf","svg","png"):fig.savefig(ROOT/f"Interaction_maps.{ext}",dpi=220,facecolor="white")

