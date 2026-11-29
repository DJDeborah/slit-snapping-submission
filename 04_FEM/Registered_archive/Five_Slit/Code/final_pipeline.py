"""Rebuild the frozen analysis, full manuscripts, evidence register and renders."""
from pathlib import Path
import subprocess,sys,json,datetime,argparse
OUT=Path(__file__).resolve().parents[1];CODE=OUT/'Code'
SCI=r'E:\anaconda\python.exe'
DOC=r'C:\Users\Dell\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
stages=[('analysis',SCI,'analyze_campaign.py'),('figures',SCI,'make_figures.py'),
 ('documents',DOC,'build_manuscripts.py'),('evidence',DOC,'finalize_evidence.py'),
 ('render',DOC,'render_manuscripts.py')]
parser=argparse.ArgumentParser();parser.add_argument('--start',choices=[x[0] for x in stages],default='analysis')
args=parser.parse_args();first=[x[0] for x in stages].index(args.start)
record={}
for name,runtime,script in stages[first:]:
 record[name]=dict(state='running',started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 (OUT/'QA/final_pipeline_status.json').write_text(json.dumps(record,indent=2))
 print('START '+name,flush=True)
 result=subprocess.run([runtime,'-X','utf8',str(CODE/script)])
 record[name]['state']='completed' if result.returncode==0 else 'failed'
 (OUT/'QA/final_pipeline_status.json').write_text(json.dumps(record,indent=2))
 if result.returncode:raise SystemExit(result.returncode)
 print('DONE '+name,flush=True)
