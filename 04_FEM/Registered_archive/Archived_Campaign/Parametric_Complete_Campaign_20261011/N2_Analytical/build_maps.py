"""Sampled physical parameter maps, failure ledger and sequence plates."""
from pathlib import Path
import json,csv,hashlib,collections,textwrap
import registered_beam as b
import numpy as np,pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,Normalize
from matplotlib.patches import Rectangle
HERE=b.HERE;FIG=HERE/'Figures';FIG.mkdir(exist_ok=True);LAW_TITLE='frozen dimensional root law';IS_W3=False
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':13,'axes.labelsize':12,'xtick.labelsize':11,'ytick.labelsize':11,'pdf.fonttype':42,'svg.fonttype':'none'})

def physical_thresholds(d):
    """First saved Euclidean-gap crossing, without interpolation/persistence."""
    out={}
    for threshold,suffix in ((.10,'0p10mm'),(.25,'0p25mm'),(.50,'0p50mm')):
        hits=[]
        for i in (1,2):
            jj=np.flatnonzero(d[f'S{i}_Euclidean_gap_increment_mm'].to_numpy()>=threshold)
            out[f'S{i}_first_{suffix}_U_mm']=float(d.U.iloc[jj[0]]) if len(jj) else None
            if len(jj):hits.append((float(d.U.iloc[jj[0]]),i))
        groups=[]
        for u,i in sorted(hits):
            if groups and abs(u-groups[-1][0])<1e-6:groups[-1][1].append(i)
            else:groups.append([u,[i]])
        out[f'opening_word_{suffix}']='→'.join('S'+str(v[0]) if len(v)==1 else '('+','.join('S'+str(i) for i in v)+')' for _,v in groups) or 'none'
    return out

def load():
    regs=[r for r in b.read(b.HERE.parent/'Geometry/GRID_MANIFEST.json')['cases'] if r['family'].startswith('N2_')]
    rows=[];raw=[]
    for r in regs:
        p=HERE/'Results'/r['case_id']/'h0.2_q16/result.json';z=b.read(p);raw.append(z)
        m=z.get('metrics',{});q=z.get('model_registration_QA',{});a=z.get('audit',{})
        rows.append(dict(case_id=r['case_id'],family=r['family'],W_mm=r['W_physical_mm'],g0_mm=r['g0_physical_mm'],dy_mm=r['position_physical_mm'],groups='|'.join(r['group_membership']),
            status=z['status'],strict_field_status=z.get('strict_field_status','unavailable'),strict_material_field_pass=q.get('strict_material_map_registration_pass'),
            strict_port_projection_residual_mm=q.get('strict_material_port_map_max_error_mm'),unbracketed_transition_count=a.get('unbracketed_transitions'),
            max_reference_return_mm=max(m.get('S1_reference_return_mm',0),m.get('S2_reference_return_mm',0)),
            max_aperture_reduction=max(m.get('S1_max_aperture_reduction',0),m.get('S2_max_aperture_reduction',0)),
            total_recontact_count=m.get('S1_recontact_count',0)+m.get('S2_recontact_count',0),
            critical_nominal_core_strain_percent=(100*m['first_finite_nominal_core_strain']) if m.get('first_finite_nominal_core_strain') is not None else None,
            critical_actual_core_strain_percent=(100*m['first_finite_core_actual_strain_before']) if m.get('first_finite_core_actual_strain_before') is not None else None,
            max_finite_force_loss_percent=(100*m.get('max_event_force_loss_fraction',0)),**m,
            **physical_thresholds(pd.read_csv(z['branch_path'])),
            inp_path=r['inp_path'],inp_sha256=r['inp_sha256'],result_path=str(p),result_sha256=b.sha(p),branch_path=z.get('branch_path'),shape_path=z.get('shape_path')))
    return pd.DataFrame(rows),raw

