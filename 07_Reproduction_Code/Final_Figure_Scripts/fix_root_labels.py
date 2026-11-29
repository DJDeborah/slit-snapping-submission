from pathlib import Path
import sys,shutil
O=Path(r'F:\CodexOutputs\Final_Main_SI_Figures_20261129');sys.path.insert(0,str(O/'Code'))
import plot_support as p
from plot_support import *
p.O=O/'Figures/SI'
s=(O/'Code/build_si_figures.py').read_text('utf-8');a=s.index('def combine_final');b=s.index("ps=[native('Figure_S02'",a);s=s[a:b].replace("'Recovered root'","''")
exec(s)
im=Image.open(O/'Figures/SI/Figure_S02.png');im.thumbnail((1600,2300));im.save(O/'Figures/SI/Figure_S02_preview.png')