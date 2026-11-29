"""Alternative W^3 local-root transfer law; carrier and fixtures unchanged."""
from physical_carrier_adapter import build_model,clean_sha,ms
import numpy as np

def local_elastic_block(m):
    """Exact separated alpha joints, opening diagonal and signed coupling."""
    K=np.zeros_like(m.K)
    def v(index,value=1.):
        z=np.zeros(m.N);z[index]=value;return z
    for i in range(m.nslit):
        chi=v(m.GIDX[i]);th=v(m.TIDX[i]);sig=m.side[i]
        for j in [0,1]:
            name=f'C{i+1}'+('m' if j==0 else 'p')
            angle=chi+(-1 if j==0 else 1)*sig*th/2
            rel=angle-v(m.DIDX[name])
            K+=m.params['alpha'][i]*np.outer(rel,rel)
        K[m.TIDX[i],m.TIDX[i]]+=m.params['k'][i]
    for i in range(m.nslit-1):
        rho=m.params['rho']*(-m.side[i]*m.side[i+1])
        coupling=rho*np.sqrt(m.params['k'][i]*m.params['k'][i+1]);a,b=m.TIDX[i:i+2]
        K[a,b]+=coupling;K[b,a]+=coupling
    return K

def build_scaled_model(target,inp,boundary_json,head_centers_native_mm,carrier_width_native_mm,ports='CAD',section_quadrature=32):
    m,reg=build_model(target,inp,boundary_json,head_centers_native_mm,carrier_width_native_mm,ports,section_quadrature)
    before=m.K.copy();Klocal=local_elastic_block(m);Kother=before-Klocal
    factor=float((carrier_width_native_mm/8.)**3)
    old_params=dict(k=m.params['k'].copy(),alpha=m.params['alpha'].copy(),rho=m.params['rho'],b=m.params['b'],w=m.params['w'])
    m.K=before.copy() if factor==1. else Kother+factor*Klocal
    m.params['k']*=factor;m.params['alpha']*=factor
    # energy_egh uses a=b*k. Scaling k already scales the entire local
    # barrier amplitude by W^3; b and w stay dimensionless and unchanged.
    afterlocal=local_elastic_block(m)
    separation_error=float(np.max(abs((m.K-afterlocal)-Kother)))
    assert separation_error<1e-12,separation_error
    assert np.linalg.eigvalsh(m.K)[0]>0
    reg.update(hypothesis='geometry-scaled local-root W^3 law',local_width_factor=factor,
        local_width_reference_native_mm=8.,local_width_reference_physical_mm=6.4,
        separated_local_K_sha256=clean_sha(Klocal),unchanged_carrier_plus_fixture_K_sha256=clean_sha(Kother),
        carrier_plus_fixture_separation_inf_error=separation_error,
        frozen_source_local_parameters=ms.sr.adapter.nm.clean(old_params),
        local_law_parameters=dict(k=m.params['k'].tolist(),alpha=m.params['alpha'].tolist(),rho=float(m.params['rho']),b=float(m.params['b']),w=float(m.params['w'])),
        local_law_parameters_sha256=clean_sha(dict(k=m.params['k'],alpha=m.params['alpha'],rho=m.params['rho'],b=m.params['b'],w=m.params['w'])),
        complete_K_sha256=clean_sha(m.K),
        local_law='Only alpha joint elastic blocks, theta opening diagonal and signed neighbouring theta coupling scale by (nominal W/6.4mm)^3. Dimensionless rho, eta, b,w and profiles stay fixed; a=b*k barrier amplitude scales once through k. Integrated actual carrier and fixed same-input end matrices unchanged.',
        barrier_note='Inherited main model has b=0, so its scaled local barrier remains identically zero. This tests local elastic root transfer, not a new nonzero energy barrier.',
        physical_limitations='W^3 is a declared cubic root-stiffness transfer hypothesis with unchanged effective flexural length and out-of-plane thickness, motivated by the second-moment factor. Homothetically scaled root length at fixed D/W would generally give EI/L proportional W^2, so W^3 is not an exact geometric-similarity theorem. Fixed clearance, position warp, stress concentration, contact and continuum hyperelasticity can violate this hypothesis. No continuum matching or refit.')
    if factor==1:
        assert np.array_equal(m.K,before)
    return m,reg
