"""Word-width readable actual-image plate; quantitative values in companion table."""
from plot_screened_input_states import *

def main():
 d=load('s10','IMG_4069');runs=[load_run('s10',mode)for mode in ['clamp_same_vertical','grip_replay']]
 fig=plt.figure(figsize=(6.6,6.7));gs=fig.add_gridspec(2,3,left=.085,right=.995,bottom=.015,top=.955,hspace=.035,wspace=.025)
 for j,title in enumerate(['Experiment','Ideal clamp','Measured grip']):fig.text(.085+(j+.5)*(.91/3),.978,title,ha='center',va='center',fontsize=9,weight='bold')
 for i,frame in enumerate([552,768]):
  k=[next(k for k,r in enumerate(run['rows'])if r['input_native_frame']==frame)for run in runs];ax=[fig.add_subplot(gs[i,j])for j in range(3)]
  frame_panel(ax[0],d,frame)
  for a,run,index in zip(ax[1:],runs,k):model_panel(a,d,run,index);a.set_title('')
  U=runs[0]['rows'][k[0]]['U'];y=.715 if not i else.25
  fig.text(.025,y,f'$U_{{end}}$ = {U:.2f} mm\nFrame {frame}',ha='center',va='center',rotation=90,fontsize=9)
 save(fig,'IMG_4069_Screened_Window_WORD_6p6x6p7in')
 print(ROOT/'Figures/IMG_4069_Screened_Window_WORD_6p6x6p7in.png',flush=True)
if __name__=='__main__':main()
