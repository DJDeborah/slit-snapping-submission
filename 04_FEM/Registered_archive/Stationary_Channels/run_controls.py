from source_geometry import *
import regular_continuum as rc
if __name__=='__main__':
 n=int(sys.argv[1]);factor=float(sys.argv[2]) if len(sys.argv)>2 else .7;r=json.loads((ROOT/f'Geometry/N{n}/registration.json').read_text());p=r['parameters'];p['mesh_h']*=factor;rc.Model=SourceModel
 suffix='fine' if factor==.7 else f'h{p["mesh_h"]:g}'
 rc.run_case(p,ROOT/f'Controls/N{n}_{suffix}',steps=120)
