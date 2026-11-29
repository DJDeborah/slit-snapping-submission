"""Copy separately playable raw recordings into this revision; verify exact bytes.
No cropping, annotation, retiming, transcoding, source moves, or source deletion.
"""
from pathlib import Path
import csv,json,hashlib,shutil,subprocess,sys,concurrent.futures

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Raw_Videos'
ARCHIVE=Path('F:/CodexOutputs/Sequential_Snapping_Submission_20261025/08_Videos/Raw_Experiments')
S3=Path('F:/CodexOutputs/日常小问题/Slit_Submission_Completed_20261118/Audit/Movie_S3_manifest.json')
FFBIN=Path('F:/Program Files/ffmpeg-8.0.1-essentials_build/bin')
sys.stdout.reconfigure(encoding='utf-8')

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

archive_manifest=json.loads((ARCHIVE/'ARCHIVE_FILE_MANIFEST.json').read_text(encoding='utf-8-sig'))
classes={str(x['source']).replace('\\','/').split('/')[-1].replace('.mp4',''):x for x in json.loads(S3.read_text(encoding='utf-8-sig'))}
plan=[]
for x in archive_manifest['files']:
 p=Path(x['archive_path'])
 if p.suffix.lower()!='.mp4':continue
 kind,case=p.parts[1:3]
 identity=case
 if kind=='N2':
  group='Figure3_AsymmetricBoundary';figure='Figure 3 a-h';filename=case+'_raw.mp4'
 elif kind=='N4' and case.replace('4slit_','') in classes:
  rec=classes[case.replace('4slit_','')]
  assert rec['sha256']==x['sha256'],case
  group='Figure5_SixAssemblies';figure='Figure 5 / Movie S3';identity='Class '+rec['class']+' / native '+case.replace('4slit_','')
  filename='Class_'+rec['class']+'_native_'+case.replace('4slit_','')+'_raw.mp4'
 else:
  group='Additional_Archive/'+kind;figure='Archived '+kind+' experimental recording';filename=case+'_raw.mp4'
 plan.append({'source':str(ARCHIVE/p),'original_source':x['original_source'],'relative_file':group+'/'+filename,'identity':identity,'figure':figure,'expected_sha256':x['sha256'],'expected_bytes':x['bytes']})

for x in json.loads((ROOT/'Data/Summary.json').read_text(encoding='utf-8-sig')):
 sample=int(x['sample'])
 plan.append({'source':x['source_video'],'original_source':x['source_video'],'relative_file':f'Figure4_FiveSpecimens/Sample{sample}_raw.mp4','identity':f'Specimen {sample}; test {x["test_number"]}; sequence {x["sequence"]}','figure':f'Figure 4 h{sample}, i{sample}, j{sample}','expected_sha256':None,'expected_bytes':None})

assert len(plan)==35
assert len({x['relative_file'] for x in plan})==35
for x in plan:
 src=Path(x['source'])
 if not src.is_file():raise FileNotFoundError(src)
 if x['expected_bytes'] is not None:assert src.stat().st_size==x['expected_bytes'],str(src)
