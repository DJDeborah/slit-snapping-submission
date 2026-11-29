from pathlib import Path
import json,copy,hashlib,numpy as np
ROOT=Path(__file__).resolve().parents[1]
jobs=json.loads((ROOT/'FEM_Backend/JOBS_SAFE_MANIFEST.json').read_text())['jobs']
arch=json.loads((ROOT/'Geometry/ARCHIVED_COMPLETED_FEM_SOURCES.json').read_text())['cases']
out=ROOT/'FEM_Backend/Archived_Controls';out.mkdir(exist_ok=True)
registrations=[]
for a in arch:
    if not a['family'].startswith('N3'):continue
    assert a['completed_successfully']
    j=copy.deepcopy(next(v for v in jobs if v['family']==a['family'] and v['control']))
    cid=a['family']+'_ARCHIVED_EXPLICIT';j.update(case_id=cid,job=Path(a['archived_odb']).stem,input=a['archived_job_inp'],input_sha256=a['archived_job_inp_sha256'],odb=a['archived_odb'],sta=a['completion_sta'],result_dir=str(ROOT/'FEM_Results'/cid))
    assert hashlib.sha256(Path(j['input']).read_bytes()).hexdigest()==j['input_sha256']
    lines=Path(a['registered_control_inp']).read_text(encoding='utf-8-sig').splitlines();nodes=[];active=False
    for line in lines:
        if line.startswith('**'):continue
        if line.startswith('*'):active=line.strip().lower()=='*node';continue
        if active and line.strip():
            t=line.split(',');nodes.append([int(t[0]),float(t[1]),float(t[2])])
    nodes.sort();csv=out/(cid+'_installed_nodes.csv');np.savetxt(csv,np.asarray(nodes),delimiter=',',header='node_label,x_native_mm,y_native_mm',comments='',fmt=['%d','%.12g','%.12g'])
    needed=['GRIP_TOP','GRIP_BOTTOM']+[('SLIT_%d_MOUTH_%s'%(s,lip)) for s in (1,2,3) for lip in ('LOWER','UPPER')]
    mapping={k:a['named_set_mapping_registered_to_archived'][k][0] for k in needed}
    j['archived_installation']={'rotation_y_constant_native_mm':100.,'installed_node_csv':str(csv),'set_mapping':mapping,'installed_source_sha256':a['registered_control_sha256'],'scope':a['equivalence_scope'],'velocity_and_displacement_translation':'Rotate vectors by -I and remove mean rotated installed bottom-grip displacement/velocity each frame. RF rotates without translation. Energy remains in archived dynamic frame.'}
    j['backend']={'solver':'Archived Abaqus Explicit source; fixed mass scaling dt=1e-5, bulk viscosity .12/1.2','duration_s':6.,'exact_integrated_final_U_native_mm':j['backend']['exact_integrated_final_U_native_mm'],'endpoint_tolerance_relative':1e-3,'endpoint_tolerance_reason':'Archived velocity-driven Explicit source is a relative-deformation reference, with a 0.1% end-displacement audit bound. This differs from the 0.001% end-U bound for directly imposed displacement grids. Actual source U and the endpoint integration error are retained; they are never overwritten by the ideal amplitude integral.','contact':'Original Explicit all-exterior general contact','energy_frame':'Archived source driver','actual_backend_comparison':'Different inertia/numerical dissipation; relative geometry source comparison only'}
    reg=out/(cid+'.json');reg.write_text(json.dumps(j,indent=2),encoding='utf-8');registrations.append(str(reg))
(out/'MANIFEST.json').write_text(json.dumps(registrations,indent=2),encoding='utf-8')
print('Registered archived Explicit controls',len(registrations))
