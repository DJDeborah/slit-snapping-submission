"""Sequential, bounded-memory refresh; no solver jobs or full shape rendering."""
from pathlib import Path
import argparse, subprocess, sys

P = Path(__file__).resolve().parent

def run(maps=False):
    steps = [('process_completed_fields.py',['--no-plots']),
             ('kinematic_diagnostics.py',[]),
             ('annotate_protocol_phases.py',[]),
             ('summarize_control_validation.py',[])]
    if maps:
        steps.append(('render_current_maps.py',[]))
        steps.append(('record_map_snapshot.py',[]))
    for name, args in steps:
        result = subprocess.run([sys.executable,str(P/name),*args],cwd=P)
        if result.returncode:
            raise SystemExit(result.returncode)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--maps',action='store_true',help='Refresh ten small-JSON map sheets; no full nodal-shape batch.')
    options=parser.parse_args()
    run(options.maps)
