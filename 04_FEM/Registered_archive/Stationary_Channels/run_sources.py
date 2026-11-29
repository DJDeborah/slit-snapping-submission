from source_geometry import *
import regular_continuum as rc
if __name__=='__main__':
 n=int(sys.argv[1]);r=register(n);p=r['parameters'];rc.Model=SourceModel
 rc.run_case(p,ROOT/f'Loading/N{n}',steps=60)
