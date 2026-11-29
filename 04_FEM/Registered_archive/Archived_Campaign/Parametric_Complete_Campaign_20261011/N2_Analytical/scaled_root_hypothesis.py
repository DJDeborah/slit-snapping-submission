"""Separate W^3 local-ligament transfer hypothesis; never fits FEM data.

Scale only the separable local alpha/opening/coupling energy and local barrier.
The variable-section carrier and fixed 10x5-mm terminal necks are not scaled.
At W=10 the operator is exactly the primary frozen law, so primary states are
reused with explicit provenance rather than unnecessarily solved again.
"""
from pathlib import Path
import copy,time,argparse
import registered_beam as b
import run_campaign as rc
import numpy as np,pandas as pd
from external_geometry_model import m16
from concurrent.futures import ProcessPoolExecutor,as_completed
HERE=b.HERE/'RootLaw_W3';HERE.mkdir(exist_ok=True)

def local_block(m):
    K=np.zeros_like(m.K);p=m.fit_params;cal=m16.CAL
    alpha=[cal.k_alpha_1*10**p[5],cal.k_alpha_2*10**p[6]]
    for i,j,sg in ((0,0,-m.sg[0]),(0,1,0),(1,0,0),(1,1,m.sg[1])):
        v=np.zeros(m.N);v[m.GIDX[i]]=1;v[m.TIDX[i]]=sg;v[m.DIDX[f'C{2*i+j+1}']]=-1
        K+=alpha[i]*np.outer(v,v)
    k1,k2,kc=m.opening_constants
    K[m.TIDX[0],m.TIDX[0]]+=k1;K[m.TIDX[1],m.TIDX[1]]+=k2
    K[m.TIDX[0],m.TIDX[1]]+=kc;K[m.TIDX[1],m.TIDX[0]]+=kc
    return K

def alter(m,width):
    factor=(width/10.)**3;K0=m.K.copy();local=local_block(m);carrier_neck=K0-local
    constants=m.opening_constants.copy();root=m.root_k.copy()
    if factor!=1.:m.K=carrier_neck+factor*local
    m.opening_constants=constants*factor;m.root_k=root*factor
    qa=dict(hypothesis='Geometric local-ligament rotational energy ∝(W/10)^3; fixed D/W and unchanged material / through-thickness depth.',
        physical_width_mm=width,local_multiplier=factor,carrier_and_fixed_neck_K_max_change=float(abs((m.K-factor*local)-carrier_neck).max()),
        unchanged_dimensionless_parameters=bool(np.array_equal(m.fit_params,np.array(m.registration_QA['frozen_parameters']['params']))),
        unchanged_barrier_shape_b=float(m.barrier_b),unchanged_barrier_shape_w=float(m.barrier_w),local_K_min_eigenvalue=float(np.linalg.eigvalsh(local)[0]),
        total_K_min_eigenvalue=float(np.linalg.eigvalsh(m.K)[0]),opening_constants_scaled_ratio=np.divide(m.opening_constants,constants),
        barrier_root_k_scaled_ratio=np.divide(m.root_k,root),limitation='Scaling hypothesis for a beam ligament with similar in-plane geometry. Independent kerf/depth/contact and finite 2D root strain redistribution are not derived by this law. No comparison/refit was used.')
    assert qa['carrier_and_fixed_neck_K_max_change']<1e-15 and qa['total_K_min_eigenvalue']>0
    return qa

