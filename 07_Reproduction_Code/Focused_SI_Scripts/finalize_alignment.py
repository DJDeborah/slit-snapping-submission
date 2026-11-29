from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/build_focused_documents.py'
s=p.read_text(encoding='utf-8')
old="""  body.remove(p._p)
mp={"""
new="""  replace(p,r'^Scheme 1\\.', 'Lip variables.')
  replace(p,r'^Scheme 2\\.', 'Carrier variables.')
mp={"""
assert old in s
s=s.replace(old,new,1)
p.write_text(s,encoding='utf-8')
p=O/'Code/build_focused_figures.py';s=p.read_text(encoding='utf-8')
old="""def cached_export(f,key,w,h,record=None):
 if (P/(key+'.png')).exists() and (P/(key+'.pdf')).exists():"""
new="""SHARED={}
def cached_export(f,key,w,h,record=None):
 if key in ['pretilt_compare','pretilt_shift','rateRR','rateRL']:
  for lg in list(f.legends):
   if key in ['pretilt_compare','rateRL']:SHARED[key]=(lg.legend_handles,[t.get_text() for t in lg.get_texts()])
   lg.remove()
  for a in f.axes:
   if a.get_visible() and a.axison:a.set_position([.21,.19,.73,.70])
  return _uncached_export(f,key,w,h,record)
 if key in ['relax_fields','partition5','partition10','kinkmap','kink_height']:
  return _uncached_export(f,key,w,h,record)
 if (P/(key+'.png')).exists() and (P/(key+'.pdf')).exists():"""
assert old in s;s=s.replace(old,new)
s=s.replace("f.text(.5,.018,'Energy rate',ha='center',fontsize=11)","""f.text(.5,.018,'Energy rate',ha='center',fontsize=11)
 for t in aa[0].texts:
  if 'B1' in t.get_text():t.set_text('B1')
  elif 'B2' in t.get_text():t.set_text('B2')
 aa[1].set_xticks([-10,0,10])""")
s=s.replace("(a) Original continuum energy-rate fields at B1 and B2; the colour scale represents dψ/dU in mN mm⁻³.","(a) Original continuum energy-rate fields at B1 (U = 12.871 mm) and B2 (U = 13.024 mm); the symmetric-log colour scale represents dψ/dU in mN mm⁻³.")
s=s.replace("FEM '+phase","FE '+('load' if phase=='loading' else 'unload')")
s=s.replace("off=(-15,4) if r.FE_ID=='F3' else (5,-7) if r.FE_ID=='F4' else (5,2)","off=(-17,-3) if r.FE_ID=='F3' else (6,2) if r.FE_ID=='F4' else (5,2)")
s=s.replace("plate(9,'Signed pretilt", """f=plt.figure(figsize=(166/25.4,17/25.4));handles,labels=SHARED['pretilt_compare']
labels=[x.replace('FEM loading','FE load').replace('FEM unloading','FE unload').replace('Model','model') for x in labels]
f.legend(handles,labels,loc='center',ncol=3,fontsize=10,handlelength=1.7,columnspacing=1.5)
sharedpre=export(f,'legend_pretilt',166,17)
plate(9,'Signed pretilt""")
s=s.replace("['pretilt_fields','pretilt_paths','pretilt_compare','pretilt_shift'],","['pretilt_fields','pretilt_paths','pretilt_compare','pretilt_shift',sharedpre],")
s=s.replace("'S10.3',old=[22])","'S10.3',layout=[(0,0,82,79),(84,0,82,79),(0,82,82,79),(84,82,82,79),(0,162,166,17)],old=[22])")
s=s.replace("plate(10,'Loading-rate","""f=plt.figure(figsize=(166/25.4,18/25.4));handles,labels=SHARED['rateRL']
labels=[x.replace('Third-mesh window','Third mesh').replace('α=0, coarse 24 s','Zero damping') for x in labels]
f.legend(handles,labels,loc='center',ncol=3,fontsize=10,handlelength=1.7,columnspacing=1.3)
sharedrate=export(f,'legend_rate',166,18)
plate(10,'Loading-rate""")
s=s.replace("['narrow_force','narrow_energy','rateRR','rateRL'],","['narrow_force','narrow_energy','rateRR','rateRL',sharedrate],")
s=s.replace("'S11 ',old=['14ac',15])","'S11 ',layout=[(0,0,82,69),(84,0,82,69),(0,72,82,80),(84,72,82,80),(0,153,166,18)],old=['14ac',15])")
p.write_text(s,encoding='utf-8')
print('Repaired native math preservation and aligned comparison panels.')
