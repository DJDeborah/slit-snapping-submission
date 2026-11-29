"""Adopt the current task-owned solver; stagger at most two small native jobs."""
from pathlib import Path
import subprocess,json,time,datetime,shutil,psutil
OUT=Path(__file__).resolve().parents[1]
ABAQUS=r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat'
def save(name,x):
 p=OUT/name;q=p.with_suffix('.tmp');q.write_text(json.dumps(x,indent=2));q.replace(p)
def main():
 originals=json.loads((OUT/'campaign_manifest.json').read_text())
 manifest=json.loads((OUT/'retry_manifest.json').read_text())
 status=json.loads((OUT/'retry_status.json').read_text())
 order=['span8','span12','dir_RRLRL','dir_RLRRL','ends6_fine','middle6_fine','staggered6','grouped6_P10']
 queue=[n for n in order if n not in status];running={}
 for n,v in status.items():
  if v['state']=='running':
   running[n]=dict(pid=v['pid'],started=time.time()-v['elapsed_s'],file=None,process=None)
 startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
 last_launch=0
 while queue or running:
  # No simultaneous preprocessors. Allocation failures remain recorded.
  preprocessing=any(not (Path(status[n]['folder'])/(status[n]['job']+'.sta')).exists() for n in running)
  if queue and len(running)<2 and not preprocessing and time.time()-last_launch>25 and (not running or psutil.virtual_memory().available>650*1024**2):
   name=queue.pop(0);old=originals[name];job=old['job']+'_R2';folder=Path(old['folder']).parent/job;folder.mkdir(exist_ok=True)
   if (folder/'launcher.log').exists():raise RuntimeError('Existing attempt '+job)
   shutil.copyfile(Path(old['folder'])/(old['job']+'.inp'),folder/(job+'.inp'))
   shutil.copyfile(Path(old['folder'])/'registration.json',folder/'registration.json')
   manifest[name]=dict(old,job=job,folder=str(folder),retry_reason='Unchanged input after memory failure; staggered preprocessing, maximum2 solvers,300MB per solver.')
   save('retry_manifest.json',manifest)
   f=(folder/'launcher.log').open('w')
   p=subprocess.Popen([ABAQUS,'job='+job,'cpus=1','memory=300mb','interactive'],cwd=str(folder),stdout=f,stderr=subprocess.STDOUT,startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
   last_launch=time.time();running[name]=dict(pid=p.pid,started=last_launch,file=f,process=p)
   status[name]=dict(state='running',pid=p.pid,folder=str(folder),job=job,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
  for name,run in list(running.items()):
   v=status[name];folder=Path(v['folder']);sta=folder/(v['job']+'.sta');txt=sta.read_text(errors='replace') if sta.exists() else ''
   elapsed=time.time()-run['started'];v.update(elapsed_s=round(elapsed,1),last_sta_line=txt.splitlines()[-1] if txt else '')
   live=run['process'].poll() is None if run['process'] is not None else psutil.pid_exists(run['pid'])
   limit=900 if name in ['middle6_fine','staggered6'] else 720
   v['attempt_limit_s']=limit
   if elapsed>limit and live and not v.get('terminate_requested'):
    subprocess.run([ABAQUS,'job='+v['job'],'terminate'],cwd=str(folder),capture_output=True,startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
    v.update(terminate_requested=True,stop_reason='%g-minute numerical attempt limit; retained partial states are not final outputs.'%(limit/60))
   if not live:
    if run['file']:run['file'].close()
    v.update(state='completed' if 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in txt else 'failed_or_incomplete')
    del running[name];print(name,v['state'],round(elapsed),flush=True)
  save('retry_status.json',status)
  if running or queue:time.sleep(5)
 print('All attempts closed',flush=True)
if __name__=='__main__':main()
