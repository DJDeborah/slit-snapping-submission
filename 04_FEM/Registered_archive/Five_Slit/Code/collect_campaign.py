"""Cache actual ODB fields after solver closure; no extraction from active files."""
from pathlib import Path
import json,time,subprocess,hashlib,sys,argparse
OUT=Path(__file__).resolve().parents[1];BASE=OUT.parent/'Controlled_Multislit_Spacing_20261020'
ABAQUS=r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat'
def main(watch=False,only=None):
 done={}
 while True:
  states={}
  for fn in ['campaign_status.json','retry_status.json']:
   p=OUT/fn
   if p.exists():
    for n,v in json.loads(p.read_text()).items():
     # Prefer retries for original memory failures.
     states[n]=v
  for name,v in states.items():
   if only and name not in only:continue
   if v['state']=='running':continue
   folder=Path(v['folder']);odb=folder/(v['job']+'.odb');sta=odb.with_suffix('.sta')
   if not odb.exists() or not sta.exists():continue
   txt=sta.read_text(errors='replace')
   if not any(c.isdigit() for c in txt):continue
   target=OUT/('NativeData' if v['state']=='completed' else 'NativePartial')/name
   key=str(odb);st=odb.stat();signature=(st.st_size,st.st_mtime_ns)
   if done.get(key)==signature:continue
   sha=hashlib.sha256(odb.read_bytes()).hexdigest();cache=target/'source.json'
   if cache.exists() and json.loads(cache.read_text())['sha256']==sha:
    done[key]=signature;continue
   si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
   result=subprocess.run([ABAQUS,'python',str(BASE/'Code'/'extract_native_odb.py'),str(odb),str(target)],
     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW)
   if result.returncode==0 and (target/'fields.npz').exists():
    cache.write_text(json.dumps(dict(odb=key,sha256=sha,solver_state=v['state']),indent=2))
    done[key]=signature
   print(name,result.returncode,result.stdout[-250:],flush=True)
  if not watch:break
  retry=OUT/'retry_status.json'
  if retry.exists():
   r=json.loads(retry.read_text())
   if len(r)==10 and all(v['state']!='running' for v in r.values()):break
  time.sleep(10)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--watch',action='store_true');p.add_argument('--only',nargs='*')
 args=p.parse_args();main(args.watch,args.only)