# Only task-local writes occur below; existing originals remain at their paths.
OUT.mkdir(exist_ok=True)
logs=ROOT/'_tmp/raw_video_qa';logs.mkdir(exist_ok=True)
rows=[]
for i,x in enumerate(sorted(plan,key=lambda r:r['relative_file']),1):
 src=Path(x['source']);dst=OUT/x['relative_file']
 assert dst.resolve().is_relative_to(OUT.resolve())
 src_hash=sha(src)
 if x['expected_sha256']:assert src_hash==x['expected_sha256'],f'Archived source checksum mismatch: {src}'
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():
  assert sha(dst)==src_hash,f'Existing destination differs; kept intact: {dst}'
 else:shutil.copy2(src,dst)
 dst_hash=sha(dst);assert src_hash==dst_hash
 p=subprocess.run([str(FFBIN/'ffprobe.exe'),'-v','error','-show_entries','format=duration,size:stream=index,codec_type,codec_name,width,height,avg_frame_rate,nb_frames','-of','json',str(dst)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30,creationflags=0x08000000)
 if p.returncode:raise RuntimeError(p.stderr)
 media=json.loads(p.stdout);video=next(s for s in media['streams'] if s['codec_type']=='video')
 row={**x,'bytes':dst.stat().st_size,'sha256':dst_hash,'copy_verified':True,'width':video['width'],'height':video['height'],'fps':video['avg_frame_rate'],'frames':video.get('nb_frames',''),'duration_s':float(media['format']['duration']),'audio_streams':sum(s['codec_type']=='audio' for s in media['streams'])}
 rows.append(row)
 print(f'COPIED AND HASH VERIFIED {i}/35 {x["relative_file"]}',flush=True)

def decode(row):
 dst=OUT/row['relative_file'];log=logs/(dst.stem+'_decode.log')
 with log.open('w',encoding='utf-8') as f:
  p=subprocess.run([str(FFBIN/'ffmpeg.exe'),'-nostdin','-v','error','-xerror','-threads','2','-i',str(dst),'-map','0:v:0','-f','null','-'],stdout=f,stderr=f,timeout=150,creationflags=0x08000000)
 if p.returncode:raise RuntimeError('Full decode failed: '+str(dst)+'; see '+str(log))
 return row['relative_file']

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for i,name in enumerate(pool.map(decode,rows),1):
  rows[i-1]['full_video_decode_verified']=True
  print(f'DECODE VERIFIED {i}/35 {name}',flush=True)

meta=OUT/'Metadata';meta.mkdir(exist_ok=True)
shutil.copy2(ARCHIVE/'ARCHIVE_FILE_MANIFEST.json',meta/'original_archive_manifest.json')
shutil.copy2(S3,meta/'Movie_S3_class_mapping.json')
shutil.copy2(ROOT/'Data/Summary.json',meta/'Figure4_specimen_mapping.json')
(OUT/'raw_video_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
columns=['relative_file','identity','figure','bytes','duration_s','width','height','fps','frames','audio_streams','sha256','copy_verified','full_video_decode_verified','source','original_source']
with (OUT/'raw_video_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=columns,extrasaction='ignore');w.writeheader();w.writerows(rows)
counts={}
for row in rows:
 group=row['relative_file'].rsplit('/',1)[0];counts[group]=counts.get(group,0)+1
report={'file_count':len(rows),'total_bytes':sum(x['bytes'] for x in rows),'groups':counts,'all_copies_sha256_identical':all(x['copy_verified'] for x in rows),'all_video_streams_fully_decoded':all(x['full_video_decode_verified'] for x in rows),'processing':'byte-identical copy; no transcoding, cropping, annotation, retiming or audio removal','scope':'Raw acquisition files, not the assembled supplementary movie sets; archived N3/N4 records are not additional specimens in the Figure 4 cohort.'}
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'README_CN.txt').write_text('''单独原始视频文件

Figure4_FiveSpecimens：Sample1_raw.mp4 至 Sample5_raw.mp4，对应本次 Figure 4 的五个硅胶样品。原始相机方向、画幅、帧率、时序和音轨（若有）均保留。
Figure3_AsymmetricBoundary：RR/RL × TrBc/TcBr 的四个原片。TrBc 表示上矩形端、下横梁端，TcBr 表示端部互换。
Figure5_SixAssemblies：A=11、B=17、C=8、D=5、E=2、F=14，依据已有 Movie S3 登记表；六段均为各自独立的原始记录。
Additional_Archive/N3：八段三缝实验历史原片。
Additional_Archive/N4：另外十二段四缝实验历史原片；与 Figure5_SixAssemblies 合计为十八段四缝记录。它们不是 Figure 4 五样品的新重复实验。

本次只做逐字节复制，没有裁剪、加字、拼接、变速或转码，也没有删除原路径文件。全部 35 段已核对复制前后 SHA-256，并完整解码视频流。raw_video_manifest.csv/json 保存源路径、样品对应、时长、分辨率、帧率和哈希；Metadata 保留原登记表。
这些是 raw acquisition files，不等于重新剪辑完成的 Movies S1/S2/S4，也不包含伪装为实验的有限元动画。
''',encoding='utf-8-sig')
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
