"""Match actual low-damping simulation histories to their run decks and ODBs."""
from pathlib import Path
import hashlib,json
import numpy as np
from campaign_model import OUT
SRC=Path('F:/codex-home%/visualizations/2026/09/01/01a05b6c-2c42-7443-8227-4a482d2ed025/low_damping_rr_rl_20260906')
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def nodes(p):
    on=False;n={}
    for s in p.read_text().splitlines():
        if s.startswith('*'):on=s.lower()=='*node';continue
        if on:
            v=s.split(',')
            if len(v)>2:n[int(v[0])]=[float(v[1]),float(v[2])]
    return n
rows=[]
for c in ['RR_T8_B8','RL_T8_B8']:
    csv=SRC/'extracted'/f'{c}_F_A050_MN.csv';local=OUT/'Inputs/FEM'/csv.name
    deck=SRC/'jobs'/f'{c}_F_A050_MN'/f'{c}_F_A050_MN.inp'
    odb=deck.with_suffix('.odb')
    assert sha(csv)==sha(local)
    a=nodes(OUT/'Inputs/FEM'/f'{c}.inp');b=nodes(deck)
    assert a.keys()==b.keys()
    delta=max(np.max(abs(np.array(a[k])-b[k])) for k in a)
    assert delta<1e-8
    rows.append(dict(case=c,source_csv=str(csv),csv_sha256=sha(csv),source_run_deck=str(deck),
        source_odb=str(odb),odb_bytes=odb.stat().st_size,odb_sha256=sha(odb),
        outline_vs_run_node_error_mm=delta,nodes=len(a),
        protocol='Abaqus Standard implicit transient fidelity, alpha=-0.05; smooth-step displacement to 24.2 mm over 12 s followed by 1 s hold; output nominal interval 0.02 s',
        note='The case.inp file is the parent geometry deck; Run_decks contains the actual dynamic run input. Neither is a newly run simulation.'))
(OUT/'Checks/FEM_source_trace.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
print(json.dumps(rows,indent=2))
