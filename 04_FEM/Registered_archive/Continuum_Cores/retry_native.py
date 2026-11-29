from prepare_abaqus import *
p=defaults();p['symmetric_mesh']=True
r=prepare(p,'REG_N3_RRR_PAIR');d=Path(r['run_dir']);inp=Path(r['input']);m=Model(p)
edges={}
for ei,c in enumerate(m.C,1):
    for k in range(3):edges.setdefault(tuple(sorted([int(c[k]),int(c[(k+1)%3])])),[]).append((ei,k+1))
surface=['*Surface, type=ELEMENT, name=EXTERIOR']+['%d, S%d'%v[0] for v in edges.values() if len(v)==1]
s=inp.read_text().replace('*Solid Section','\n'.join(surface)+'\n*Solid Section')
s=s.replace('*Contact\n*Contact Inclusions, ALL EXTERIOR\n*Contact Property Assignment\n, , FRICTIONLESS','*Contact Pair, interaction=FRICTIONLESS, type=NODE TO SURFACE, adjust=0.0\nEXTERIOR, EXTERIOR')
inp.write_text(s);r['input_sha256']=hashlib.sha256(inp.read_bytes()).hexdigest();r['contact']='Finite sliding self-contact pair';(d/'registration.json').write_text(json.dumps(r,indent=2))
(d/'run.cmd').write_text('@echo off\ncall "D:\\Program Files\\Dassault Systemes\\SIMULIA\\Commands\\abaqus.bat" job=REG_N3_RRR_PAIR input=REG_N3_RRR_PAIR.inp cpus=1 mp_mode=threads memory=512mb output_precision=full interactive > solver.log 2>&1\n')
