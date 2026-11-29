from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from rev2_plates import *
def extend(basename,f):
 # Preserve the existing page and add a single scientific panel row below it.
 f.savefig(plates/(basename+'_row.png'),dpi=400);plt.close(f)
 im=rgb(old/'Figures'/(basename+'.png'));extra=rgb(plates/(basename+'_row.png'));ww=min(3000,im.width);im=im.resize((ww,round(ww*im.height/im.width)),Image.Resampling.LANCZOS);extra=extra.resize((ww,round(ww*extra.height/extra.width)),Image.Resampling.LANCZOS)
 out=Image.new('RGB',(ww,im.height+extra.height+22),'white');out.paste(im);out.paste(extra,(0,im.height+22));out.save(plates/(basename+'.png'),dpi=(400,400))
def supplement():
 f=fig(2.12);ttl(f,.012,.008,'D','RL stress and mouth translation');d=csv(D/'normalized_curves.csv')
 for k,title in [(1,'Lower mouth'),(2,'Upper mouth')]:
  x=.11+(k-1)*.50;a=ax(f,x,.22,.346,.52);a.set_title(title,fontsize=10,pad=3)
  for wt in [2,3,4,6,7,9,5,8,10]:
   col={5:gold,8:teal,10:wine}.get(wt,'#aab5bb');key='xi_lower_over_H' if k==1 else 'xi_upper_over_H'
   for _,g in d[d.wB_mm==wt].groupby('segment',sort=False):a.plot(g[key],g.f_RF_over_P0*10/wt,c=col,lw=1.55 if wt in [5,8,10] else .8)
  a.set(xlabel=r'$x_'+str(k)+'/H$',ylabel=r'$\widehat{\sigma}$');a.yaxis.set_major_locator(MaxNLocator(3));a.xaxis.set_major_locator(MaxNLocator(4))
 legend(f,[(handle(c),f'{i} mm') for c,i in [(gold,5),(teal,8),(wine,10)]]+[(handle('#aab5bb'),'Other widths')],4,.51,.905,8.7)
 extend('S07b',f)
 f=fig(2.35);ttl(f,.012,.008,'C','Narrow-neck force and return')
 sim=csv(D/'RL_T6p78125_B8.csv');mod=FrozenKinematics(jf('rl_model.json'));eref=9*(2/.153846)*(2*.130872)/(3*(2/.153846)+2*.130872);sim['PN']=sim.reaction_model*eref/mod.emod
 for j,(tag,field,fe_field,yl) in enumerate([('d','PN','F','$P$ (N)'),('e','x2','x2','$x_2$ (mm)')]):
  x=.12+j*.49;letter(f,x-.092,.12,tag);a=ax(f,x,.19,.346,.50);linesegs(a,sim,'U',field,c=ink)
  for sec,col,ls in [(12,gold,'-'),(24,wine,'--')]:
   fe=csv(jf('RL_T6p78125_B8_F_A050_MN'+('_T24' if sec==24 else '')+'.csv'));a.plot(fe.U,fe[fe_field],c=col,ls=ls,lw=1.35)
  a.set(xlabel='$U$ (mm)',ylabel=yl,xlim=(0,24.5),xticks=[0,8,16,24]);a.yaxis.set_major_locator(MaxNLocator(4))
 legend(f,[(handle(ink),'Model'),(handle(gold),'FEM 12 s'),(handle(wine,'--'),'FEM 24 s')],3,.52,.869,9.5)
 extend('S18c',f)
if __name__=='__main__':supplement()
