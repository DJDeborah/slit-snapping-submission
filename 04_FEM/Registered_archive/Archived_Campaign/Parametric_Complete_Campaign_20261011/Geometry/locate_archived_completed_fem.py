"""Verify archived completion/input hashes and register N3 installation mapping."""
from pathlib import Path
import re, json
import numpy as np
import generate_registered_grid as gg

HERE=Path(__file__).resolve().parent

def run():
    manifest=gg.read(HERE/'GRID_MANIFEST.json');rows=[]
    for control in manifest['source_controls']:
        family=control['family'];registered=Path(control['inp_path'])
        if family.startswith('N3'):
            target=int(family[-1]);phys=gg.read(gg.N3ROOT/f'S{target}_baseline'/'physical_configuration.json')
            src=Path(phys['actual_source_input']);expected=phys['actual_source_sha256']
        else:
            phys=None;src=Path(control['source_path']);expected=control['inp_sha256']
        odb=src.with_suffix('.odb');sta=src.with_suffix('.sta')
        assert gg.sha(src)==expected
        assert odb.exists() and sta.exists()
        txt=sta.read_text(errors='replace');complete='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in txt
        assert complete
        nodes,els,sets,*_=gg.pc.parse(src)
        rnodes,rels,rsets,*_=gg.pc.parse(registered)
        mapping={};err=0.
        if phys:
            assert set(nodes)==set(rnodes) and els==rels
            err=max(float(np.max(abs(np.array(rnodes[n])-np.array([-nodes[n][0],100-nodes[n][1]])))) for n in nodes)
            assert err<1e-7
            for name,ids in rsets.items():
                matches=[k for k,v in sets.items() if set(v)==set(ids)]
                mapping[name]=matches
        else:
            assert gg.sha(src)==gg.sha(registered)
            mapping={name:[name] for name in rsets}
        wall=re.findall(r'WALLCLOCK TIME \(SEC\)\s*=\s*([\d.]+)',txt)
        row=dict(family=family,registered_control_inp=str(registered),registered_control_sha256=gg.sha(registered),
                 archived_job_inp=str(src),archived_job_inp_sha256=gg.sha(src),expected_source_sha256=expected,
                 archived_odb=str(odb),odb_bytes=odb.stat().st_size,odb_last_modified_epoch=odb.stat().st_mtime,
                 completion_sta=str(sta),completion_sta_sha256=gg.sha(sta),completed_successfully=complete,
                 wallclock_seconds=float(wall[-1]) if wall else None,
                 same_solver_input_as_registered_control=not bool(phys),
                 geometry_installation_map='(x,y)->(-x,100-y)' if phys else 'identity',
                 installed_geometry_max_abs_error_native_mm=err,named_set_mapping_registered_to_archived=mapping,
                 displacement_registration='u_installed=-u_archived+(0,-U_grip_native) after removing rotated source loaded-grip rigid translation; derive U from actual registered grip sets.' if phys else 'identity',
                 equivalence_scope='N3 exact rotated mesh/connectivity and registered set correspondence; static relative deformation is equivalent after rigid translation. Time-dependent rigid translation changes inertial frame, so this archived dynamic ODB is a bounded source comparison, not a byte-identical registered-control run.' if phys else 'Byte-identical input source control and completed archived Standard transient ODB.')
        rows.append(row)
        print(family,'complete; source hash matches; wall',row['wallclock_seconds'],'exact registered input',row['same_solver_input_as_registered_control'],flush=True)
    gg.dump(HERE/'ARCHIVED_COMPLETED_FEM_SOURCES.json',dict(cases=rows,all_completed=True,all_source_hashes_verified=True,
             no_ODB_opened_in_this_locator=True,ODB_readability_and_frame_extraction_by_solver_coordinator=True))

if __name__=='__main__':run()
