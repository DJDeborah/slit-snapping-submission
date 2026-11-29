import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/'mechanics_events.json').read_text(encoding='utf-8'))
def affine(x): return np.array([x[1],x[0]-x[1]])
def val(c,w):return float(c[0]+w*c[1])
def solve_interval(lower,upper):
    lo,hi=0.,1.;constraints=[]
    for ln,lc in lower.items():
        for un,uc in upper.items():
            c=uc-lc
            row=dict(expression=f'{un} - {ln} > 0',constant_mm=float(c[0]),coefficient_mm=float(c[1]))
            if abs(c[1])<1e-14:
                if c[0]<=0:raise ValueError('Empty interval')
            else:
                bound=float(-c[0]/c[1]);row.update(boundary_w=bound,side='w > boundary' if c[1]>0 else 'w < boundary')
                if c[1]>0:lo=max(lo,bound)
                else:hi=min(hi,bound)
            constraints.append(row)
    return dict(lower=lo,upper=hi,lower_included=(lo==0 and all(val(u-l,0)>0 for u in upper.values() for l in lower.values())),upper_included=(hi==1 and all(val(u-l,1)>0 for u in upper.values() for l in lower.values())),nonempty=lo<hi),constraints
def candidate_set(aff):
    out=[0.,1.]
    for i,a in enumerate(aff):
        for b in aff[i+1:]:
            c=a-b
            if abs(c[1])>1e-14:
                w=-c[0]/c[1]
                if 0<w<1:out.append(float(w))
    return sorted(set(out))
def analyze(name,pre1,post1,pre2,post2):
    af={k:affine(x) for k,x in zip(['pre1','post1','pre2','post2'],[pre1,post1,pre2,post2])}
    lows={k:af[k] for k in ['pre1','post2']};ups={k:af[k] for k in ['post1','pre2']}
    interval,constraints=solve_interval(lows,ups)
    def at(w,xc=6.25):
        vs={k:val(c,w) for k,c in af.items()};low=max(vs['pre1'],vs['post2']);high=min(vs['post1'],vs['pre2'])
        margins={'threshold_above_pre1':xc-vs['pre1'],'post1_above_threshold':vs['post1']-xc,'pre2_above_threshold':vs['pre2']-xc,'threshold_above_post2':xc-vs['post2']}
        return dict(w=w,x_c_mm=xc,endpoints_mm=vs,delta1_mm=vs['post1']-vs['pre1'],delta2_mm=vs['post2']-vs['pre2'],x_c_window_open_mm=[low,high],window_width_mm=high-low,threshold_margins_mm=margins,min_margin_mm=min(margins.values()),threshold_valid=min(margins.values())>0)
    pieces=[]
    for a,b in zip(candidate_set(list(af.values()))[:-1],candidate_set(list(af.values()))[1:]):
        mid=(a+b)/2
        ln=max(lows,key=lambda k:val(lows[k],mid));un=min(ups,key=lambda k:val(ups[k],mid))
        pieces.append(dict(w_interval=[a,b],lower_active=ln,upper_active=un,lower_affine_mm=lows[ln].tolist(),upper_affine_mm=ups[un].tolist()))
    best=max([at(w) for w in candidate_set(list(af.values()))],key=lambda z:z['window_width_mm'])
    xcfixed,_=solve_interval({**lows},dict(threshold=np.array([6.25,0.])))
    # Add both xc > lower and xc < upper as a single positivity system.
    xc_constraints={}; lo,hi=0.,1.
    for k,c in af.items():
        diff=np.array([6.25,0])-c if k in lows else c-np.array([6.25,0])
        if abs(diff[1])>1e-14:
            w=-diff[0]/diff[1]
            if diff[1]>0:lo=max(lo,float(w))
            else:hi=min(hi,float(w))
        elif diff[0]<=0:lo,hi=1.,0.
    return dict(name=name,affine_endpoint_formula='x_out(w)=constant+coefficient*w (mm)',endpoint_coefficients_mm={k:c.tolist() for k,c in af.items()},window_formula='max(pre1(w),post2(w)) < x_c < min(post1(w),pre2(w))',admissible_w=interval,linear_inequalities=constraints,piecewise_window=pieces,w05=at(.5),w1_x1only=at(1),fixed_xc625_admissible_w_open=[lo,hi],window_scan=[at(float(w)) for w in np.linspace(0,1,101)],maximum_window=best)
