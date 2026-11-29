"""Bind incremental map files to their exact aggregate numerical snapshot."""
from pathlib import Path
import hashlib, json, time

P=Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def run():
    source=P/'Data/FEM_OBSERVABLES_ALL_100.json'
    data=json.loads(source.read_text(encoding='utf-8-sig'))
    figures=[]
    for family in sorted({r['family'] for r in data['grid_cells']}):
        for plane in ['Width_Gap','Position_Gap']:
            rows=[r for r in data['grid_cells'] if r['family']==family and
                  (r['position_physical_mm']==0 if plane=='Width_Gap' else r['W_physical_mm']==10)]
            paths=[P/'Figures'/f'{family}_{plane}_Continuum_Observed_Maps.{ext}' for ext in ['png','pdf','svg']]
            figures.append(dict(family=family,plane=plane,registered_cells=len(rows),
                completed_paths=sum(r['status']=='completed_observables' for r in rows),
                files=[dict(path=str(p),sha256=sha(p)) for p in paths]))
    manifest=dict(updated_unix=time.time(),status='incremental_snapshot',
        completed_grid_cells=data['completed_grid_observable_count'],registered_grid_cells=100,
        aggregate_data_sha256=sha(source),processor_sha256=data['processor_sha256'],
        figures=figures,qualification='A byte-bound incremental figure snapshot. Queue progress may later change; completed numerical values remain bound to authoritative extraction hashes.')
    (P/'Data/MAP_SNAPSHOT_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Map snapshot bound:',manifest['completed_grid_cells'],'/100',flush=True)

if __name__=='__main__':
    run()
