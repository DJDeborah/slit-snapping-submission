"""One fresh process per case bounds memory retained by numerical libraries."""
from pathlib import Path
import json,sys,subprocess
ROOT=Path(__file__).resolve().parent
if len(sys.argv)>1:
    import regular_continuum as rc
    from curved_geometry import UniformModel
    cid=sys.argv[1];man=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text());rc.Model=UniformModel
    if len(sys.argv)>2 and sys.argv[2]=='channel':
        import conditional_channel as cc
        cc.Model=UniformModel;site=int(sys.argv[3]);U=float(sys.argv[4]);cc.run(man['cases'][cid],site,U,sys.argv[5],qend=4.,steps=90)
    else:rc.run_case(man['cases'][cid],ROOT/'Uniform_Campaign_Retry'/cid,steps=120)
else:
    man=json.loads((ROOT/'UNIFORM_CAMPAIGN_DESIGN.json').read_text());fail=[]
    for cid in man['cases']:
        passed=False
        for group in ['Uniform_Campaign','Uniform_Campaign_Retry']:
            f=ROOT/group/cid/'status.json'
            if f.exists() and json.loads(f.read_text()).get('completed'):passed=True
        if not passed:fail.append(cid)
    tasks=[[cid] for cid in fail]+[['UNI_13fda645b1','channel','0','4.32','UNIFORM_S1_POSITION_U4p32'],['UNI_b4c5c52bac','channel','2','3.20','UNIFORM_S3_POSITION_U3p20']]
    status=[]
    for args in tasks:
        print('TASK',args,flush=True)
        out=subprocess.run([sys.executable,'-X','utf8',str(Path(__file__).resolve()),*args],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        status.append(dict(args=args,returncode=out.returncode));(ROOT/'FINISH_QUEUE_STATUS.json').write_text(json.dumps(status,indent=2))