sample=[d for d in data['sampled_events'] if d['n']==2]
same=[d for d in data['fixed_U_channels'] if d['name'].startswith('N2')]
a=analyze('adjacent_loading_equilibria',sample[0]['pre']['x_slit'],sample[0]['post']['x_slit'],sample[1]['pre']['x_slit'],sample[1]['post']['x_slit'])
b=analyze('coexisting_same_U_A_B_states',same[0]['A']['x_slit'],same[0]['B']['x_slit'],same[1]['A']['x_slit'],same[1]['B']['x_slit'])
h=data['histories']['N2'];x=np.array(h['x']);w=.5;xc=6.25;out=x@[w,1-w];bits=out>xc
cross=[]
for i in range(1,len(bits)):
    if bits[i]!=bits[i-1]:cross.append(dict(pre_frame=i-1,post_frame=i,strain_interval=[h['strain'][i-1],h['strain'][i]],U_interval_mm=[h['U'][i-1],h['U'][i]],x_interval_mm=[float(out[i-1]),float(out[i])],state_transition=[int(bits[i-1]),int(bits[i])],archived_jump_interval=i in [23,59]))
loframes=list(range(23))+list(range(59,len(x)));hiframes=list(range(23,59))
fullinterval,fullcons=solve_interval({f'frame_{i}':affine(x[i]) for i in loframes},{f'frame_{i}':affine(x[i]) for i in hiframes})
fullwindow=[float(max(out[loframes])),float(min(out[hiframes]))]
res={
 'definition':'Zero-output-load virtual readout x_out=w*x1+(1-w)*x2, 0<=w<=1; x_i are registered physical mouth mean horizontal displacements in mm.',
 'purpose':'Test whether two opposite numerical transitions can toggle the same fixed threshold on then off within a monotonic compression stroke.',
 'threshold_state':'s(U)=1 if x_out(U)>x_c, otherwise 0; strict margins are required.',
 'status':'Postprocessing of existing static equilibria. A differential/averaging lever is a design hypothesis; no physical linkage, output stiffness, loaded equilibrium, dynamic switch, or experimental operation is validated.',
 'source_data':str(ROOT/'mechanics_events.json'),
 'source_history':h['source'],
 'adjacent_loading':a,'fixed_U_channels':b,
 'full_sampled_history_w05_xc625':{
   'w':w,'x_c_mm':xc,'U_mm':h['U'],'strain':h['strain'],'F_N':h['F'],'x1_mm':x[:,0].tolist(),'x2_mm':x[:,1].tolist(),'x_out_mm':out.tolist(),'binary_threshold_state':bits.astype(int).tolist(),'crossings':cross,
   'pre_first_max_mm':float(out[:23].max()),'pre_first_max_frame':int(np.argmax(out[:23])),
   'between_events_min_mm':float(out[23:59].min()),'between_events_max_mm':float(out[23:59].max()),
   'post_second_min_mm':float(out[59:].min()),'post_second_max_mm':float(out[59:].max()),
   'full_history_threshold_window_open_mm':fullwindow,'minimum_classification_margin_mm':float(min(xc-fullwindow[0],fullwindow[1]-xc)),
   'final_x_out_mm':float(out[-1]),'crossings_outside_identified_jump_intervals':sum(not r['archived_jump_interval'] for r in cross),
   'through_last_strain':h['strain'][-1],
   'sampling_limit':'61 equilibria, 0.2 percentage-point strain spacing. No additional crossing appears at sampled equilibria; substep excursions, dynamical overshoot, later loading and unloading are not excluded.'},
 'full_sampled_01then0_admissible_w':fullinterval,
 'margin_interpretation':'A geometric classification distance in mm to the chosen threshold. Not a validated tolerance to material, geometry, contact, rate, force, or linkage errors; those require perturbation calculations and loaded tests.',
 'mechanical_implementation_requirements':[
   'An ideal equal-arm differential lever or averaging linkage realizes the mean of two guided signed translations, with an arbitrary baseline offset absorbed into x_c.',
   'Physical mouth outputs also move vertically and rotate. A real coupler must admit those freedoms without altering the specimen or imposing unmodelled constraints.',
   'With output force f_out, virtual work gives f1=w*f_out and f2=(1-w)*f_out along the compatible horizontal motions. The load acts back on the specimen and must be included in the potential; the unloaded history cannot be assumed unchanged.',
   'A physical threshold device has stiffness, friction, hysteresis and possibly its own snap. Recompute the coupled structure and verify both thresholds and reset dynamics.',
   'The raw x1-only event windows do not overlap. Using both outputs is essential for this particular zero-load readout construction.'
 ]}
(ROOT/'output_design.json').write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding='utf-8')
for name,d in [('loading',a),('fixed U',b)]:print(name,json.dumps({k:d[k] for k in ['admissible_w','w05','fixed_xc625_admissible_w_open','maximum_window']},indent=2))
print('Full path:',json.dumps({k:res['full_sampled_history_w05_xc625'][k] for k in ['crossings','full_history_threshold_window_open_mm','minimum_classification_margin_mm','final_x_out_mm','crossings_outside_identified_jump_intervals']},indent=2))
print('Full history w:',fullinterval)
