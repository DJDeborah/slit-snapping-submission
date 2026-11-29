from pathlib import Path
import json,hashlib
from regular_continuum import Model,defaults
ROOT=Path(__file__).resolve().parent
RUN=Path('F:/codex-home%/abaqus-runs/uniform_slit_20261012')

def prepare(p,name,duration=24.,h=None):
    p=dict(p)
    if h:p['mesh_h']=h
    m=Model(p);d=RUN/name;d.mkdir(parents=True,exist_ok=True)
    lines=['*Heading','Uniform strip; independently driven finite-sliding continuum verification','*Node']
    lines += ['%d, %.15g, %.15g'%(i+1,*x) for i,x in enumerate(m.X)]
    lines+=['*Element, type=CPS3, elset=BODY']+[str(i+1)+', '+', '.join(str(k+1) for k in c) for i,c in enumerate(m.C)]
    def nset(name,ids):
        lines.append('*Nset, nset='+name)
        for i in range(0,len(ids),16):lines.append(', '.join(str(int(k)+1) for k in ids[i:i+16]))
    nset('BOTTOM',m.bottom);nset('TOP',m.top)
    for i,(lo,up) in enumerate(m.mouth):nset('M%d_LO'%(i+1),[lo]);nset('M%d_UP'%(i+1),[up])
    lines += ['*Solid Section, elset=BODY, material=RUBBER','1.', '*Material, name=RUBBER','*Density','1.12e-9,','*Hyperelastic, neo hooke','%.15g, %.15g'%(p['C10'],p['D1']),
              '*Surface Interaction, name=FRICTIONLESS','*Surface Behavior, pressure-overclosure=HARD',
              '*Contact','*Contact Inclusions, ALL EXTERIOR','*Contact Property Assignment',', , FRICTIONLESS',
              '*Boundary','BOTTOM, 1, 2','TOP, 1, 1',
              '*Amplitude, name=RAMP, definition=SMOOTH STEP','0., 0., %.12g, 1.'%duration,
              '*Step, name=LOAD, nlgeom=YES, inc=20000','*Dynamic, application=QUASI-STATIC','0.001, %.12g, 1.e-10, 0.025'%duration,
              '*Boundary, amplitude=RAMP','TOP, 2, 2, %.15g'%(-p['max_strain']*p['H']),
              '*Output, field, time interval=0.06','*Node Output','U, RF','*Element Output','SENER, IVOL',
              '*Output, history, time interval=0.02','*Energy Output','ALLSE, ALLIE, ALLWK, ALLKE, ALLVD, ALLCCE, ALLCCDW',
              '*End Step']
    inp=d/(name+'.inp');inp.write_text('\n'.join(lines)+'\n')
    reg=dict(parameters=p,node_count=len(m.X),element_count=len(m.C),input=str(inp),input_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),duration=duration,run_dir=str(d),job=name,output_dir=str(ROOT/'Abaqus_Validation'/name),mouth=(m.mouth+1).tolist(),top=(m.top+1).tolist(),bottom=(m.bottom+1).tolist())
    (d/'registration.json').write_text(json.dumps(reg,indent=2));(d/'run.cmd').write_text('@echo off\ncall "D:\\Program Files\\Dassault Systemes\\SIMULIA\\Commands\\abaqus.bat" job='+name+' input='+name+'.inp cpus=1 memory=256mb interactive > solver.log 2>&1\n')
    print(str(d));return reg
if __name__=='__main__':prepare(defaults(),'REG_N3_RRR')
