from pathlib import Path
import re,json,hashlib,subprocess,time,sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parent/'FEM_key_case_rate24';root.mkdir(exist_ok=True)
for n in ['jobs','status','extracted']:(root/n).mkdir(exist_ok=True)
src=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-8-11\RR_RL_boundary_width_grid_0p2_20260811\abaqus_fe\RL\RL_G20_T0p8_B0p8\RL_G20_T0p8_B0p8.inp')
job='RL_T6p78125_B8_F_A050_MN_T24';folder=root/'jobs'/job;folder.mkdir(exist_ok=True)
s=src.read_text();lines=s.split('*Step,')[0].splitlines();mode='';nodes={};old={};els=[];changed=[];out=[]
for l in lines:
 if l.startswith('*'):
  mode='node' if re.match(r'^\*Node\s*$',l,re.I) else 'element' if l.lower().startswith('*element,') else ''
  l=l.replace('type=CPS4R','type=CPS4');out.append(l);continue
 if mode=='node' and l.strip():
  a=l.split(',');nid=int(a[0]);x,y=map(float,a[1:3]);old[nid]=(x,y)
  if 134.999999<=y<=140.000001:
   dx=x-18.;ad=abs(dx);new=ad*6.78125/8 if ad<=4+1e-6 else 6.78125/2+(ad-4)*(5-6.78125/2)
   x=18+np.sign(dx)*new
  nodes[nid]=(x,y)
  if abs(x-old[nid][0])>1e-9:changed.append(nid)
  out.append(f'{nid}, {x:.12g}, {y:.12g}'+(','+','.join(a[3:]) if len(a)>3 else ''));continue
 if mode=='element' and l.strip():els.append([int(v) for v in l.split(',') if v.strip()][1:])
 out.append(l)
def area(nd,e):
 p=np.array([nd[n] for n in e]);return np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))/2
ratios=[]
for e in els:
 a,b=area(old,e),area(nodes,e);assert a*b>0,(e,a,b);ratios.append(b/a)
for yy in [136.25,137.5,138.75]:
 xs=[x for x,y in nodes.values() if abs(y-yy)<1e-4]
 if xs: assert abs(max(xs)-min(xs)-6.78125)<1e-5,(yy,min(xs),max(xs))
assert all(nodes[n]==old[n] for n in nodes if old[n][1]<134.999999 or old[n][1]>140.000001)
text='\n'.join(out)+'\n'+'''*Contact
*Contact Inclusions, ALL EXTERIOR
*Contact Property Assignment
 , , INTPROP_FRICTIONLESS_HARD_CONTACT
*Amplitude, name=CAMPAIGN_RAMP, definition=SMOOTH STEP
0., 0., 24., 1., 26., 1.
*Step, name=LOW_DAMPING_LOAD_HOLD, nlgeom=YES, inc=100000
*Dynamic, application=TRANSIENT FIDELITY, alpha=-0.05, impact=NO, incrementation=AGGRESSIVE
0.0001, 26., 1.e-10, 0.02
*Boundary, op=NEW, amplitude=CAMPAIGN_RAMP
GRIP_BOTTOM, 1, 2
GRIP_TOP, 1, 1
GRIP_TOP, 2, 2, -24.2
*Output, field, time interval=0.02, time marks=NO
*Node Output
U, RF, V
*Contact Output
CDISP, CFORCE, CSTRESS
*Output, history, frequency=1
*Energy Output
ALLIE, ALLSE, ALLAE, ALLKE, ALLWK, ALLVD
*End Step
'''
assert '*Damping' not in text and '*Viscoelastic' not in text
inp=folder/(job+'.inp');inp.write_text(text,encoding='ascii')
registration=dict(original=str(src),original_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),wT_mm=6.78125,wB_mm=8,neck_length_mm=5,core_length_mm=110,grip_span_mm=120,depth_mm=1,changed_nodes=len(changed),minimum_element_signed_area_ratio=min(ratios),mouth_nodes_unchanged=True,mesh_sensitivity='not yet tested',rate_sensitivity='not yet tested',mapping='Top neck node x mapped about x=18; inner |dx|<=4 scales by 6.78125/8, outer shoulder maps continuously to fixed |dx|=5; y in [135,140] only')
(root/'registration.json').write_text(json.dumps(registration,indent=2));print('REGISTRATION',registration,flush=True)
t=time.time()
with (folder/'launcher.log').open('w') as log:
 r=subprocess.run([r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat','job='+job,'input='+str(inp),'cpus=1','interactive','ask_delete=OFF'],cwd=folder,stdout=log,stderr=subprocess.STDOUT)
diag='\n'.join((folder/(job+e)).read_text(errors='replace') for e in ['.dat','.msg','.sta'] if (folder/(job+e)).exists())
meta=dict(job=job,chirality='RL',top_ratio=.678125,bottom_ratio=.8,element='CPS4',alpha=-.05,dtmax=.02,source=str(inp),source_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),Tload=24.,Thold=2.,Umax=24.2,field_interval=.02,impact='NO',incrementation='AGGRESSIVE',wall_seconds=time.time()-t,returncode=r.returncode,has_error='***ERROR' in diag,completed='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in diag.upper())
(root/'status'/(job+'.json')).write_text(json.dumps(meta,indent=2));print('COMPLETION',meta,flush=True)
assert meta['completed'] and not meta['has_error'],meta
extract=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-1\low_damping_rr_rl_20260906\code\extract.py')
r=subprocess.run([r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat','python',str(extract),str(root)],cwd=root,capture_output=True,text=True)
print(r.stdout);print(r.stderr);assert r.returncode==0
assert (root/'extracted'/(job+'.csv')).exists()
print('EXTRACTED',job,flush=True)
