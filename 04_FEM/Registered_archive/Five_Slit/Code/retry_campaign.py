"""Sequential retries of memory failures only; preserve original attempts."""
from pathlib import Path
import subprocess,json,time,datetime,shutil
OUT=Path(__file__).resolve().parents[1]
ABAQUS=r'D:\Program Files\Dassault Systemes\SIMULIA\Commands\abaqus.bat'
def save(p,x):
 q=p.with_suffix('.tmp');q.write_text(json.dumps(x,indent=2));q.replace(p)
def main():
 original=json.loads((OUT/'campaign_manifest.json').read_text())
 order=['ends6_P10','middle6_P10','ends6_fine','middle6_fine','span8','span12','dir_RRLRL','dir_RLRRL','staggered6','grouped6_P10']
 manifest={};status={}
 startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
 for name in order:
  old=original[name];job=old['job']+'_R2';folder=Path(old['folder']).parent/job
  folder.mkdir(exist_ok=True)
  if (folder/'launcher.log').exists():raise RuntimeError('Existing retry '+job)
  shutil.copyfile(Path(old['folder'])/(old['job']+'.inp'),folder/(job+'.inp'))
  shutil.copyfile(Path(old['folder'])/'registration.json',folder/'registration.json')
  entry=dict(old);entry.update(folder=str(folder),job=job,retry_reason='Earlier attempt failed to allocate memory; unchanged input, one native solver at a time.')
  manifest[name]=entry;save(OUT/'retry_manifest.json',manifest)
  with (folder/'launcher.log').open('w') as f:
   p=subprocess.Popen([ABAQUS,'job='+job,'cpus=1','memory=300mb','interactive'],cwd=str(folder),stdout=f,stderr=subprocess.STDOUT,startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
   started=time.time();status[name]=dict(state='running',pid=p.pid,folder=str(folder),job=job,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
   while True:
    sta=folder/(job+'.sta');txt=sta.read_text(errors='replace') if sta.exists() else ''
    elapsed=time.time()-started;status[name].update(elapsed_s=round(elapsed,1),last_sta_line=txt.splitlines()[-1] if txt else '')
    if elapsed>720 and p.poll() is None and not status[name].get('terminate_requested'):
     r=subprocess.run([ABAQUS,'job='+job,'terminate'],cwd=str(folder),capture_output=True,startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW)
     status[name].update(terminate_requested=True,stop_reason='12-minute numerical attempt limit; retained partial states are not final outputs.')
    if p.poll() is not None:
     status[name].update(state='completed' if 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in txt else 'failed_or_incomplete',exit_code=p.returncode)
     save(OUT/'retry_status.json',status);break
    save(OUT/'retry_status.json',status);time.sleep(5)
  print(name,status[name]['state'],round(elapsed),flush=True)
 print('Sequential retry queue closed',flush=True)
if __name__=='__main__':main()
