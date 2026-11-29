from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from tonight_plates import *
from docx import Document
import io
def run():
 z=csv(D/'selected_paths_prepared.csv');f=fig(4.55)
 for i in range(4):
  row,col=divmod(i,2);ar=['RR','RL'][col];x=.101+col*.493;y=.092+row*.442;letter(f,x-.09,y-.084,chr(97+i));word(f,x-.05,y-.077,ar+(' aperture' if row==0 else ' mouth displacement'),10,weight='bold')
  a=ax(f,x,y,.355,.265);p=z[z.case==ar+'_T8_B8'].reset_index(drop=True)
  for j,co in [(1,teal),(2,wine)]:
   key=('A' if row==0 else 'x')+str(j);linesegs(a,p,'U',key,c=co,lw=1.65)
   for k in p.index[p.sample_role=='event_after']:
    a.plot(p.U.iloc[k-1:k+1],p[key].iloc[k-1:k+1],c=co,ls=':',lw=1.05)
  if col:a.axvline(11.90387548,color=gray,ls=':',lw=1)
  if i==3:
   a.axhline(4.708954,c=gold,lw=1.5,ls='--');a.text(14.3,5.6,'4.709 mm',color=gold,fontsize=8.9,weight='bold')
  a.set(xlim=(0,24.4),xlabel='$U$ (mm)' if row else '',ylabel='$A_i$' if row==0 else '$x_i$ (mm)',xticks=[0,6,12,18,24]);a.yaxis.set_major_locator(MaxNLocator(4))
 legend(f,[(handle(teal),'Lower mouth'),(handle(wine),'Upper mouth'),(handle(gold,'--'),'Upper-mouth threshold')],3,.50,.940,9)
 f.savefig(plates/'S01b.png',dpi=440);plt.close(f)
 # Keep the original drawing from the afternoon SI as a registration diagram on the derivation page.
 from docx.oxml.ns import qn
 src=Document(next(source.glob('(SI)*')));rid=src.paragraphs[12]._p.xpath('.//a:blip/@r:embed')[0]
 im=Image.open(io.BytesIO(src.part.related_parts[rid].blob));im.save(plates/'geometry_scheme.png')
 # Physical versus affine constraints give distinct tangents. Only the independently registered parallel-spring curve is used here.
 pr=csv(R/'Step_Shape_Negative_Stiffness_20261124/Evidence/parallel_spring_prediction.csv')
 vals=sorted(pr.k_parallel_N_per_mm.unique());chosen=[vals[0],vals[len(vals)//2],vals[-1]]
 f=fig(1.78)
 for i,(field,yl) in enumerate([('P_total_N','$P_{total}$ (N)'),('K_total_N_per_mm','$K_{total}$ (N/mm)')]):
  a=ax(f,.13+i*.485,.11,.31,.58)
  for kk,co in zip(chosen,[ink,teal,wine]):
   v=pr[pr.k_parallel_N_per_mm==kk].sort_values('U_mm');a.plot(v.U_mm,v[field],c=co,lw=1.6)
  a.set(xlabel='$U$ (mm)',ylabel=yl);a.yaxis.set_major_locator(MaxNLocator(3));a.xaxis.set_major_locator(MaxNLocator(4))
 legend(f,[(handle(co),f'{kk:g} N/mm') for kk,co in zip(chosen,[ink,teal,wine])],3,.51,.89,8.2)
 f.savefig(plates/'parallel_control.png',dpi=370);plt.close(f)
if __name__=='__main__':run()

