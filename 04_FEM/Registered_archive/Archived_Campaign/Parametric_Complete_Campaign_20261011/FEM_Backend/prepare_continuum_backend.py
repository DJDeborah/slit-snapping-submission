"""Registered 2D continuum Standard backend for N3 Explicit source geometry.

Preserve mesh, material, fixture sets and physical prescribed displacement.
Use an all-exterior finite-sliding self-contact pair in Standard; no geometry fit.
The implicit quasi-static procedure is a driven continuum response, not a
certified static continuation/bifurcation calculation.
"""
from pathlib import Path
import json, hashlib, re, argparse
import numpy as np

ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def blocks(text):
    out=[]
    for line in text.splitlines():
        if line.strip().startswith('*') and not line.strip().startswith('**'):
            out.append([line,[]])
        elif out:out[-1][1].append(line)
    return out

def inp_geometry(path):
    nodes={};elements={};sets={}
    for key,rows in blocks(Path(path).read_text(encoding='utf-8-sig')):
        k=key.lower()
        if k.startswith('*node,') or k.strip()=='*node':
            for line in rows:
                if not line.strip() or line.strip().startswith('**'):continue
                z=[v.strip() for v in line.split(',') if v.strip()]
                nodes[int(z[0])]=[float(z[1]),float(z[2])]
        elif k.startswith('*element,'):
            if 'type=cps3' not in k.replace(' ',''):raise ValueError('N3 adapter expects actual CPS3 triangles')
            for line in rows:
                if not line.strip() or line.strip().startswith('**'):continue
                z=[int(v.strip()) for v in line.split(',') if v.strip()];elements[z[0]]=z[1:]
        elif k.startswith('*nset,'):
            name=re.search(r'nset\s*=\s*([^,]+)',key,re.I).group(1).strip().upper()
            ids=[]
            for line in rows:
                if not line.strip() or line.strip().startswith('**'):continue
                z=[int(v.strip()) for v in line.split(',') if v.strip()]
                if 'generate' in k:z=list(range(z[0],z[1]+1,z[2] if len(z)>2 else 1))
                ids.extend(z)
            if name in sets and sorted(sets[name])!=sorted(ids):raise ValueError('Part/assembly set mismatch '+name)
            sets[name]=ids
    return nodes,elements,sets

