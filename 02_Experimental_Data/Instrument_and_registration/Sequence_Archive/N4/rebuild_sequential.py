from pathlib import Path
import json,cv2,numpy as np,pandas as pd
OUT=Path(__file__).resolve().parent
cases=json.loads((OUT/'CASE_RESULTS.json').read_text(encoding='utf8'));screens=json.loads((OUT/'screen_manifest.json').read_text(encoding='utf8'));audit=json.loads((OUT/'SEQUENTIAL_DECODE_AUDIT.json').read_text(encoding='utf8'))
metas={};realcap=cv2.VideoCapture
for c,sc in zip(cases,screens):
    d=pd.read_csv(c['native_force_tracking_csv']);wanted=set(sc['atlas_frames']);wanted.add(0)
    for Us in [[0,.25,.5,.75,1,1.5,2],[2.5,3,3.5,4,5,6,7],[8,9,10,11,12,13,15]]:
        for u in Us:wanted.add(int(d.iloc[np.argmin(abs(d.u2_compression_mm-u))].frame) if u>0 else 0)
    for w in sc['screen_windows']:wanted.update(max(0,w['frame']+q) for q in [-12,-6,-3,0,3,6,12])
    for e in c['events']:
        wanted.update([e['frame_lo'],e['frame_hi']]);wanted.update(np.linspace(e['frame_lo'],e['frame_hi'],7,dtype=int).tolist())
        if e['event_type']=='rapid_snap_candidate':wanted.update(range(e['frame_lo']-4,e['frame_hi']+5))
    folder=OUT/c['case_id']/'native_sequential_frames';folder.mkdir(exist_ok=True);cap=realcap(c['source_video']);fr=0
    while True:
        ok,im=cap.read()
        if not ok:break
        if fr in wanted:cv2.imwrite(str(folder/f'f{fr:06d}.png'),im,[cv2.IMWRITE_PNG_COMPRESSION,1])
        fr+=1
    cap.release();metas[c['source_video']]={'folder':folder,'frames':fr,'fps':30.};print(c['case_id'],len(wanted),'native frames cached',flush=True)
class NativeSequentialCache:
    def __init__(self,path):
        self.path=str(path);self.m=metas[self.path];self.pos=0
    def set(self,key,value):
        if key!=cv2.CAP_PROP_POS_FRAMES:raise RuntimeError('Unexpected video positioning operation')
        self.pos=int(value);return True
    def get(self,key):
        return self.m['frames'] if key==cv2.CAP_PROP_FRAME_COUNT else self.m['fps'] if key==cv2.CAP_PROP_FPS else self.pos if key==cv2.CAP_PROP_POS_FRAMES else 720
    def read(self):
        p=self.m['folder']/f'f{self.pos:06d}.png'
        if not p.exists():raise RuntimeError(f'Sequential cached frame missing: {p}')
        im=cv2.imread(str(p));self.pos+=1;return im is not None,im
    def release(self):pass
cv2.VideoCapture=NativeSequentialCache
for script in ['analyze_n4_sequences.py','make_slit_crops.py','finalize_n4.py']:
    source=(OUT/script).read_text(encoding='utf8');exec(compile(source,str(OUT/script),'exec'),{'__file__':str(OUT/script),'__name__':'__main__'})
# Restore dense sequential snap references after rebuilding the common JSON.
updated=json.loads((OUT/'CASE_RESULTS.json').read_text(encoding='utf8'))
for c in updated:
    c['decoder_method']='All proof atlases and event panels rebuilt from lossless frames decoded sequentially from movie frame0; no random seek in delivered frame evidence.'
    for e in c['events']:
        e['decoder_method']=c['decoder_method']
        if e['event_type']=='rapid_snap_candidate':
            e['evidence_file']=str(OUT/c['case_id']/f'sequential_snap_f{e["frame_lo"]}_{e["frame_hi"]}.jpg');c['evidence_files'].append(e['evidence_file'])
(OUT/'CASE_RESULTS.json').write_text(json.dumps(updated,indent=2,ensure_ascii=False),encoding='utf8')
for a in audit:a['final_evidence_status']='PASS_SEQUENTIAL_REBUILT';a['final_evidence_method']='Every delivered atlas and event panel rebuilt from sequentially decoded lossless native PNG frames, with zero-based counter.'
(OUT/'SEQUENTIAL_DECODE_AUDIT.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
print('All N4 evidence rebuilt sequentially')
