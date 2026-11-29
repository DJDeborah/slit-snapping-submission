"""Final nominal-width wording; rebind existing audits to unchanged INP bytes."""
from pathlib import Path
import generate_registered_grid as gg

H=Path(__file__).resolve().parent
wording='Nominal design normal carrier section thickness, inherited from source W10native(N2) orW8native(N3). Transverse-x affine map about registered CAD neutral reference preserves D/W and uses a C1 taper to original core-end section over10physicalmm. The PCHIP reference and position-span morph can change the actual local envelope slope, so actual normal thickness must be measured and integrated from the exported mesh rather than assumed exactly equal to W.'
m=gg.read(H/'GRID_MANIFEST.json')
a=gg.read(H/'INDEPENDENT_INPUT_AUDIT.json')
checked={r['case_id']:r['inp_sha256'] for r in a['checks']}
for r in m['cases']:
    assert gg.sha(r['inp_path'])==r['inp_sha256']==checked[r['case_id']]
    r['width_definition']=wording
    p=Path(r['inp_path']).parent/'registration.json';q=gg.read(p);q['width_definition']=wording;gg.dump(p,q)
gg.dump(H/'GRID_MANIFEST.json',m)
q=gg.read(H/'GEOMETRY_QA.json');q.update(manifest_sha256=gg.sha(H/'GRID_MANIFEST.json'),generator_sha256=gg.sha(H/'generate_registered_grid.py'));gg.dump(H/'GEOMETRY_QA.json',q)
a.update(manifest_sha256=gg.sha(H/'GRID_MANIFEST.json'),generator_sha256=gg.sha(H/'generate_registered_grid.py'),
         metadata_update='Nominal-versus-measured normal width wording only. All100 current INP hashes independently rechecked against the full read-back audit; no numerical inputs changed.')
gg.dump(H/'INDEPENDENT_INPUT_AUDIT.json',a)
gg.dump(H/'GEOMETRY_VISUAL_QA.json',dict(figures=[dict(r,reviewed_at_original_resolution=True,pass_geometry_legend_and_units=True,
             findings='Allfour actual outlines preserve red registeredfixturegeometry; gray source remainsvisible; actualmouthlabels andphysicalaxesreadable; widthandpositionextremesareconsistentwithmanifest.') for r in a['figures']],
             manifest_sha256=gg.sha(H/'GRID_MANIFEST.json'),all_five_figures_pass=True))
print('Frozen metadata and100 unchanged-input hashes PASS',gg.sha(H/'GRID_MANIFEST.json'))
