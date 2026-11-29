from pathlib import Path
import json,hashlib,csv,re
from PIL import Image
from html.parser import HTMLParser
from urllib.parse import unquote,urlparse

root=Path(__file__).resolve().parent
def read(p):return json.loads((root/p).read_text(encoding='utf-8-sig'))
cs=read('ALL_50_CASE_RESULTS.json');errors=[];images=set();events=0
for c in cs:
 for key in ['case_id','cohort','source_video','n_slits','status','opening_sequence','snap_sequence','events','evidence_files','limitations']:
  if key not in c:errors.append(c['case_id']+' missing '+key)
 for e in c['events']:
  events+=1
  lo=e.get('frame_lo');hi=e.get('frame_hi')
  if lo is not None and (hi is None or lo<0 or hi<lo):errors.append(c['case_id']+' bad frame range')
  if e.get('time_lo_s') is not None and e.get('time_hi_s') is not None and e['time_hi_s']<e['time_lo_s']:errors.append(c['case_id']+' bad time range')
  for s in e.get('slits',[]):
   sid=int(str(s).replace('S',''))
   if not 1<=sid<=c['n_slits']:errors.append(c['case_id']+' invalid slit '+str(s))
  p=e.get('evidence_file')
  if p:images.add(p)
 for p in c['evidence_files']:
  if isinstance(p,str) and p.lower().endswith(('.png','.jpg','.jpeg')):images.add(p)
for p in images:
 path=Path(p);path=path if path.is_absolute() else root/path
 if not path.is_file():errors.append('missing image '+str(p));continue
 try:
  with Image.open(path) as im:im.verify()
 except Exception as exc:errors.append('corrupt image '+str(p)+': '+str(exc))
evidence=[]
for ident,p,role in [('REG','Sources/COHORT_REGISTRY_50.csv','experiment'),('CONTRACT','ANALYSIS_CONTRACT.json','theory'),('N3','N3/CASE_RESULTS.json','experiment'),('N4','N4/CASE_RESULTS.json','experiment'),('HIST','Historical/CASE_RESULTS.json','experiment'),('FEM4','FEM_N4/N4_NATIVE_LIP_HISTORY.csv','numerical-verification'),('REG4','N4/INITIAL_GEOMETRY_REGISTRATION.json','numerical-verification'),('ENERGY4','FEM_N4/N4_ARCHIVE_ENERGY_AUDIT.json','numerical-verification'),('COVER','COVERAGE_QA.json','experiment'),('ALL','ALL_50_CASE_RESULTS.json','experiment'),('FIG3','N3/N3_SEQUENCE_SUMMARY.png','experiment'),('FIG4','N4_OBSERVED_SEQUENCES.png','experiment'),('FIGH','Historical/HISTORICAL_SEQUENCE_SUMMARY.png','experiment'),('FIGEV','Historical/EXP_RR_TrBc_event_bracket.png','experiment'),('FIGN','FEM_N4/N4_NATIVE_MOUTH_PATHS.png','numerical-verification')]:
 evidence.append(dict(id=ident,path=p,role=role,sha256=hashlib.sha256((root/p).read_bytes()).hexdigest()))
claims=[dict(id='coverage',status='supported',evidence_ids=['REG','COVER','ALL'],qualification='50 unique recovered recordings; coverage is not independent validation.'),dict(id='n3-order',status='supported',evidence_ids=['N3'],qualification='Major/minor and initial unresolved S2/S3 retained; no microscopic onset claim.'),dict(id='n4-rapid-pairs',status='supported',evidence_ids=['N4'],qualification='Two resolved paired dynamic events; no within-group ordering or experimental tangent certificate.'),dict(id='history-partial',status='supported',evidence_ids=['HIST'],qualification='Unknown architecture, interruption, pre-open left censoring and missing synchronized force retained.'),dict(id='model-limit',status='supported',evidence_ids=['N3','FEM4','REG4'],qualification='Initial registered calibrated model results and source-only dynamic paths are not full-sequence experimental validation.'),dict(id='analytical-workflow',status='proposed',evidence_ids=['CONTRACT'],qualification='Conditional constrained energy framework; not a newly computed 50-case analytical prediction.')]
figures=[dict(id='n3-sequences',evidence_ids=['FIG3','N3']),dict(id='n4-sequences',evidence_ids=['FIG4','N4']),dict(id='history-sequences',evidence_ids=['FIGH','HIST']),dict(id='rr-transfer',evidence_ids=['FIGEV','HIST']),dict(id='n4-source-paths',evidence_ids=['FIGN','FEM4','REG4','ENERGY4'])]
manifest=dict(evidence=evidence,claims=claims,figures=figures,required_assets=[c['id'] for c in claims]+[f['id'] for f in figures],external_primary_sources=[dict(title='Abaqus Eigenvalue Buckling Prediction',url='https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-eigenbuckling.htm',scope='Fixed contact state and nonlinear path limitations'),dict(title='Transient Amplification of Broken Symmetry in Elastic Snap-Through, PRL 132,267201 (2024)',url='https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.132.267201',scope='Loading rate can affect transient snap symmetry')])
(root/'RESEARCH_EVIDENCE_MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
texts=['[claim:'+c['id']+'] '+c['qualification'] for c in claims]+['[figure:'+f['id']+'] '+str(f['evidence_ids']) for f in figures]
(root/'MANUSCRIPT_AUDIT_COPY.txt').write_text('\n\n'.join(texts),encoding='utf-8')
qa=dict(pass_=not errors,formal_cases=len(cs),events=events,evidence_image_files=len(images),image_integrity_checked=True,errors=errors)
(root/'DELIVERY_CONTENT_QA.json').write_text(json.dumps(qa,indent=2),encoding='utf-8');print(json.dumps(qa))
if errors:raise SystemExit(2)