def maps(df,family,plane,group):
    part=df[(df.family==family)&df.groups.str.contains(plane)].copy()
    xkey='W_mm' if plane=='width_gap' else 'dy_mm';xs=sorted(part[xkey].unique());ys=sorted(part.g0_mm.unique())
    main=[('opening_word','Source normalized A≥0.05 opening',None),('finite_trigger_word','Confirmed finite trigger word',None),
        ('critical_actual_core_strain_percent','First finite event: actual core strain (%)','viridis'),('max_finite_force_loss_percent','Largest finite force loss (%)','magma'),
        ('regular_min_normalized_stiffness_Lcore','Regular minimum K Lcore / |F|peak','coolwarm'),('max_reference_return_mm','Lateral return toward reference (mm)','cividis')]
    extra=[('finite_count','Confirmed finite event count','viridis'),('regular_negative_stiffness_U_span_mm','Regular negative-stiffness span ΔU (mm)','magma'),
        ('S1_max_aperture_A','Maximum S1 aperture increment A1','Blues'),('S2_max_aperture_A','Maximum S2 aperture increment A2','Oranges'),
        ('max_aperture_reduction','Largest aperture reduction (dimensionless)','cividis'),('strict_port_projection_residual_mm','Rigid-field registration residual (mm)','magma')]
    physical=[('opening_word_0p10mm','Opening at Δg≥0.10 mm',None),('opening_word_0p25mm','Opening at Δg≥0.25 mm',None),('opening_word_0p50mm','Larger opening Δg≥0.50 mm',None)]
    metrics=main if group=='Main' else physical if group=='Physical_Opening' else extra
    fig,aa=plt.subplots(1 if group=='Physical_Opening' else 2,3,figsize=(11.6,4.7 if group=='Physical_Opening' else 8.4),layout='constrained')
    legend=[]
    for ax,(key,title,cmap) in zip(aa.ravel(),metrics):
        categorical=cmap is None
        vals=sorted(set(df[key].dropna().astype(str))) if categorical else []
        cats={v:i for i,v in enumerate(vals)}
        pal=['#dce8f2','#4393c3','#f1a340','#998ec3','#2166ac','#5aae61','#b35806','#762a83','#c2a5cf','#7b3294','#a6dba0','#fddbc7','#b2182b']
        cm=ListedColormap(pal[:len(vals)]) if categorical else plt.get_cmap(cmap)
        if categorical:norm=Normalize(-.5,max(.5,len(vals)-.5))
        else:
            globalpart=df[df.groups.str.contains(plane)]
            vv=pd.to_numeric(globalpart[key],errors='coerce').dropna();lo=float(vv.min()) if len(vv) else 0;hi=float(vv.max()) if len(vv) else 1
            if lo==hi:hi=lo+1
            norm=Normalize(lo,hi)
        for xi,x in enumerate(xs):
            for yi,y in enumerate(ys):
                row=part[(part[xkey]==x)&(part.g0_mm==y)].iloc[0];v=row.get(key)
                missing=pd.isna(v);color='#eeeeee' if missing else cm(norm(cats[str(v)] if categorical else float(v)))
                patch=Rectangle((xi-.5,yi-.5),1,1,facecolor=color,edgecolor='white',linewidth=1.5);ax.add_patch(patch)
                unbracketed=int(row.unbracketed_transition_count or 0) if pd.notna(row.unbracketed_transition_count) else 0
                if row.status!='complete':patch.set_hatch('///')
                label='NA' if missing else str(v) if categorical else f'{float(v):.3g}'
                if key.startswith('critical_') and missing and row.status=='complete':label='none'
                if categorical:label=label.replace('→','\n→ ')
                if unbracketed:label+=' †'
                lum=0.2126*color[0]+.7152*color[1]+.0722*color[2] if not isinstance(color,str) else 1
                ax.text(xi,yi,label,ha='center',va='center',fontsize=10.5 if categorical else 11,color='white' if lum<.48 else '#222',linespacing=1.)
                ax.plot(xi,yi,'o',ms=2.2,color='#111',alpha=.22)
        ax.set(xlim=(-.5,len(xs)-.5),ylim=(-.5,len(ys)-.5),xticks=range(len(xs)),xticklabels=[f'{x:g}' for x in xs],yticks=range(len(ys)),yticklabels=[f'{x:g}' for x in ys])
        ax.set_xlabel('Physical carrier width W (mm)' if xkey=='W_mm' else 'Lower-slit translation Δy1 (mm)')
        ax.set_ylabel('Initial vertical mouth gap g0 (mm)');ax.set_title(textwrap.fill(title,31))
        if not categorical:
            fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cm),ax=ax,fraction=.047,pad=.03)
    fig.suptitle(f"{family.replace('_',' ')} · {'width × gap' if plane=='width_gap' else 'position × gap at W=10 mm'}\nProjected beam · {LAW_TITLE}",fontsize=15)
    fig.supxlabel(('First saved Euclidean gap crossing · grouped slits cross in the same saved U frame, not a polished simultaneous onset\nNumerical thresholds; no video spatial-resolution calibration · sampled cells only; no interpolation' if group=='Physical_Opening' else 'Sampled cells only · 10×5 mm Euler end necks · actual core strain = (P1_U2−P3_U2)/110\nNominal = Ugrip/110; grip gauge = Ugrip/120 · F = structural fold; S1/S2 = finite release trigger · no interpolation'),fontsize=10.5)
    name=f'{family}_{plane}_{group}_Maps'
    for ext in ('png','pdf','svg'):fig.savefig(FIG/f'{name}.{ext}',dpi=220)
    plt.close(fig)
    return dict(id=name,png=str(FIG/f'{name}.png'),pdf=str(FIG/f'{name}.pdf'),svg=str(FIG/f'{name}.svg'),case_ids=part.case_id.tolist(),metrics=[m[0] for m in metrics],
        caption=f'{family} sampled {plane} grid (12 cells; {LAW_TITLE}). The carrier reference, variable section and CAD neutral ports derive from the registered common INP. The seven inherited dimensionless parameters, barrier shape and 0.85 effective section reduction are frozen. '+('Only separable local root elastic/coupling and barrier energy scale by (W/10)^3; carrier and terminal necks remain their registered integrated operators. ' if IS_W3 else 'The dimensional local root elastic/coupling and barrier energies are held fixed. ')+ 'The rigid-section field projection residual is retained; these are conditional rod predictions, not whole-domain continuum fields. '+('Physical opening uses the first saved Euclidean mouth-distance-increment crossing at 0.10/0.25/0.50 mm, without interpolation or persistence. A grouped word denotes the same saved U frame, not strict simultaneous onset. Thresholds are numerical and have not been calibrated to video spatial resolution. ' if group=='Physical_Opening' else 'The source normalized aperture sequence uses A=0.05 plus 0.15 mm persistence. Actual core strain is computed from moving core ports and is distinct from Ugrip/110. ')+ 'Finite release/fold events require same-U stable landing, finite state jump and positive energy loss. Regular negative stiffness excludes duplicate-U jumps. The literal gap is vertical mouth clearance, with the tip retained by a spatial taper, rather than a uniform kerf.')

