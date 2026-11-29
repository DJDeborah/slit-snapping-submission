"""Finite local batch queue; all attempts and timeout stops remain in the record."""
from pathlib import Path
import subprocess,time,json,datetime,re
OUT=Path(__file__).resolve().parents[1]
ABAQUS=r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat'
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def startup():
 s=subprocess.STARTUPINFO();s.dwFlags|=subprocess.STARTF_USESHOWWINDOW;s.wShowWindow=0;return s
def dump(x):
 p=OUT/'campaign_status.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,indent=2));tmp.replace(p)
def main():
 manifest=json.loads((OUT/'campaign_manifest.json').read_text());queue=list(manifest);running={};status={};start=time.time()
 while queue or running:
  while queue and len(running)<4:
   name=queue.pop(0);m=manifest[name];folder=Path(m['folder']);log=folder/'launcher.log'
   if log.exists():raise RuntimeError('Refusing to overwrite '+str(log))
   f=log.open('w');p=subprocess.Popen([ABAQUS,'job='+m['job'],'cpus=1','memory=500mb','interactive'],cwd=str(folder),stdout=f,stderr=subprocess.STDOUT,startupinfo=startup(),creationflags=subprocess.CREATE_NO_WINDOW)
   running[name]=(p,f,time.time());status[name]=dict(state='running',pid=p.pid,started_utc=utc(),job=m['job'],folder=str(folder));dump(status)
  for name,(p,f,started) in list(running.items()):
   m=manifest[name];folder=Path(m['folder']);sta=folder/(m['job']+'.sta');text=sta.read_text(errors='replace') if sta.exists() else ''
   elapsed=time.time()-started;status[name].update(elapsed_s=round(elapsed,1),last_sta_line=text.splitlines()[-1] if text else '')
   if elapsed>1500 and p.poll() is None and not status[name].get('terminate_requested'):
    t=subprocess.run([ABAQUS,'job='+m['job'],'terminate'],cwd=str(folder),capture_output=True,text=True,startupinfo=startup(),creationflags=subprocess.CREATE_NO_WINDOW)
    status[name].update(terminate_requested=True,stop_reason='Bounded25minute per-case numerical attempt; retain reached states, not counted as complete.',terminate_output=t.stdout[-500:])
   if p.poll() is not None:
    f.close();success='THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in text
    status[name].update(state='completed' if success else ('stopped_incomplete' if status[name].get('terminate_requested') else 'failed_or_incomplete'),exit_code=p.returncode,finished_utc=utc())
    del running[name];print(name,status[name]['state'],'wall',round(elapsed),flush=True)
  dump(status)
  if running:time.sleep(5)
 print('All12 native attempts closed; elapsed seconds',round(time.time()-start),flush=True)
if __name__=='__main__':main()
