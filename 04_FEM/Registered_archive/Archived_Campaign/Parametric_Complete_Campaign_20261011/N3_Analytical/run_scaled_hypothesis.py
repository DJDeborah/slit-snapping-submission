"""Independent alternative geometry-scaled-root campaign; no matching/refit."""
from pathlib import Path
import os,sys,time,concurrent.futures
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
import run_campaign as main
from geometry_scaled_root_adapter import build_scaled_model

def one_scaled(row,umax):
    main.build_model=build_scaled_model
    return main.one(row,umax,.1,subdir='Geometry_Scaled_Root_Law/Branches')

def run():
    t=time.time();out=HERE/'Geometry_Scaled_Root_Law';out.mkdir(exist_ok=True)
    source=main.ms.read(HERE/'CAMPAIGN_REGISTRATION.json');done=main.ms.read(HERE/'GRID_COMPLETION.json')
    assert done['expected']==63 and len(done['cases'])==63,'Freeze all main resolved/failure outcomes before this separate hypothesis.'
    reg=dict(source);reg.update(hypothesis='geometry-scaled local elastic/root law W^3',main_result_completion=str(HERE/'GRID_COMPLETION.json'),
        main_result_completion_sha256=main.ms.sha(HERE/'GRID_COMPLETION.json'),
        law='Only separated local opening/joint/nearest-neighbour elastic blocks scale by (W/6.4mm)^3. Barrier amplitude b*k scales once through k; b=0 in this frozen source. Integrated carrier and original neck matrices stay unchanged.',
        physical_limitations='Declared cubic second-moment/root-stiffness transfer with unchanged effective flexural length and thickness. A homothetically scaled root length would generally give W^2 rotational stiffness, so this W^3 assumption is not an exact similarity theorem. Source controls exact; no response fitting.')
    main.ms.dump(out/'CAMPAIGN_REGISTRATION.json',reg);results=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=1) as pool:
        futures={pool.submit(one_scaled,r,source['loading']['native_final_compression_mm']):r for r in source['cases']}
        for f in concurrent.futures.as_completed(futures):
            r=f.result();results.append(r)
            main.ms.dump(out/'GRID_PROGRESS.json',dict(completed=len(results),expected=63,elapsed_s=time.time()-t,
                cases=[dict(case_id=z['case_id'],complete=z['complete'],outcome=z['outcome']) for z in results]))
    main.ms.dump(out/'GRID_COMPLETION.json',dict(expected=63,completed_paths=sum(z['complete'] for z in results),
        resolved_prefixes=sum(z['solved'] for z in results),elapsed_s=time.time()-t,
        cases=[dict(case_id=z['case_id'],complete=z['complete'],solved=z['solved'],outcome=z['outcome'],
            result=str((out/'Branches'/z['case_id']/'result.json').resolve())) for z in results]))

if __name__=='__main__':run()
