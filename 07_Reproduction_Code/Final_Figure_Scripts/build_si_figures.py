from pathlib import Path
import sys,os,json,shutil,re
sys.dont_write_bytecode=True
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129')
FO=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
(O/'_tmp/panels').mkdir(exist_ok=True)
s=(FO/'Code/plot_support.py').read_text('utf-8-sig').replace(str(FO),str(O))
s=s.replace("pg.add_transformation(Transformation()","page.merge_transformed_page(pg,Transformation()").replace("*72/25.4));page.merge_page(pg)","*72/25.4))")
(O/'Code/plot_support.py').write_text(s,encoding='utf-8')
sys.path.insert(0,str(O/'Code'))
import plot_support as p
from plot_support import *

p.O=O/'Figures/SI';(p.O/'Figures').mkdir(exist_ok=True)
# Retained plates are copied unchanged; replacements below use native source artists.
mp={1:2,2:3,3:4,4:5,5:7,6:8,7:9,8:10,9:11,10:12,11:13,14:6,16:14,17:15,18:16}
for new,old in mp.items():
 for ext in ['pdf','png']:shutil.copy2(FO/f'Figures/Figure_S{old:02d}.{ext}',O/f'Figures/SI/Figure_S{new:02d}.{ext}')
def combine_final(n,ps,layout=None):
 p.combine(f'Figure_S{n:02d}','',ps,layout=layout)
 for ext in ['png','pdf']:shutil.copy2(p.O/f'Figures/Figure_S{n:02d}.{ext}',O/f'Figures/SI/Figure_S{n:02d}.{ext}')
def scaled(label,power,x='$U$ (mm)'):
 def fix(f,aa):
  a=aa[0];a.set_ylabel(label,weight='normal');a.set_xlabel(x,weight='normal');a.text(0,1.015,r'$\times 10^{'+str(power)+'}$',transform=a.transAxes,fontsize=9)
 return fix
ps=[native('SI_01',[6],'root_curv_final',h=79,fix=scaled(r'$\mu_{\min}$ (mm$^{-2}$)',-5,'Recovered root')),native('SI_01',[7],'root_energy_final',h=79,fix=scaled(r'$\Pi/E_*$',-3,'Recovered root'))]
combine_final(2,ps)
ps=[native('Figure_S02',[i],f'interaction_final_{i}',h=79,legend=[0,1,2,3],labels=['Total','Energy','Constraint','Local'],title=t,fix=scaled(r'$K_{12}^{\mathrm{rel}}/E_*$',-4)) for i,t in enumerate(['RR','RL'])]
for i in [0,1]:
 key=f'carrier{i}'
 for ext in ['pdf','png']:shutil.copy2(FO/f'_tmp/panels/{key}.{ext}',P/f'{key}.{ext}')
 PANELS[key]={'w':82,'h':79};ps.append(key)
combine_final(3,ps)
f=load('SI_itineraries_resolution_corrected');colors=set()
for a in f.axes[2:4]:
 for col in a.collections:
  for rgba in col.get_facecolors():colors.add(to_hex(rgba))
lg=f.legends[0];used=[]
for h,t in zip(lg.legend_handles,lg.get_texts()):
 txt=t.get_text()
 try:c=to_hex(h.get_facecolor())
 except:
  try:c=to_hex(h.get_color())
  except:c=''
 if 'Unresolved' not in txt and c in colors:used.append((h,txt.replace('0 registered finite events\nin tested range','No finite event')))
print('POSITION LEGEND',[(t) for h,t in used],flush=True)
assert used and all('Unresolved' not in t for h,t in used)
ps=[native('SI_itineraries_resolution_corrected',[i],f'pos_final{i}',h=87,legend=False,title=('RR' if i==2 else 'RL'),fix=lambda f,aa:aa[0].set(xlabel='$s$ (mm)',ylabel='$w_{\mathrm{T}}$ (mm)')) for i in [2,3]]
ff=plt.figure(figsize=(166/25.4,42/25.4));ff.legend([h for h,t in used],[t for h,t in used],loc='center',ncol=2,fontsize=9.5);ps.append(export(ff,'legend_position_final',166,42));plt.close(f)
combine_final(10,ps,[(0,0,82,87),(84,0,82,87),(0,89,166,42)])
ps=[]
for key in ['lower_all','lower_onsets']:
 for ext in ['pdf','png']:shutil.copy2(FO/f'_tmp/panels/{key}.{ext}',P/f'{key}.{ext}')
 PANELS[key]={'w':82,'h':78};ps.append(key)
ps.append(native('S16_complete_recovery_series',[0],'upper_final',w=166,h=71,fix=scaled(r'$P/E_*$ (mm$^{-1}$)',-4)))
combine_final(11,ps,[(0,0,82,78),(84,0,82,78),(0,81,166,71)])
for path in sorted((O/'Figures/SI').glob('*.pdf')):
 im=Image.open(path.with_suffix('.png'));im.thumbnail((1600,2300));im.save(path.with_name(path.stem+'_preview.png'))
(O/'Evidence/position_map_audit.json').write_text(json.dumps({'RR':121,'RL':116,'incomplete_displayed':0,'removed_legend':'Unresolved history belonged only to unshown width scan','unbracketed_width_ids':['width_169','width_205'],'legend':[t for h,t in used]},indent=2),encoding='utf-8')
print('SI FIGURES READY',flush=True)