def run(r):
    cid=r['case_id'];sub=HERE/'Results'/cid/'h0.2_q16';sub.mkdir(parents=True,exist_ok=True)
    final=sub/'result.json'
    if final.exists():return b.read(final)
    start=time.time();primary=b.read(b.HERE/'Results'/cid/'h0.2_q16/result.json')
    z=dict(case_id=cid,step_mm=.2,U_target_mm=24.2,quadrature=16,fit_parameters_added=0,root_law_hypothesis='geometry_scaled_local_W3')
    try:
        if r['W_physical_mm']==10.:
            assert primary['status']=='complete'
            z=copy.deepcopy(primary);z['root_law_hypothesis']='geometry_scaled_local_W3'
            z['local_root_multiplier']=1.
            z['solution_reuse']=dict(reason='W=sourceW=10, exactly identical energy operator. No new equilibrium solve required.',primary_result_path=str(b.HERE/'Results'/cid/'h0.2_q16/result.json'),primary_result_sha256=b.sha(b.HERE/'Results'/cid/'h0.2_q16/result.json'))
        else:
            m,_=b.make(r,16);q=alter(m,r['W_physical_mm']);z['scaling_QA']=q;z['local_root_multiplier']=q['local_multiplier']
            z.update(registration=r,model_registration_QA=m.registration_QA,derivative_QA=b.qa(m))
            m.evaluation_deadline=time.time()+300
            d,cert,audit=b.run_adaptive(m,step=.2,umax=24.2)
            d.to_csv(sub/'branch.csv',index=False);b.dump(sub/'shape_sequence.json',rc.shapes(m,d))
            z.update(status='complete' if d.U.max()>24.2-1e-7 else 'partial',metrics=rc.metrics(d,cert),certificates=cert,audit=audit,
                branch_path=str(sub/'branch.csv'),shape_path=str(sub/'shape_sequence.json'),strict_field_status=primary.get('strict_field_status'))
    except Exception as ex:
        import traceback
        z.update(status='failed',error=repr(ex),traceback=traceback.format_exc())
    z['seconds']=time.time()-start;z['variant_implementation_sha256']=b.sha(Path(__file__))
    b.dump(final,z);print(cid,z['status'],round(z['seconds'],2),z.get('metrics',{}).get('finite_trigger_word'),flush=True)
    return z

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--workers',type=int,default=2);a=ap.parse_args()
    regs=[r for r in b.read(b.HERE.parent/'Geometry/GRID_MANIFEST.json')['cases'] if r['family'].startswith('N2_')]
    assert all(b.read(b.HERE/'Results'/r['case_id']/'h0.2_q16/result.json')['status']=='complete' for r in regs)
    # Validate separation at representative widths and exact identity controls.
    proofs=[]
    for family in ('RR','RL'):
        m,r=rc.make_control(family);m.registration_QA['frozen_parameters']=m.registration_QA['frozen_parameters']
        K=m.K.copy();root=m.root_k.copy();con=m.opening_constants.copy();proof=alter(m,10.)
        proof.update(family=family,source_control_K_error=float(abs(m.K-K).max()),source_control_root_k_error=float(abs(m.root_k-root).max()),source_control_constants_error=float(abs(m.opening_constants-con).max()))
        assert max(proof[k] for k in ('source_control_K_error','source_control_root_k_error','source_control_constants_error'))==0
        proofs.append(proof)
    b.dump(HERE/'SOURCE_CONTROL_IDENTITY_AND_BLOCK_QA.json',proofs)
    b.sys.path[:]=[p for p in b.sys.path if Path(p).name!='deps']
    with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=[f.result() for f in as_completed([pool.submit(run,r) for r in regs])]
    b.dump(HERE/'RAW_GRID_RESULTS.json',rows)
    records=[]
    for z in rows:
        r=z.get('registration',{});p=b.read(b.HERE/'Results'/z['case_id']/'h0.2_q16/result.json')
        records.append(dict(case_id=z['case_id'],family=r.get('family'),W_mm=r.get('W_physical_mm'),g0_mm=r.get('g0_physical_mm'),dy_mm=r.get('position_physical_mm'),
            local_multiplier=z.get('local_root_multiplier'),status=z['status'],primary_opening_word=p.get('metrics',{}).get('opening_word'),scaled_opening_word=z.get('metrics',{}).get('opening_word'),
            primary_finite_word=p.get('metrics',{}).get('finite_trigger_word'),scaled_finite_word=z.get('metrics',{}).get('finite_trigger_word'),
            primary_first_finite_U_mm=p.get('metrics',{}).get('first_finite_U_mm'),scaled_first_finite_U_mm=z.get('metrics',{}).get('first_finite_U_mm')))
    pd.DataFrame(records).to_csv(HERE/'ROOT_LAW_HYPOTHESIS_COMPARISON.csv',index=False)

if __name__=='__main__':main()