def prepare(source,dest,scale=.8,duration=6.,max_dt=.10,kind='quasi-static',contact='global'):
    source=Path(source);dest=Path(dest);dest.parent.mkdir(parents=True,exist_ok=True)
    text=source.read_text(encoding='utf-8-sig');bb=blocks(text)
    X,C,sets=inp_geometry(source)
    for name in ['GRIP_BOTTOM','GRIP_TOP']:
        if name not in sets or not sets[name]:raise ValueError('Missing named fixture '+name)
    count={}
    for eid,c in C.items():
        for j,(a,b) in enumerate([(c[0],c[1]),(c[1],c[2]),(c[2],c[0])],1):
            count.setdefault(tuple(sorted((a,b))),[]).append((eid,j))
    edges=[v[0] for v in count.values() if len(v)==1]
    if any(len(v)>2 for v in count.values()):raise ValueError('Nonmanifold mesh')
    amps={};source_duration=None;vel=None;step_name=None
    for key,rows in bb:
        k=key.lower()
        if k.startswith('*amplitude'):
            name=re.search(r'name\s*=\s*([^,]+)',key,re.I).group(1).strip()
            vals=[float(v.strip()) for line in rows if line.strip() and not line.strip().startswith('**') for v in line.split(',') if v.strip()]
            amps[name]=np.asarray(vals).reshape(-1,2)
        elif k.startswith('*dynamic,') and 'explicit' in k:
            z=[v.strip() for line in rows if line.strip() and not line.strip().startswith('**') for v in line.split(',')]
            source_duration=float(z[1])
        elif k.startswith('*boundary') and 'velocity' in k:
            name=re.search(r'amplitude\s*=\s*([^,]+)',key,re.I).group(1).strip()
            for line in rows:
                if not line.strip() or line.strip().startswith('**'):continue
                z=[v.strip() for v in line.split(',')]
                if z[0].upper()=='GRIP_TOP' and int(z[1])==2:vel=(float(z[3]),name)
    if vel is None or source_duration is None:raise ValueError('N3 source must supply prescribed fixture velocity and duration')
    vscale,aname=vel;tab=amps[aname]
    # Exact integral of the source piecewise-linear velocity at dense output knots.
    tt=np.unique(np.round(np.r_[np.linspace(0,source_duration,1201),tab[:,0]],12))
    tt=tt[(tt>=0)&(tt<=source_duration)]
    aa=np.interp(tt,tab[:,0],tab[:,1]);integral=np.r_[0,np.cumsum(np.diff(tt)*(aa[:-1]+aa[1:])*.5)]
    disp=vscale*integral
    if disp[-1]>=0:raise ValueError('Compression convention expects negative prescribed U2')
    amp_lines=[]
    data=[]
    for t,a in zip(tt/source_duration*duration,disp/disp[-1]):data.extend([float(t),float(a)])
    for i in range(0,len(data),8):amp_lines.append(', '.join('%.12g'%v for v in data[i:i+8]))
    prefix=text[:re.search(r'^\*Step\b',text,re.I|re.M).start()]
    instance=re.search(r'^\*Instance,\s*name\s*=\s*([^,\r\n]+)',text,re.I|re.M).group(1).strip()
    surf=['*Surface, type=ELEMENT, name=STD_OUTER_SELF']+['%s.%d, S%d'%(instance,e,s) for e,s in sorted(edges)]
    if contact=='pair':prefix=re.sub(r'^\*End Assembly\s*$', '\n'.join(surf)+'\n*End Assembly',prefix,flags=re.I|re.M)
    inter=re.search(r'^\*Surface Interaction,\s*name\s*=\s*([^,\r\n]+)',text,re.I|re.M).group(1).strip()
    contact_lines=(['*Contact Pair, interaction=%s, type=NODE TO SURFACE, adjust=0.0'%inter,'STD_OUTER_SELF, STD_OUTER_SELF'] if contact=='pair' else ['*Contact','*Contact Inclusions, ALL EXTERIOR','*Contact Property Assignment',' , , '+inter])
    suffix=['** Driven 2D continuum implicit backend; not a static bifurcation certificate']+contact_lines+[
        '*Amplitude, name=AMP_DISPLACEMENT_INTEGRAL']+amp_lines+[
        '*Step, name=STEP_CONTINUUM_COMPRESSION, nlgeom=YES, inc=5000',
        '*Dynamic, application=%s'%('QUASI-STATIC' if kind=='quasi-static' else 'MODERATE DISSIPATION'),
        '0.001, %.12g, 1e-10, %.12g'%(duration,max_dt),
        '*Boundary, op=NEW','GRIP_BOTTOM, 1, 2, 0.0','GRIP_TOP, 1, 1, 0.0',
        '*Boundary, op=NEW, amplitude=AMP_DISPLACEMENT_INTEGRAL','GRIP_TOP, 2, 2, %.12g'%disp[-1],
        '*Output, field, frequency=1', '*Node Output','U, RF, V, A',
        '*Element Output, directions=YES','S, LE, ENER',
        '*Contact Output','CSTRESS, CDISP, CFORCE',
        '*Output, history, frequency=1','*Energy Output','ALLIE, ALLKE, ALLSE, ALLWK, ALLVD, ETOTAL',
        '*End Step']
    result=prefix+'\n'+'\n'.join(suffix)+'\n'
    if dest.exists() and dest.read_text(encoding='utf-8')!=result:raise ValueError('Refusing to overwrite a different registered backend input')
    dest.write_text(result,encoding='utf-8')
    reg={'source':str(source.resolve()),'source_sha256':sha(source),'input':str(dest.resolve()),'input_sha256':sha(dest),
        'solver':'Abaqus Standard driven 2D continuum implicit '+kind,'element_type':'CPS3',
        'node_count':len(X),'element_count':len(C),'all_exterior_facets':len(edges),
        'contact':('All actual exterior boundary facets; finite-sliding frictionless hard self-contact pair; zero initial adjustment' if contact=='pair' else 'Standard general contact ALL EXTERIOR; same domain and frictionless hard property as source Explicit'),
        'source_explicit_duration_s':source_duration,'duration_s':duration,'max_dt_s':max_dt,
        'source_velocity_amplitude':aname,'source_velocity_scale_native_mm_per_s':vscale,
        'exact_integrated_final_U_native_mm':float(-disp[-1]),'final_U_physical_mm':float(-disp[-1]*scale),
        'physical_scale':scale,'grip_bottom':sets['GRIP_BOTTOM'],'grip_top':sets['GRIP_TOP'],
        'geometry_material_named_fixture_sets_unchanged':True,'mass_scaling_removed_for_implicit':True,
        'numerical_backend_change':'Implicit quasi-static dissipation replaces Explicit bulk viscosity/mass scaling; compare selected controls without refitting',
        'official_references':['https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-contactpair.htm','https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-dynamic.htm']}
    dest.with_suffix('.registration.json').write_text(json.dumps(reg,indent=2),encoding='utf-8')
    return reg

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('dest');p.add_argument('--duration',type=float,default=6.);p.add_argument('--max-dt',type=float,default=.10);p.add_argument('--contact',choices=['global','pair'],default='global')
    a=p.parse_args();r=prepare(a.source,a.dest,duration=a.duration,max_dt=a.max_dt,contact=a.contact)
    print(json.dumps({k:r[k] for k in ['input','node_count','element_count','all_exterior_facets','final_U_physical_mm']},indent=2))