def sequence_plate(z):
    p=Path(z['shape_path']);data=b.read(p);d=pd.read_csv(z['branch_path']);allstates=data['states']
    from run_campaign import finite
    finiteU=[float(e['U_event_mm']) for e in z['certificates'] if finite(e)]
    ev=[s for s in allstates if s['sample_role'] in ('event_before','event_after') and any(abs(s['U_mm']-u)<1e-7 for u in finiteU)]
    keep={allstates[0]['index']:allstates[0],allstates[-1]['index']:allstates[-1]}
    keep.update({s['index']:s for s in ev})
    for jj in np.linspace(0,len(allstates)-1,6).astype(int):
        if len(keep)>=6:break
        s=allstates[jj];keep[s['index']]=s
    states=sorted(keep.values(),key=lambda s:s['index'])
    n=len(states);cols=5 if n>8 else n;rows=int(np.ceil(n/cols))
    fig=plt.figure(figsize=(11.6,3.5*rows+2.2),layout='constrained');gs=fig.add_gridspec(rows+1,cols,height_ratios=[2.1]*rows+[1])
    allx=[p[0] for s in states for p in s['nodes_mm'].values()];xmin=min(allx)-5;xmax=max(allx)+5
    for j,s in enumerate(states):
        ax=fig.add_subplot(gs[j//cols,j%cols]);nodes={k:np.array(v) for k,v in s['nodes_mm'].items()}
        for c in s['carriers']:
            pp=np.array(c['points_mm']);ax.plot(pp[:,0],pp[:,1],color='#555',lw=2)
        for a,c in (('B','P1'),('P3','T')):
            pp=np.array([nodes[a],nodes[c]]);ax.plot(pp[:,0],pp[:,1],color='#777',lw=3)
        for i,color in ((1,'#1f77b4'),(2,'#e18128')):
            for jj in (2*i-1,2*i):
                pp=np.array([nodes[f'C{jj}'],nodes[f'R{jj}']]);ax.plot(pp[:,0],pp[:,1],color='#888',lw=1.2)
            pp=np.array([nodes[f'S{i}m'],nodes[f'R{2*i-1}']]);ax.plot(pp[:,0],pp[:,1],color=color,lw=2)
            pp=np.array([nodes[f'S{i}p'],nodes[f'R{2*i}']]);ax.plot(pp[:,0],pp[:,1],color=color,lw=2)
            pp=np.array([nodes[f'S{i}m'],nodes[f'S{i}p']]);ax.plot(pp[:,0],pp[:,1],color=color,lw=2)
        for k in ('B','T'):ax.plot(*nodes[k],marker='s',ms=4,color='#333')
        ax.set_aspect('equal');ax.set_xlim(xmin,xmax);ax.set_ylim(17,143);ax.axis('off')
        role=s['sample_role'].replace('event_','').replace('regular','branch')
        ax.set_title(f"U={s['U_mm']:.3f}\n{role}",fontsize=11)
    ax=fig.add_subplot(gs[rows,:cols//2]);ax.plot(d.U,d.A1,label='S1',color='#1f77b4');ax.plot(d.U,d.A2,label='S2',color='#e18128')
    ax.axhline(.05,color='#999',ls=':',lw=1);ax.set(xlabel='Grip displacement U (mm)',ylabel='Aperture increment A');ax.legend(fontsize=10,frameon=False)
    ax2=fig.add_subplot(gs[rows,cols//2:]);f=d.reaction_model.to_numpy();ax2.plot(d.U,f/max(abs(f)),color='#444')
    ax2.set(xlabel='Grip displacement U (mm)',ylabel='Force / own peak |F|')
    for j,s in enumerate(states):
        for a in (ax,ax2):a.axvline(s['U_mm'],color='#999',lw=.5,alpha=.4)
    fig.suptitle(z['case_id']+' · map-matched ROM shape sequence\n'+LAW_TITLE,fontsize=14)
    name=z['case_id']+'_Shape_Sequence'
    for ext in ('png','pdf','svg'):fig.savefig(FIG/f'{name}.{ext}',dpi=220)
    plt.close(fig)
    return dict(id=name,png=str(FIG/f'{name}.png'),pdf=str(FIG/f'{name}.pdf'),svg=str(FIG/f'{name}.svg'),case_ids=[z['case_id']],
        caption='Registered projected-beam carrier and rigid-root sequence from the same map cell and saved q branch. Markers below show the displayed states on complete aperture and force paths. Every confirmed finite event is shown with its pre/post states, together with initial/final and selected regular states; a second filmstrip row is used when necessary. All bracketed states and integer-U states remain in shape_sequence.json. This is a rod skeleton; whole-domain section/strain fields require 2D FEM.')

def main():
    df,raw=load();df.to_csv(HERE/'N2_40_CELL_MAP_METRICS.csv',index=False)
    gallery=[]
    for family in ('N2_RR','N2_RL'):
        for plane in ('width_gap','position_gap'):
            for group in ('Physical_Opening','Main','Supplementary'):gallery.append(maps(df,family,plane,group))
    chosen=['N2_RR_W8_G0p03_P0','N2_RR_W12_G0p03_P0','N2_RR_W10_G0p03_Pm10','N2_RL_W8_G0p03_P0','N2_RL_W12_G0p03_P0','N2_RL_W10_G0p03_P10','N2_RL_W10_G0p03_Pm10']
    key=lambda z:(z['registration']['family'],z['metrics'].get('opening_word'),z['metrics'].get('finite_trigger_word'))
    selected=[];seen=set()
    for cid in chosen+[z['case_id'] for z in raw]:
        z=next(z for z in raw if z['case_id']==cid)
        if z['status']=='complete' and key(z) not in seen:
            g=sequence_plate(z);g['case_ids']=[a['case_id'] for a in raw if key(a)==key(z)];g['representative']=cid
            g['caption']+=' Other listed cells share this family, original normalized opening word and finite trigger word; their exact complete q/shape files remain separate.'
            gallery.append(g);selected.append(dict(representative=cid,represented_cells=g['case_ids'],response_class=key(z)));seen.add(key(z))
    b.dump(HERE/'SHAPE_RESPONSE_CLASS_REGISTRATION.json',dict(classes=selected,all_grid_cells_covered=sorted(c for a in selected for c in a['represented_cells'])==sorted(df.case_id.tolist())))
    b.dump(HERE/'FIGURE_GALLERY.json',gallery)
    summary=dict(total_cells=len(df),status_counts=dict(collections.Counter(df.status)),opening_by_family={f:dict(collections.Counter(df[df.family==f].opening_word)) for f in df.family.unique()},
        finite_words_by_family={f:dict(collections.Counter(df[df.family==f].finite_trigger_word)) for f in df.family.unique()},
        strict_field_registration_failures=int((df.strict_material_field_pass==False).sum()),port_residual_range_mm=[float(df.strict_port_projection_residual_mm.min()),float(df.strict_port_projection_residual_mm.max())],
        unbracketed_transitions=int(df.unbracketed_transition_count.sum()),max_kkt=float(df.max_kkt.max()),max_shape_endpoint_error_mm=max(c['endpoint_error_mm'] for z in raw if z.get('shape_path') for s in b.read(z['shape_path'])['states'] for c in s['carriers']))
    b.dump(HERE/'KEY_NUMBERS.json',summary);b.dump(HERE/'RAW_GRID_RESULTS.json',raw)
    ledger=df[['case_id','status','strict_field_status','strict_material_field_pass','strict_port_projection_residual_mm','unbracketed_transition_count','result_path']]
    ledger.to_csv(HERE/'MODEL_FAILURE_AND_UNCERTAINTY_LEDGER.csv',index=False)
    src=[]
    for z in raw:
        r=z['registration'];src += [dict(path=r['inp_path'],sha256=r['inp_sha256'],role='common physical input'),dict(path=z['branch_path'],sha256=b.sha(z['branch_path']),role='full frozen rod branch')]
    b.dump(HERE/'SOURCE_MANIFEST.json',src)
    files=[p for p in HERE.rglob('*') if p.is_file() and p.name!='PACKAGE_HASHES.json' and 'Previous_Attempts' not in p.parts and (IS_W3 or 'RootLaw_W3' not in p.parts)]
    b.dump(HERE/'PACKAGE_HASHES.json',{'files':[dict(path=str(p.relative_to(HERE)),sha256=b.sha(p)) for p in files]})
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    if '--w3' in b.sys.argv:
        HERE=b.HERE/'RootLaw_W3';FIG=HERE/'Figures';FIG.mkdir(parents=True,exist_ok=True)
        LAW_TITLE='geometry-scaled local root W³ hypothesis';IS_W3=True
    main()
