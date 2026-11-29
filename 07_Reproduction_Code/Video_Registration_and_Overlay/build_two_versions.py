from slit_overlay import *
import build_atlas as atlas
import build_overviews as over
import shutil,sys
ROOT=R
base_casefigure=atlas.casefigure
for dirname,variant,label in [('A_Outline','outline','A | Geometric outline'),('B_Slit_Only','slit','B | Slit marks only')]:
 dest=ROOT/dirname
 for sub in ['Frames','Figures','Data','_tmp','Contours']:(dest/sub).mkdir(parents=True,exist_ok=True)
 for c in CS:
  for fr in c['frames']:
   key=f'{c["id"]}_f{fr:06d}';shutil.copy2(ROOT/'Frames'/(key+'_original.png'),dest/'Frames'/(key+'_original.png'));a,lines=photo(c,fr,variant);a.save(dest/'Frames'/(key+'_overlay.png'))
   (dest/'Contours'/(key+'.json')).write_text(json.dumps([v.tolist() for v in lines]))
 atlas.R=dest;atlas.allrows=[]
 def casefigure(c,q,d):
  f=base_casefigure(c,q,d);f.texts[1].set_text('a  Original video with '+('geometric outline' if variant=='outline' else 'local slit marks'));f.text(.96,.956,label,ha='right',fontsize=10,color='.3');return f
 atlas.casefigure=casefigure
 atlas.build()
 over.R=dest
 over.grouped(['RR','RL'],'Main_RR_RL',label+'  /  RR and RL')
 over.grouped(['Sample2','Sample3','Sample5'],'Main_Multistep',label+'  /  Multistep experimental check')
 over.grouped(['Class_A','Class_B','Class_C','Class_D','Class_E','Class_F'],'Main_Symmetry_Six',label+'  /  Six symmetry representatives')
 shutil.copy2(ROOT/'Data/configs.json',dest/'Data/configs.json')
 print('VERSION COMPLETE',dirname,flush=True)
