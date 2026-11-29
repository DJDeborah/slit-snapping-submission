from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).parent))
from plot_support import *
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap
p=O/'Code/build_focused_figures.py';code=p.read_text(encoding='utf-8')
code=code.replace("(6,2) if r.FE_ID=='F4'","(6,-7) if r.FE_ID=='F4'").replace("(5,2) if r.FE_ID=='F4'","(5,-7) if r.FE_ID=='F4'")
# Current exact source has (6,2); fallback for its preceding revision uses (5,-7).
code=code.replace("(6,2) if r.FE_ID=='F4'","(6,-7) if r.FE_ID=='F4'")
code=code.replace("a.set_position([.2,.28,.72,.65]);f.legend(*a.get_legend_handles_labels(),loc='lower center',ncol=1,fontsize=10)","a.set_position([17/82,15/76,59/82,52/76]);a.legend(loc='upper right',ncol=1,fontsize=10,frameon=True,facecolor='white',edgecolor='none',framealpha=.95)")
p.write_text(code,encoding='utf-8')
PANELS.update(json.loads((O/'Evidence/panel_manifest.json').read_text(encoding='utf-8')))
exec(code[code.index("D=O/'Data/kink_original'"):code.index("f,a=empty('kink_height'")])
exec(code[code.index("allrows=csv("):code.index("plate(15,")])
figs=json.loads((O/'Evidence/final_manifest.json').read_text(encoding='utf-8'))
for n,layout in [(8,None),(15,[(0,0,82,76),(84,0,82,76),(0,79,82,76),(84,79,82,76),(0,156,166,17)])]:
 z=figs[n-1];combine(z['key'],z['title'],z['panels'],layout=layout)
figs[8]['context']=figs[8]['context'].replace('below Section S10.2','in Section S10.3.1')
(O/'Evidence/final_manifest.json').write_text(json.dumps(figs,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'Evidence/panel_manifest.json').write_text(json.dumps(PANELS,ensure_ascii=False,indent=2),encoding='utf-8')
p=O/'Code/polish_captions.py';s=p.read_text(encoding='utf-8').replace('below Section S10.2','in Section S10.3.1');p.write_text(s,encoding='utf-8')
