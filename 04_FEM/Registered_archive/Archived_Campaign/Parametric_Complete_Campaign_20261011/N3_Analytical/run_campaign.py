"""Registered physical N3 width/gap/position campaign, with retained failures."""
from pathlib import Path
import os,sys,json,time,copy,traceback,argparse,concurrent.futures
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
from physical_carrier_adapter import build_model,ms,clean_sha
import numpy as np
from adaptive_active_path_nslit import run_adaptive
sys.path.insert(0,str(ROOT/'Single_Slit_Configuration_Search_20261009/fem_configuration'))
from condense_same_input_ends import condense_input

def protocol(inp):
    _,_,_,blocks,*_=ms.parse_inp(Path(inp))
    amplitude=next(z for z in blocks if z['keyword']=='*amplitude')
    flat=np.array([float(v) for line in amplitude['data'] for v in line.split(',') if v.strip()])
    time_amp=flat.reshape(-1,2)
    velocity=next(float(line.split(',')[-1]) for z in blocks if z['keyword']=='*boundary' for line in z['data'] if line.strip().startswith('GRIP_TOP, 2, 2,'))
    U=float(abs(velocity)*np.trapz(time_amp[:,1],time_amp[:,0]))
    return dict(native_final_compression_mm=U,physical_final_compression_mm=.8*U,
        amplitude_sha256=clean_sha(time_amp),velocity_native_mm_per_s=velocity,
        integration='Exact trapezoidal integral of the supplied tabular velocity amplitude.')

def prepare():
    manifest=ms.read(ROOT/'Parametric_Complete_Campaign_20261011/Geometry/GRID_MANIFEST.json')
    rows=[];proofs=[]
    for target in [2,1,3]:
        family=f'N3_S{target}';rr=[r for r in manifest['cases'] if r['family']==family]
        control=ms.read(ROOT/f'Parametric_Complete_Campaign_20261011/Geometry/Source_Controls/{family}/registration.json')
        inp=Path(control['inp_path']);g,nodes,elements,sets,blocks=ms.geometry_from_inp(target,inp)
        folder=HERE/'Boundaries'/family;folder.mkdir(parents=True,exist_ok=True)
        bj=folder/'source_same_input_boundary.json'
        boundary=ms.read(bj) if bj.exists() else condense_input(inp,bj)
        assert boundary['source_inp_sha256']==ms.sha(inp)==control['inp_sha256']
        endids=rr[0]['end_contributing_node_labels'];fixture=rr[0]['fixture_node_labels']
        signature=clean_sha(dict(nodes={str(i):nodes[i] for i in sorted(set(endids+fixture))},
            grips={key:sets[key] for key in ['GRIP_BOTTOM','GRIP_TOP']},
            elements={str(i):v for i,v in elements.items() if any(k in endids for k in v)},
            material=boundary['material'],section_depth=boundary['section_depth_native_mm']))
        heads=[s['source_CAD_slit']['head_center_mm'] for s in g['slits']]
        controlrow=dict(case_id=family+'_SOURCE_CONTROL',family=family,target_slit=target,
            inp_path=str(inp),inp_sha256=ms.sha(inp),W_physical_mm=6.4,W_native_mm=8.,
            g0_physical_mm=.24,position_physical_mm=0.,source_CAD_head_centers_native_mm=heads,
            group_membership=['source_control'],boundary_json=str(bj),end_geometry_sha256=signature)
        rows.append(controlrow)
        for r in rr:
            gi,ni,ei,si,bi=ms.geometry_from_inp(target,Path(r['inp_path']))
            assert ms.sha(r['inp_path'])==r['inp_sha256']
            assert max(np.max(abs(np.array(ni[i])-np.array(nodes[i]))) for i in set(endids+fixture))==0
            assert all(si[k]==sets[k] for k in ['GRIP_BOTTOM','GRIP_TOP'])
            assert ei==elements
            p=folder/(r['case_id']+'.json');z=copy.deepcopy(boundary)
            z.update(source_inp=r['inp_path'],source_inp_sha256=r['inp_sha256'],reused_from=str(bj),
                reuse_proof='All nodes of all exact-cut end-contributing elements, every fixture node and both named grips unchanged exactly; complete element connectivity and material/section unchanged.',
                end_contributing_geometry_sha256=signature,end_contributing_node_max_change_native_mm=0.)
            ms.dump(p,z)
            rows.append(dict(r,boundary_json=str(p),end_geometry_sha256=signature))
        proofs.append(dict(family=family,end_geometry_sha256=signature,node_count=len(set(endids+fixture)),
            grid_count=len(rr),all_end_nodes_grips_connectivity_exactly_unchanged=True,
            same_input_source_condensation=str(bj),boundary_source_sha256=ms.sha(bj)))
    loading=protocol(rows[0]['inp_path'])
    registration=dict(campaign='N3 same-physical-INP carrier width/gap/position',cases=rows,
        expected_grid_cells=60,expected_source_controls=3,loading=loading,end_reuse_proofs=proofs,
        physical_scale=.8,normal_carrier_width_mm=[8.,10.,12.],initial_vertical_gap_mm=[.03,.06,.12,.24],
        middle_slit_position_shift_mm=[-8.,0.,8.],position_plane_carrier_width_mm=10.,
        local_law='Frozen inherited ordinal opening/joint/nearest-neighbour potential; actual geometry ports/root/reference contact; no response calibration.',
        carrier_law='Actual external-boundary normal width integrated per segment in axial/h^3 Hermite bending energy; 32-point Gauss quadrature.',
        scope='Conditional geometry-aware beam ROM with strict branch certificates. Incomplete branches remain unresolved; finite force slope is not an equilibrium instability certificate; no dynamic attractor or classical U(s) snap-back continuation.')
    ms.dump(HERE/'CAMPAIGN_REGISTRATION.json',registration);return registration

