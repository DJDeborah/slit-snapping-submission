"""Renderonly ten current map sheets fromsmallJSON; nofieldsload/numericalrun."""
from pathlib import Path
import argparse,inspect
import process_completed_fields as p
a=argparse.ArgumentParser();a.add_argument('--family');a.add_argument('--plane',choices=['Width_Gap','Position_Gap']);x=a.parse_args()
d=p.read(p.HERE/'Data/FEM_OBSERVABLES_ALL_100.json')
# Select one presentation sheet per fresh process, retaining the full dataset
# for globally consistent candidate-word IDs. Numerical operators are unchanged.
source=inspect.getsource(p.maps)
family_line="    for family in sorted(set(r['family'] for r in rows)):\n"
assert source.count(family_line)==1
source=source.replace(family_line,family_line+"        if requested_family and family!=requested_family:continue\n")
plane_line=next(line for line in source.splitlines(True) if line.startswith('        for plane,xname,xs in '))
source=source.replace(plane_line,plane_line+"            if requested_plane and plane!=requested_plane:continue\n")
scope=dict(p.__dict__,requested_family=x.family,requested_plane=x.plane)
exec(compile(source,__file__,'exec'),scope)
scope['maps'](d['grid_cells'])
print('Refreshed continuum sheets:',x.family or 'all',x.plane or 'both',flush=True)
