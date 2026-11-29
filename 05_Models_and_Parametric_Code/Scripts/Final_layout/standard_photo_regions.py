from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from tonight_plates import *
out=Image.new('RGB',(4*258,390),'white')
for j,case in enumerate(['RR_TrBc','RR_TcBr','RL_TrBc','RL_TcBr']):
 im=rgb(base/f'M3_{chr(97+j)}_photos_{case}.png')
 lo,hi=(10,266) if j%2==0 else (19,274)
 im=im.crop((lo,176 if j<2 else 179,hi,555 if j<2 else 557));out.paste(im,(j*258,0))
out.save(W/'standard_four_ref.jpg')