def one(row,umax,step=.1,subdir='Branches'):
    ident=row['case_id'];folder=HERE/subdir/ident;folder.mkdir(parents=True,exist_ok=True)
    existing=folder/'result.json'
    if existing.exists():
        old=ms.read(existing)
        if old.get('solved'):return old
        ms.dump(folder/'adapter_preflight_rejected.json',old)
    t=time.time()
    try:
        m,registration=build_model(row['target_slit'],row['inp_path'],row['boundary_json'],
            row['source_CAD_head_centers_native_mm'],row['W_native_mm'])
        derivative=ms.sr.adapter.derivative_qa(m)
        assert derivative['pass'],derivative
        d,cert,audit=run_adaptive(m,step=step,umax=umax,verbose=False,allow_unbracketed=False)
        d['U_physical_mm']=.8*d.U;metrics=ms.strict_metrics(m,d,row['target_slit'])
        d.to_csv(folder/'branch.csv',index=False,encoding='utf-8-sig')
        result=dict(case_id=ident,family=row['family'],group_membership=row['group_membership'],
            W_physical_mm=row['W_physical_mm'],g0_physical_mm=row['g0_physical_mm'],position_physical_mm=row['position_physical_mm'],
            target_slit=row['target_slit'],inp_path=row['inp_path'],inp_sha256=ms.sha(row['inp_path']),
            boundary_json=row['boundary_json'],boundary_sha256=ms.sha(row['boundary_json']),
            end_geometry_sha256=row['end_geometry_sha256'],registration=registration,
            derivative_QA=derivative,audit=audit,metrics=metrics,certificates=cert,
            boundary_matrices=m.boundary_matrices,step_native_mm=step,
            solved=True,complete=audit['complete_requested_loading'],elapsed_s=time.time()-t,
            installed_architecture=m.arch,branch_path=str((folder/'branch.csv').resolve()),
            outcome='complete' if audit['complete_requested_loading'] else 'unresolved continuation; retained certified prefix')
    except Exception as exc:
        result=dict(case_id=ident,family=row['family'],group_membership=row['group_membership'],
            W_physical_mm=row['W_physical_mm'],g0_physical_mm=row['g0_physical_mm'],position_physical_mm=row['position_physical_mm'],
            target_slit=row['target_slit'],inp_path=row['inp_path'],inp_sha256=ms.sha(row['inp_path']),
            solved=False,complete=False,outcome='model construction or initial/continuation exception',
            error=str(exc),traceback=traceback.format_exc(),elapsed_s=time.time()-t)
    ms.dump(existing,result)
    print('DONE',ident,result['outcome'],round(result['elapsed_s'],1),'s',flush=True)
    return result

def run(families,workers):
    t=time.time();reg=prepare();rows=[r for r in reg['cases'] if r['family'] in families]
    U=reg['loading']['native_final_compression_mm'];results=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as pool:
        future={pool.submit(one,r,U):r for r in rows}
        for f in concurrent.futures.as_completed(future):
            r=f.result();results.append(r)
            ms.dump(HERE/'GRID_PROGRESS.json',dict(completed=len(results),expected=len(rows),elapsed_s=time.time()-t,
                cases=[dict(case_id=z['case_id'],complete=z['complete'],outcome=z['outcome']) for z in results]))
    ms.dump(HERE/'GRID_COMPLETION.json',dict(expected=len(rows),completed_paths=sum(z['complete'] for z in results),
        resolved_prefixes=sum(z['solved'] for z in results),elapsed_s=time.time()-t,
        cases=[dict(case_id=z['case_id'],complete=z['complete'],solved=z['solved'],outcome=z['outcome'],
            result=str((HERE/'Branches'/z['case_id']/'result.json').resolve())) for z in results]))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--families',nargs='+',default=['N3_S2','N3_S1','N3_S3']);ap.add_argument('--workers',type=int,default=2)
    args=ap.parse_args();run(args.families,args.workers)
