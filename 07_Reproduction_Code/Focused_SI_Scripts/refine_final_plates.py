from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
from plot_support import *
PANELS.update(json.loads((O/'Evidence/panel_manifest.json').read_text(encoding='utf-8')))
figs=json.loads((O/'Evidence/final_manifest.json').read_text(encoding='utf-8'))
# Retain genuine raster fields while replacing only their undersized labels.
im=Image.open(O/'_tmp/pretilt_original_fields.png').convert('RGB')
f=plt.figure(figsize=(82/25.4,79/25.4))
for j,(box,cbar,levels,ypix,lab) in enumerate([
 ((222,120,613,1240),(665,221,716,1140),['0.20','0.10','0.05'],[373,755,944],'Opening'),
 ((1130,110,1471,1230),(1521,211,1572,1130),['0.14','0.08','0.02'],[309,669,1031],'Reverse')]):
 x0=.015+.51*j
 a=f.add_axes([x0,.08,.29,.84]);a.imshow(im.crop(box));a.axis('off')
 cb=f.add_axes([x0+.29,.22,.026,.62]);cb.imshow(im.crop(cbar),aspect='auto');cb.axis('off')
 for val,yp in zip(levels,ypix):
  yy=.22+.62*(cbar[3]-yp)/(cbar[3]-cbar[1])
  f.text(x0+.323,yy,val,va='center',fontsize=10)
 f.text(x0+.18,.98,lab,ha='center',va='top',fontsize=11)
 f.text(x0+.355,.89,'Mises',ha='center',va='bottom',fontsize=10)
 # The source image has 240 pixels per 20 mm in both geometry panels.
 f.lines.append(Line2D([x0+.05,x0+.05+.84*79*240/1120/82],[.065,.065],transform=f.transFigure,color=INK,lw=1.6))
 f.text(x0+.05+.42*79*240/1120/82,.003,'20 mm',ha='center',va='bottom',fontsize=10)
export(f,'pretilt_fields',82,79,{'source_image':str(O/'_tmp/pretilt_original_fields.png'),'operation':'Crop authentic fields and colorbars; reset label typography; source geometry scale 240 px/20 mm'})
# Align b with c,d.
pre=Path(r'H:\OneDriveTemp\D2\Research\slide6\slit snapping writing\Data and codes\Si\model\tilted_full_hessian_derivation_2026_06_23_explicit_calibration\jmps_calibration_pretilt_combined_20260723')
dd=csv(pre/'jmps_calibration_pretilt_combined_source_data_20260723.csv')
f,a=empty('pretilt_paths',h=79)
for (case,z),col,ls in zip(dd[dd.panel=='a'].groupby('case',sort=False),[GOLD,TEAL,INK,TEAL,WINE],['-','-','-','--',':']):
 a.plot(z.epsilon,z.value,c=col,ls=ls,label=case)
a.set(xlabel='$ε$',ylabel='$Θ$ (rad)',xlim=(0,.08));a.set_position([.21,.19,.73,.70]);a.legend(fontsize=10);export(f,'pretilt_paths',82,79)
# Place the scale description in the caption, outside the data axes.
def energyfix(f,aa):
 aa[0].set(xlabel='Opening (mm)',ylabel='Energy (nJ)')
 for t in aa[0].texts:
  if 'log scale' in t.get_text().lower():t.set_visible(False)
native('SI_13',[1],'energy2',h=79,fix=energyfix)
native('S5_tangent',[0],'relax_tangent',h=79,fix=lambda f,aa:aa[0].set(xlabel='$U$ (mm)',ylabel='Tangent (mN/mm)'))
for n,layout in [(5,None),(9,[(0,0,82,79),(84,0,82,79),(0,82,82,79),(84,82,82,79),(0,162,166,17)])]:
 z=figs[n-1];combine(z['key'],z['title'],z['panels'],layout=layout)
 if n==5 and 'The energy axis in d' not in z['caption']:z['caption']+=' The energy axis in d uses a symmetric-log scale and the opening coordinate is η₂.'
 if n==9:z['caption']=z['caption'].replace('(a) Original Abaqus fields','(a) Abaqus fields').replace('opposed signed-pretilt controls.','opposed signed-pretilt controls; the geometry and stress colours are preserved from the original field export.')
 z['size_mm']=FIGS[-1]['size_mm']
(O/'Evidence/final_manifest.json').write_text(json.dumps(figs,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/panel_manifest.json').write_text(json.dumps(PANELS,ensure_ascii=False,indent=2),encoding='utf-8')
print('Final affected plates exported.')

