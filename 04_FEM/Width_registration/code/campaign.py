"""Paired geometry x element campaign with declared HHT damping controls.

Original archived inputs are read-only. No physical damping or mass scaling is added.
"""
from pathlib import Path
import subprocess,concurrent.futures,json,hashlib,time,sys,re
ROOT=Path(r'F:\codex-home%\visualizations\2026\09\01\01a05b6c-2c42-7443-8227-4a482d2ed025')
OUT=ROOT/'low_damping_rr_rl_20260906';SOURCE=Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-8-11\RR_RL_boundary_width_grid_0p2_20260811\abaqus_fe')
ABAQUS=r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat'
PAIRS=[(.8,.8),(.6,.6),(.4,.4),(1.,1.),(.8,.6),(.6,.8),(.8,.4),(.4,.8)]
def token(x):return ('%.1f'%x).replace('.','p')
def spec(ch,t,b,et,alpha=-.05,dt=.02):
    stem='%s_G20_T%s_B%s'%(ch,token(t),token(b))
    job='%s_T%d_B%d_%s_A%03d'%(ch,round(t*10),round(b*10),'R' if et=='CPS4R' else 'F',round(abs(alpha)*1000))
    job+='_MN'
    if dt!=.02:job+='_DT%04d'%round(dt*1e5)
    return dict(job=job,chirality=ch,top_ratio=t,bottom_ratio=b,element=et,alpha=alpha,dtmax=dt,source=str(SOURCE/ch/stem/(stem+'.inp')),Tload=12.,Thold=1.,Umax=24.2,impact='NO',incrementation='AGGRESSIVE',field_interval=.02)
SPECS=[spec(ch,t,b,et) for t,b in PAIRS for ch in ['RL','RR'] for et in ['CPS4R','CPS4']]
SPECS += [spec(ch,t,b,et,a) for ch,t,b in [('RL',.8,.8),('RR',.8,.8)] for et in ['CPS4R','CPS4'] for a in [-.25,-.005]]
def build(s):
    src=Path(s['source']);text=src.read_text().split('*Step,')[0]
    assert '*Damping' not in text and '*Viscoelastic' not in text
    assert '*Element, type=CPS4R' in text
    if s['element']=='CPS4':text=text.replace('type=CPS4R','type=CPS4')
    text+='''*Contact
*Contact Inclusions, ALL EXTERIOR
*Contact Property Assignment
 , , INTPROP_FRICTIONLESS_HARD_CONTACT
*Amplitude, name=CAMPAIGN_RAMP, definition=SMOOTH STEP
0., 0., 12., 1., 13., 1.
*Step, name=LOW_DAMPING_LOAD_HOLD, nlgeom=YES, inc=100000
*Dynamic, application=TRANSIENT FIDELITY, alpha=%.8g, impact=NO, incrementation=AGGRESSIVE
0.0001, 13., 1.e-10, %.8g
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
'''%(s['alpha'],s['dtmax'])
    folder=OUT/'jobs'/s['job'];folder.mkdir(parents=True,exist_ok=True);p=folder/(s['job']+'.inp')
    if p.exists():
        if p.read_text()!=text:raise RuntimeError('Existing input differs: '+str(p))
    else:p.write_text(text,encoding='ascii')
    return folder,p,hashlib.sha256(src.read_bytes()).hexdigest()
def run(s):
    folder,p,sha=build(s);status=OUT/'status'/(s['job']+'.json')
    if status.exists():print('EXISTS '+s['job'],flush=True);return json.loads(status.read_text())
    t=time.time();print('START '+s['job'],flush=True)
    with (folder/'launcher.log').open('w') as f:r=subprocess.run([ABAQUS,'job='+s['job'],'input='+str(p),'cpus=1','interactive','ask_delete=OFF'],cwd=folder,stdout=f,stderr=subprocess.STDOUT)
    diag='\n'.join((folder/(s['job']+e)).read_text(errors='replace') for e in ['.dat','.msg','.sta'] if (folder/(s['job']+e)).exists())
    meta=dict(s,source_sha256=sha,wall_seconds=time.time()-t,returncode=r.returncode,has_error='***ERROR' in diag,completed='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in diag.upper())
    status.write_text(json.dumps(meta,indent=2));print('FINISH '+json.dumps(meta),flush=True);return meta
def main():
    OUT.mkdir(exist_ok=True);(OUT/'status').mkdir(exist_ok=True)
    mp=OUT/'CAMPAIGN_SPEC_MN.json'
    mp.write_text(json.dumps(dict(specs=SPECS,protocol='CPS4R/CPS4; CPS3 retained; HHT transient fidelity; alpha -0.05 main, -0.25/-0.005 anchor controls; original density; no physical damping; no mass scaling; 12 s smooth U ramp to 24.2 mm + 1 s hold; impact=NO avoids Abaqus 2019 special-impact system failure; aggressive incrementing disables half-step residual accuracy control; dtmax .02, field interval .02 s; coarse trends, no response fitting',sample_pairs=PAIRS),indent=2))
    mode=sys.argv[1] if len(sys.argv)>1 else 'all'
    chosen=[s for s in SPECS if (mode=='all' or (mode=='pilot' and s['top_ratio']==.8 and s['bottom_ratio']==.8 and s['alpha']==-.05) or (mode=='remaining' and not(s['top_ratio']==.8 and s['bottom_ratio']==.8 and s['alpha']==-.05)))]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(run,chosen))
if __name__=='__main__':main()
