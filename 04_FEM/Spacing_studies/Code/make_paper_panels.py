from pathlib import Path
import sys,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study_config import OUT,DESIGNS
from analyze_results import draw,save
from plot_controls import COL

def load(n):
 f=OUT/'NativeData'/n;return json.loads((f/'curve.json').read_text()),np.load(f/'fields.npz'),json.loads((f/'audit.json').read_text())
def main():
 names=['B_short_ends','C_short_middle'];texts=['[10, 20, 20, 10] mm','[20, 10, 10, 20] mm'];fig=plt.figure(figsize=(7.4,6.4));gs=fig.add_gridspec(2,2,height_ratios=[3.8,1],hspace=.25,wspace=.28)
 for j,n in enumerate(names):
  r,z,a=load(n);ax=fig.add_subplot(gs[0,j]);draw(ax,z,z['U'][-1],texts[j],'');ax.set_xlim(-12,36)
  ax=fig.add_subplot(gs[1,j]);g=r[-1]['gaps_mm'];ax.bar(np.arange(5),g,color=COL,width=.65);ax.set_xticks(range(5),['S'+str(i+1) for i in range(5)]);ax.set_ylim(0,27);ax.set_ylabel('Mouth distance (mm)',fontsize=9)
  for i,v in enumerate(g):ax.text(i,v+.6,'%.1f'%v,ha='center',fontsize=8)
  ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=8)
 fig.suptitle('Same RLRLR code and spacing multiset\nDifferent held opening patterns',fontsize=14,y=.99)
 fig.text(.5,.025,'Native ODB, scale 1; identical input and full clamps. Stars track the same reference material point Q.',ha='center',fontsize=8)
 fig.subplots_adjust(top=.83,bottom=.12);save(fig,'08_Paper_Controlled_Spacing')
 fig,axs=plt.subplots(2,3,figsize=(8.2,8.7))
 for row,n in enumerate(names):
  r,z,a=load(n);e=a['events'][0];indices=[e['before_frame'],e['after_frame'],len(r)-1]
  for col,(i,label) in enumerate(zip(indices,['Before rapid opening','After rapid opening','After final hold'])):
   draw(axs[row,col],z,z['U'][i],label if row==0 else '',
    'Mouths: '+', '.join('%.1f'%v for v in r[i]['gaps_mm'])+' mm\nFrame %d; t=%.4f s'%(i,r[i]['time_s']))
   axs[row,col].set_xlim(-14,36)
  axs[row,0].text(-.16,.5,texts[row],rotation=90,ha='center',va='center',transform=axs[row,0].transAxes,fontsize=11)
 fig.suptitle('Collective opening versus central-slit opening',fontsize=15,y=.99)
 fig.text(.5,.015,'Actual saved X+u fields. The transient stages were not independently held; the last column follows 3 s at fixed input.',ha='center',fontsize=8)
 fig.subplots_adjust(top=.91,bottom=.07,hspace=.23,wspace=.07);save(fig,'09_Paper_ODB_Stages')
 audit=json.loads((OUT/'initial_coupling_mesh_audit.json').read_text());ns=['B_short_ends','A_uniform','C_short_middle'];eta=[2,1,.5]
 fig,axs=plt.subplots(1,2,figsize=(7.4,3.5),gridspec_kw={'width_ratios':[1,1.3]})
 for n,x in zip(ns,eta):
  a=audit[n];axs[0].plot(x,a['S2_S4_coarse'],'o',ms=7,color='#234e70');axs[0].plot(x,a['S2_S4_fine'],'x',ms=8,color='#b24a33')
 axs[0].set_xlabel('Inner / outer span allocation');axs[0].set_ylabel('Normalized relaxed coupling S2–S4');axs[0].set_xticks(eta);axs[0].grid(alpha=.2)
 axs[0].plot([],[],'o',color='#234e70',label='h = 2.0 mm');axs[0].plot([],[],'x',color='#b24a33',label='h = 1.2 mm');axs[0].legend(fontsize=8)
 K0=np.array(audit['B_short_ends']['variants']['1.2']['normalized_relaxed_coupling']);K1=np.array(audit['C_short_middle']['variants']['1.2']['normalized_relaxed_coupling']);D=K1-K0
 im=axs[1].imshow(D,cmap='RdBu_r',vmin=-.25,vmax=.25);axs[1].set_xticks(range(5),['S'+str(i+1) for i in range(5)]);axs[1].set_yticks(range(5),['S'+str(i+1) for i in range(5)]);axs[1].set_title('Short-middle minus short-end',fontsize=10)
 for i in range(5):
  for j in range(5):axs[1].text(j,i,'%.2f'%D[i,j],ha='center',va='center',fontsize=8,color='white' if abs(D[i,j])>.17 else 'black')
 fig.colorbar(im,ax=axs[1],fraction=.046,pad=.04);fig.tight_layout();save(fig,'10_Paper_Span_Coupling')
if __name__=='__main__':main()
