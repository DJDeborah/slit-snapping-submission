"""Sequential actual continuum response/shape plates for explicitly named cases.

No metrics, detector, solver or input registration is changed. This script has
no all-case option; selection is deliberate so no 100-case shape batch starts.
"""
from pathlib import Path
import argparse, hashlib, json, csv
import process_completed_fields as p
import numpy as np
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.colors import Normalize

def csv_signals(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    return {k:np.array([float(r[k]) for r in rows]) for k in rows[0]}

def digest():
    return hashlib.sha256((Path(__file__).read_bytes()+Path(p.__file__).read_bytes())).hexdigest()

def render(cid,include_le=True,force=False):
    folder=p.ROOT/'FEM_Results'/cid
    meta=p.read(folder/'metadata.json');out=p.HERE/'Cases'/cid
    r=p.read(out/'metrics.json');field=folder/'fields.npz'
    assert meta['status']=='completed_and_extracted'
    assert p.sha(field)==meta['fields_npz_sha256']==r['fields_npz_sha256']
    checkpoint=out/'SELECTED_FIGURE_MANIFEST.json'
    if checkpoint.exists() and not force:
        old=p.read(checkpoint)
        if (old.get('fields_npz_sha256')==r['fields_npz_sha256']
            and old.get('metadata_sha256')==p.sha(folder/'metadata.json')
            and old.get('metrics_file_sha256')==p.sha(out/'metrics.json')
            and old.get('renderer_sha256')==digest() and old.get('include_LE')==include_le):
            print(cid,'figure cache current',flush=True);return
    signals=csv_signals(out/'response.csv')
    with np.load(field) as z:
        T=z['time_s'];U=z['U_grip_physical_mm'];F=z['F_compressive_native_N'];A=z['mouth_increment_physical_mm'];eps=z['epsilon_core_actual'];X=z['xy_native_mm'];disp=z['U_native_mm'];conn=z['connectivity_index'];scale=float(meta['physical_scale'])
        ie=p.energy(z,'ALLIE',T)
        meaningful=np.zeros(len(T),bool) if ie is None else ie>=p.CFG['meaningful_internal_energy_fraction']*max(float(ie.max()),1e-30)
        p.plot_case(out,r,T,U,F,signals['F_detector_median_native_N'],A,eps,signals['KE_IE'],signals['energy_qualified'].astype(bool),X,disp,conn,scale,
            energy_ratios={k:signals[k] for k in ['KE_IE','AE_IE','VD_IE']},meaningful=meaningful)
        states=p.read(out/'SHAPE_STATES.json');ix=states['actual_frame_indices']
        le_available='LE_min_principal_inplane_IP_min' in z.files
        le_note='Not exported by this completed extraction.'
        if include_le and le_available:
            le=z['LE_min_principal_inplane_IP_min']
            assert le.shape==(len(T),len(conn)), 'LE fields must align with actual frames and element connectivity'
            values=le[ix]
            finite=values[np.isfinite(values)]
            if len(finite):
                loLE=min(float(finite.min()),-1e-9);norm=Normalize(vmin=loLE,vmax=0.)
                xy=(X[None,:,:]+disp[ix])*scale
                lo=xy.min((0,1));hi=xy.max((0,1));edges=p.exterior_edges(conn)
                ncols=min(6,len(ix));nrows=int(np.ceil(len(ix)/ncols))
                fig,axes=p.plt.subplots(nrows,ncols,figsize=(max(8.,1.95*ncols),5.4*nrows),squeeze=False,layout='constrained')
                for ax in axes.ravel()[len(ix):]:ax.set_visible(False)
                artist=None
                for ax,k,current,v in zip(axes.ravel(),ix,xy,values):
                    polygons=[current[row[row>=0]] for row in conn]
                    artist=PolyCollection(polygons,array=np.ma.masked_invalid(v),cmap='viridis',norm=norm,edgecolors='none',rasterized=True)
                    ax.add_collection(artist)
                    ax.add_collection(LineCollection((X*scale)[edges],colors='#a8a8a8',lw=.35))
                    ax.add_collection(LineCollection(current[edges],colors='#173247',lw=.4))
                    ax.set(xlim=(lo[0]-2,hi[0]+2),ylim=(lo[1]-2,hi[1]+2),aspect='equal',xlabel='x (physical mm)')
                    ax.set_title(f'frame {k}\nU={U[k]:.3f} mm\nεcore={100*eps[k]:.2f}%',fontsize=8)
                    ax.tick_params(labelsize=7)
                axes[0,0].set_ylabel('y (physical mm)',fontsize=8)
                fig.colorbar(artist,ax=list(axes.ravel()[:len(ix)]),shrink=.65,pad=.01,label='Minimum in-plane principal LE at element integration points')
                fig.suptitle(cid+' | saved continuum states at 1× displacement',fontsize=10)
                fig.supxlabel('Element integration-point minimum, no nodal averaging. One shared signed logarithmic-strain scale across the selected sequence. Grey: initial outline.',fontsize=8)
                for ext in ['png','pdf','svg']:fig.savefig(out/('Actual_Continuum_LE_Shape_Sequence.'+ext),dpi=200)
                p.plt.close(fig)
                le_note='Actual signed in-plane principal logarithmic strain, minimum over each element integration points; CPS4 extrema preserve all four integration points. No nodal averaging or artificial displacement amplification.'
        files=[]
        for stem in ['Continuum_Response','Actual_Continuum_Shape_Sequence']+(['Actual_Continuum_LE_Shape_Sequence'] if include_le and le_available else []):
            for ext in ['png','pdf','svg']:
                path=out/(stem+'.'+ext)
                if path.exists():files.append(dict(path=str(path),sha256=p.sha(path)))
        p.dump(checkpoint,dict(case_id=cid,fields_npz_sha256=r['fields_npz_sha256'],metadata_sha256=p.sha(folder/'metadata.json'),
            metrics_file_sha256=p.sha(out/'metrics.json'),renderer_sha256=digest(),include_LE=include_le,
            LE_output_available=le_available,LE_interpretation=le_note,actual_frame_indices=ix,
            displacement_magnification=1.,files=files,qualification='Actual saved driven continuum observations, not a static equilibrium/bifurcation certificate. Event and threshold states are kept as a sequence.'))
    print(cid,'selected response/shape plates rendered',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--case',action='append',required=True,dest='cases')
    parser.add_argument('--no-le',action='store_true')
    parser.add_argument('--force',action='store_true')
    opts=parser.parse_args()
    for name in opts.cases:render(name,not opts.no_le,opts.force)
