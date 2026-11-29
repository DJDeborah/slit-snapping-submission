from pathlib import Path
p=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129\Code\build_focused_figures.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace("legend=[0,1,2,3],title=ar", "legend=[0,1,2,3],labels=['Total','Energy','Constraint','Local'],title=ar")
s=s.replace("legend='global',fix=lbl('$U$ (mm)','Normalized moment'", "legend='global',labels=['Full','One element','No curvature'],fix=lbl('$U$ (mm)','Normalized moment'")
s=s.replace("legend='global')],\n'(a) Original continuum", "legend='global',labels=['Smooth opening','Release then snap','Unstable release'],fix=lbl('Width ratio','Depth ratio'))],\n'(a) Original continuum")
s=s.replace('W is the body width and D is the slit depth.','The axes are W/H and S/W, where W is body width, H is height and S is slit depth.')
s=s.replace("fix=lbl('$U/H$','Stress (MPa)')", "fix=lbl('$U/H$','Normalized stress')")
s=s.replace("ff.legend(lg.legend_handles", "ff.legend(lg.legend_handles")
# Cached panels are reused on a resumed build unless explicitly invalidated.
needle='CAPP=[]'
insert="""CAPP=[]
import plot_support as support
_uncached_export=support.export
def cached_export(f,key,w,h,record=None):
 if (P/(key+'.png')).exists() and (P/(key+'.pdf')).exists():
  PANELS[key]={'w':w,'h':h,**(record or {})};plt.close(f);return key
 return _uncached_export(f,key,w,h,record)
support.export=cached_export
export=cached_export
"""
s=s.replace(needle,insert)
s=s.replace("print('FINAL',n,title,flush=True)","(O/'Evidence/partial_manifest.json').write_text(json.dumps(FIGS,ensure_ascii=False,indent=2),encoding='utf-8');print('FINAL',n,title,flush=True)")
p.write_text(s,encoding='utf-8')
for key in ['int0','int1','carrier0','carrier1','single_map']:
 for ex in ['png','pdf']:
  q=p.parents[1]/'_tmp/panels'/f'{key}.{ex}'
  if q.exists():q.unlink()
