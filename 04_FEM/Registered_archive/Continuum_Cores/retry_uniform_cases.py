from regular_continuum import *
import regular_continuum as rc
from curved_geometry import UniformModel
ROOT=Path(__file__).resolve().parent;rc.Model=UniformModel
man=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text());status=json.loads((ROOT/'UNIFORM_CAMPAIGN_STATUS.json').read_text());out={}
if (ROOT/'POSITION_SELECTOR_STATUS.json').exists():status.update(json.loads((ROOT/'POSITION_SELECTOR_STATUS.json').read_text()))
for cid,s in status.items():
    if s.get('completed'):continue
    folder=ROOT/'Uniform_Campaign_Retry'/cid
    try:
        if not (folder/'status.json').exists() or not json.loads((folder/'status.json').read_text()).get('completed'):rc.run_case(man['cases'][cid],folder,steps=120)
        out[cid]=json.loads((folder/'status.json').read_text())
    except Exception as exc:out[cid]=dict(completed=False,error=repr(exc));print(cid,'ERROR',repr(exc),flush=True)
    (ROOT/'UNIFORM_RETRY_STATUS.json').write_text(json.dumps(out,indent=2))
