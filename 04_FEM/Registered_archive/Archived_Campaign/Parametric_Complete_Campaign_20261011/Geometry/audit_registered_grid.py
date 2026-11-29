"""Read exported decks back, audit source invariants, and show actual meshes."""
from pathlib import Path
import json, hashlib, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import generate_registered_grid as gg

HERE=Path(__file__).resolve().parent

def nonnode_digest(path):
    rows=[]; innode=False
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('*'):
            innode=gg.pc.keyword(line)=='*node'; rows.append(line)
        elif not innode: rows.append(line)
    return hashlib.sha256('\n'.join(rows).encode()).hexdigest()

def run():
    manifest=gg.read(HERE/'GRID_MANIFEST.json')
    srcs={s.family:s for s in gg.sources()}
    checks=[]
    for r in manifest['cases']:
        s=srcs[r['family']]
        nodes,els,sets,section,*_=gg.pc.parse(r['inp_path'])
        xy=np.array([nodes[int(n)] for n in s.ids])
        a,j=s.mesh_measures(xy)
        errors=[]
        for m in r['mouth_registration']:
            lo=np.mean([nodes[n] for n in m['lower_mouth_node_labels']],0)
            hi=np.mean([nodes[n] for n in m['upper_mouth_node_labels']],0)
            errors.append(abs((hi[1]-lo[1])*s.scale-r['g0_physical_mm']))
        row=dict(case_id=r['case_id'],inp_sha256=gg.sha(r['inp_path']),
                 input_hash_matches_manifest=gg.sha(r['inp_path'])==r['inp_sha256'],
                 same_all_nonnode_content=nonnode_digest(r['inp_path'])==nonnode_digest(s.source),
                 same_element_topology=els==s.elements,same_named_sets=sets==s.sets,same_section=section==s.section,
                 minimum_signed_area=min(a.values()),minimum_jacobian=min(j.values()),
                 maximum_vertical_gap_error_physical_mm=max(errors),
                 maximum_fixed_endnode_error_native_mm=float(np.max(abs(xy[[s.idx[n] for n in s.end_contributing_ids]]-s.xy[[s.idx[n] for n in s.end_contributing_ids]]))))
        row['pass']=all(row[k] for k in ['input_hash_matches_manifest','same_all_nonnode_content','same_element_topology','same_named_sets','same_section']) and row['minimum_signed_area']>0 and row['minimum_jacobian']>0 and row['maximum_vertical_gap_error_physical_mm']<1e-10 and row['maximum_fixed_endnode_error_native_mm']==0
        checks.append(row)
    assert all(r['pass'] for r in checks)
    sourcecontrols=[dict(family=r['family'],byte_identical=gg.sha(r['inp_path'])==gg.sha(r['source_path'])==r['inp_sha256']) for r in manifest['source_controls']]
    assert all(r['byte_identical'] for r in sourcecontrols)
    figs=[]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    for family,s in srcs.items():
        choices=[(8.,.03,0.),(12.,.24,0.),(10.,.06,min(s.positions)),(10.,.06,max(s.positions))]
        fig,axes=plt.subplots(1,4,figsize=(10.8,6.4),layout='constrained')
        for ax,(w,g,p) in zip(axes,choices):
            r=next(r for r in manifest['cases'] if r['family']==family and r['W_physical_mm']==w and r['g0_physical_mm']==g and r['position_physical_mm']==p)
            nodes,els,sets,*_=gg.pc.parse(r['inp_path'])
            xy=np.array([nodes[int(n)] for n in s.ids])*s.scale
            ghost=s.xy*s.scale
            edges=np.array([[xy[s.idx[a]],xy[s.idx[b]]] for a,b in s.boundary])
            oldedges=np.array([[ghost[s.idx[a]],ghost[s.idx[b]]] for a,b in s.boundary])
            ax.add_collection(LineCollection(oldedges,colors='#c8c8c8',linewidths=.5))
            ax.add_collection(LineCollection(edges,colors='#214e72',linewidths=.9))
            for name,color in [('GRIP_BOTTOM','#bc553d'),('GRIP_TOP','#bc553d')]:
                pts=np.array([nodes[n] for n in sets[name]])*s.scale
                ax.scatter(pts[:,0],pts[:,1],s=4,c=color,alpha=.75,zorder=3)
            for m in r['mouth_registration']:
                q=np.array(m['mouth_native_mm'])*s.scale
                ax.scatter(q[:,0],q[:,1],s=11,c='#008577',zorder=5)
                ax.annotate(f"S{m['slit']}",(q[:,0].mean(),q[:,1].mean()),xytext=(5,0),textcoords='offset points',fontsize=9,color='#008577')
            allpts=np.vstack([xy,ghost]);ax.set_xlim(allpts[:,0].min()-3,allpts[:,0].max()+3);ax.set_ylim(allpts[:,1].min()-3,allpts[:,1].max()+3)
            ax.set_aspect('equal');ax.set_xlabel('x (printed physical mm)')
            ax.set_title(f'W={w:g} mm; g₀={g:g} mm\nΔy(S{s.position_slit})={p:g} mm',fontsize=10)
        axes[0].set_ylabel('y (printed physical mm)')
        word=next(r['geometry']['chirality'] for r in manifest['cases'] if r['family']==family)
        fig.suptitle(f'{family}: installed mouth sides {word}; fixed source fixture in all cells',fontsize=13)
        fig.supxlabel('Blue: exported mesh exterior; gray: archived source; red: identical named grips; green: actual mouth nodes',fontsize=9)
        folder=HERE/'Figures';folder.mkdir(exist_ok=True)
        for ext in ['png','pdf','svg']:
            path=folder/f'{family}_Registered_Geometry_Preview.{ext}';fig.savefig(path,dpi=220)
            if ext=='png': figs.append(dict(family=family,path=str(path),sha256=gg.sha(path)))
        plt.close(fig)
    audit=dict(cells=len(checks),all_pass=True,checks=checks,source_controls=sourcecontrols,
               manifest_sha256=gg.sha(HERE/'GRID_MANIFEST.json'),generator_sha256=gg.sha(HERE/'generate_registered_grid.py'),
               audit_script_sha256=gg.sha(__file__),figures=figs,
               scope='Geometry/input audit only; solver completion, mesh refinement, energy/rate sensitivity and physical equilibrium branch verification belong to solver campaign.')
    gg.dump(HERE/'INDEPENDENT_INPUT_AUDIT.json',audit)
    print('AUDIT PASS',len(checks),'cells; source controls',len(sourcecontrols),'actual geometry previews',len(figs),flush=True)

if __name__=='__main__':run()
