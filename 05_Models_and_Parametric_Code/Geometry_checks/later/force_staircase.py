"""Read the registered RR/RL geometry campaign; classify force recovery independently of event selection."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ARCH = Path("F:/codex/2026-09-14/create-an-image-of/outputs")
DATA = ARCH / "Boundary_Sequence_2026-09-22/data"
BASE = ARCH / "Section6_Literature_Revision_2026-09-22/boundary/data"
INPUT = Path("F:/CodexOutputs/Parametric_Study_Figure6_20261030/Evidence/boundary_width/corrected496_samples_full_signatures.csv")
REL_TOL = 1e-8   # relative to the largest absolute path reaction, used only to suppress roundoff

def path_for(r):
    if r.plane == 'position':
        return (DATA / 'mapped' / r.archive_tag).with_suffix('.csv')
    tag = f"{r.architecture}_T{r.wT_mm:g}_B{r.wB_mm:g}".replace('.', 'p')
    if isinstance(r.source,str) and r.source:
        return BASE / 'paths' / (tag + '.csv')
    return DATA / 'width_refinement' / (tag + '.csv')

def native_path_metrics(d, targets, meta):
    u = d.U.to_numpy()
    p = d.reaction_model.to_numpy()
    role = d.sample_role.to_numpy()
    assert np.all(np.diff(u)>=-1e-10) and abs(u[-1]-24.2)<1e-8
    scale = max(abs(p))
    events, gaps, rows = [], [], []
    for order,e in enumerate(targets,1):
        ix = np.flatnonzero((abs(u-e['U_event_mm'])<1e-8)&(role=='event_before'))
        ia = np.flatnonzero((abs(u-e['U_event_mm'])<1e-8)&(role=='event_after'))
        assert len(ix)==len(ia)==1 and ix[0]+1==ia[0],(meta,e,u[ix])
        b,a=ix[0],ia[0]
        assert d.chart.iat[b]==e['chart_before'] and d.chart.iat[a]==e['chart_after']
        drop=p[b]-p[a]
        assert abs(d.energy.iat[b]-d.energy.iat[a]-e['energy_drop'])<1e-11
        events.append(dict(**meta,order=order,trigger=e['event'],source_chart=e['chart_before'],
            landing_chart=e['chart_after'],U_mm=u[b],P_pre=p[b],P_post=p[a],D=drop,
            drop_pre_pct=100*drop/p[b],G=e['energy_drop'],dx1_mm=e['delta_x1_mm'],dx2_mm=e['delta_x2_mm'],
            source_kkt=d.kkt.iat[b],landing_kkt=d.kkt.iat[a],released_eig=e['released_eigen'],landing_eig=e['landing_eigen']))
        rows.append((b,a))
    for j,(prev,nxt) in enumerate(zip(rows,rows[1:]),1):
        i,h=prev[1],nxt[0]
        reload=p[h]-p[i]
        first_drop=events[j-1]['D']
        next_drop=events[j]['D']
        du=np.diff(u[i:h+1])
        dp=np.diff(p[i:h+1])
        regular=du>1e-8
        k=dp[regular]/du[regular]
        assert len(k) and first_drop!=0
        end_ratio=reload/first_drop
        peak_excursion=(p[i:h+1].max()-p[i])/first_drop
        t=scale*REL_TOL
        if min(first_drop,next_drop)<=t: cls='contains force rise'
        elif np.max(dp)<=t: cls='sampled descent'
        elif p[i:h+1].max()<p[prev[0]]-t: cls='partial reload'
        else: cls='full reload'
        gaps.append(dict(**meta,first_order=j,next_order=j+1,first_trigger=events[j-1]['trigger'],
            next_trigger=events[j]['trigger'],U_start=u[i],U_end=u[h],delta_U=u[h]-u[i],n_advancing_intervals=int(sum(regular)),
            n_embedded_same_U=int(sum(~regular)),max_embedded_same_U_dP=float(max(abs(dp[~regular]),default=0)),
            P_previous_pre=p[prev[0]],P_previous_post=p[i],P_next_pre=p[h],P_next_post=p[nxt[1]],
            D_previous=first_drop,D_next=next_drop,B_net_reload=reload,
            B_over_D_previous=end_ratio,maximum_reload_over_D_previous=peak_excursion,
            peak_to_peak_change=reload-first_drop,trough_to_trough_change=reload-next_drop,
            min_sampled_k=k.min(),max_sampled_k=k.max(),force_class=cls,peak_force_scale=scale))
    summ=dict(**meta,n_finite=len(events),n_intervals=len(gaps),n_force_drops=sum(e['D']>REL_TOL*scale for e in events),
       max_drop_pre_pct=max((e['drop_pre_pct'] for e in events),default=np.nan),
       path_class='zero events' if not events else 'one event' if len(events)==1 else max((g['force_class'] for g in gaps),key=['sampled descent','partial reload','full reload','contains force rise'].index),
       all_peaks_descend=all(g['peak_to_peak_change']<0 for g in gaps) if gaps else None,
       all_troughs_descend=all(g['trough_to_trough_change']<0 for g in gaps) if gaps else None,
       max_event_gap_excursion=max((g['maximum_reload_over_D_previous'] for g in gaps),default=np.nan),
       max_kkt=d.kkt.max())
    window=np.flatnonzero((u>=20.-1e-9)&(u<=24.2+1e-9))
    assert np.isclose(u[window[0]],20) and np.isclose(u[window[-1]],24.2)
    jumps=sum((np.abs(np.diff(u[window]))<1e-8)&(abs(np.diff(p[window]))>REL_TOL*scale))
    summ.update(tail_any_force_jumps=int(jumps),tail_delta_pct=100*(p[window[-1]]-p[window[0]])/p[window[0]],
        tail_fit_model_per_mm=np.polyfit(u[window],p[window],1)[0] if jumps==0 else np.nan)
    return events,gaps,summ

def run():
    samples=pd.read_csv(INPUT)
    all_e=[];all_g=[];all_s=[];manifest=[]
    for r in samples.itertuples():
        path=path_for(r)
        d=pd.read_csv(path,usecols=['U','reaction_model','energy','chart','kkt','sample_role'])
        meta={k:getattr(r,k) for k in ['sample_id','plane','architecture','wT_mm','wB_mm','s_mm','native_event_signature']}
        ev,gap,summary=native_path_metrics(d,json.loads(r.events_json),meta)
        all_e.extend(ev);all_g.extend(gap);all_s.append(summary)
        manifest.append({'sample_id':r.sample_id,'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    for name,rows in [('force_events',all_e),('force_intervals',all_g),('force_maps',all_s),('path_sources',manifest)]:
        pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False)
    assert len(all_s)==496 and len(all_e)==543

if __name__=='__main__':
    run()
