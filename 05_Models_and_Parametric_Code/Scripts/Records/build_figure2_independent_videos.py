"""Replay the exact Figure 2 selected ROM states, with nodal/mouth labels."""
from pathlib import Path
import importlib.util, json, shutil, hashlib, csv, subprocess, zipfile, html, sys
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import cv2

cv2.setNumThreads(1)
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Figure2_TwoSlits_ClampedClamped_Videos'
SRC=Path(r'F:\CodexOutputs\日常小问题\Slit_Submission_Completed_20261118\Sources\Fig2')
PREVIOUS=ROOT/'Annotated_Individual_Videos'
FF=r'F:\Program Files\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe'
FP=str(Path(FF).with_name('ffprobe.exe'))
W,H,FPS=900,1100,24
INK='#243746'; COLORS=['#007d88','#ad3565']; FONTS={}

def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def text(d,xy,s,size=24,color=INK,bold=False,anchor=None):
    key=(size,bold)
    if key not in FONTS:FONTS[key]=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf',size)
    d.text(xy,s,font=FONTS[key],fill=color,anchor=anchor)

def check_video(p,expected):
    v=json.loads(subprocess.check_output([FP,'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,width,height,avg_frame_rate','-of','json',str(p)],text=True))['streams'][0]
    assert int(v['nb_frames'])==expected,(p,v,expected)
    r=subprocess.run([FF,'-hide_banner','-v','error','-i',str(p),'-f','null','NUL'],capture_output=True,text=True)
    assert r.returncode==0 and not r.stderr.strip(),r.stderr
    return dict(status='PASS',fully_decoded=True,stream=v,sha256=sha(p))

def build_rom(case,helper):
    arch=case[:2]
    frame_data=pd.read_csv(SRC/'selected_paths_prepared.csv')
    records=frame_data[frame_data['case']==case].sort_values('path_index').to_dict('records')
    m=helper.load_model(case,SRC)
    events=read(SRC/(case+'__arc__fresh.json'))['events']
    labels={'release_1':'E1' if arch=='RR' else 'E2','lambda':'F','release_2':'E3'}
    sections=[]; checks=[]; role_labels=[]
    for r in records:
        q=np.fromstring(r['q'],sep=';')[:m.N]
        check=helper.verify_state(m,q,r['U'],[r['x1'],r['x2']])
        assert check['closure_error_mm']<1e-6 and check['mouth_observer_error_mm']<1e-7,check
        assert check['max_centreline_end_error_mm']<1e-6,check
        checks.append(check)
        sections.append(helper.section_data(m,q,n=45))
        event=''
        if r['sample_role'] in ['event_before','event_after']:
            matches=[e for e in events if e['event'] in labels and abs(e['before']['U']-r['U'])<1e-8]
            if matches:event=labels[matches[0]['event']]+' | '+('before' if r['sample_role']=='event_before' else 'after')
        role_labels.append(event)
    shift=m.ref['B']*m.S
    all_points=np.vstack([p-shift for s in sections for p in s['ribbons'] if len(p)])
    lo,hi=all_points.min(axis=0),all_points.max(axis=0)
    scale=min(560/(hi[0]-lo[0]+12),690/(hi[1]-lo[1]+8))
    centre=(lo+hi)/2
    def xy(a):return ((np.asarray(a)-shift-centre)*[scale,-scale]+[450,555])
    ref=helper.section_data(m,np.zeros(m.N),n=45)
    schedule=[]
    for i in range(len(records)):
        count=24 if role_labels[i] else 3
        if i in [0,len(records)-1]:count=24
        schedule += [i]*count
    dest=OUT/f'Figure2_{arch}_Selected_Path_Annotated.mp4'
    proc=subprocess.Popen([FF,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
    mapping=[]; last=-1; snapshots=[]
    key_states={0,len(records)//2,len(records)-1}|{i for i,e in enumerate(role_labels) if e}
    try:
        for frame,i in enumerate(schedule):
            r=records[i]; s=sections[i]
            if i!=last:
                im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
                text(d,(30,22),f'Figure 2 | {arch} | two slits | clamped-clamped',32,bold=True)
                text(d,(30,70),'Analytical selected path | T8 / B8',26)
                text(d,(30,114),f"Grip shortening U = {r['U']:.5f} mm",26,bold=True)
                if role_labels[i]:text(d,(870,114),role_labels[i],26,color='#986d06',bold=True,anchor='ra')
                d.line((30,157,870,157),fill='#d8dee3',width=2)
                for p in ref['ribbons']:
                    if len(p)>2:d.line([tuple(x) for x in xy(np.vstack([p,p[0]]))],fill='#dce1e5',width=2)
                for p in s['ribbons']:
                    if len(p)>2:d.polygon([tuple(x) for x in xy(p)],fill='#e3ecf0',outline='#3b5666',width=2)
                for p in s['centrelines']:d.line([tuple(x) for x in xy(p)],fill='#7c929e',width=1)
                for j,arm in enumerate(s['arms']):d.line([tuple(x) for x in xy(arm)],fill=COLORS[j//2],width=3)
                # Actual carrier/clamp nodes retain the names used in Figure 2a.
                for name,label in [('B','B'),('M0_1','M0'),('M1_1','M1'),('M2_1','M2'),('T','T')]:
                    x,y=xy(s['nodes'][name]);d.ellipse((x-5,y-5,x+5,y+5),fill='#315b7b',outline='white',width=1)
                    if name in ['B','T']:d.line((x-20,y,x+20,y),fill=INK,width=3)
                    text(d,(x-32,y),label,23,color='#315b7b',bold=True,anchor='rm')
                for slit,pts in enumerate(s['mouths']):
                    q=xy(pts); mx,my=q.mean(axis=0); col=COLORS[slit]
                    for x,y in q:d.rectangle((x-4,y-4,x+4,y+4),fill=col,outline='white',width=1)
                    d.ellipse((mx-8,my-8,mx+8,my+8),outline=col,width=2)
                    lx=68 if slit==0 else 832
                    d.line((mx,my,lx,my),fill=col,width=2)
                    d.rounded_rectangle((lx-32,my-22,lx+32,my+22),radius=7,fill='white',outline=col,width=2)
                    text(d,(lx,my),'S'+str(slit+1),26,color=col,bold=True,anchor='mm')
                text(d,(30,949),f"x1 = {r['x1']:+.3f} mm    x2 = {r['x2']:+.3f} mm",25,bold=True)
                text(d,(30,986),'Squares: mouth endpoints. Rings: mean mouths. Blue dots: nodes.',22)
                text(d,(30,1020),'S1 = lower slit; S2 = upper slit. Saved equilibria; no interpolated jumps.',21)
                text(d,(30,1054),'Playback follows saved states and holds event endpoints; it is not physical time.',20)
                encoded=im.tobytes(); last=i
                if i in key_states:
                    name=f'{arch}_state_{i:03d}.png';im.save(OUT/'QA'/name)
                    snapshots.append(dict(file=name,state_index=i,U=r['U'],event=role_labels[i]))
            proc.stdin.write(encoded)
            mapping.append(dict(output_frame=frame,source_path_index=int(r['path_index']),source_point_id=r['point_id'],U_mm=r['U'],source_role=r['sample_role'],event=role_labels[i],source_chart=r['chart'],x1_mm=r['x1'],x2_mm=r['x2']))
        proc.stdin.close();assert proc.wait()==0
    finally:
        if proc.poll() is None:proc.terminate()
    qa=check_video(dest,len(schedule))
    for percent,name in [(0,'first'),(.5,'middle'),(1,'last')]:
        cap=cv2.VideoCapture(str(dest));cap.set(cv2.CAP_PROP_POS_FRAMES,min(len(schedule)-1,round((len(schedule)-1)*percent)));ok,b=cap.read();cap.release();assert ok
        Image.fromarray(cv2.cvtColor(b,cv2.COLOR_BGR2RGB)).save(OUT/'QA'/f'{arch}_{name}_encoded.jpg',quality=95)
    dump(OUT/'Metadata'/f'{arch}_frame_mapping.json',mapping)
    dump(OUT/'Metadata'/f'{arch}_geometry_checks.json',checks)
    result=dict(case=case,type='Figure2 analytical selected-path replay',video=dest.name,frames=len(schedule),fps=FPS,duration_s=len(schedule)/FPS,saved_states=len(records),figure2_source=str(SRC/'selected_paths_prepared.csv'),marker_definition='Squares are the two material mouth endpoints per slit; ring is their arithmetic mean, not a material node. M0/M1/M2,B,T follow archived carrier/clamp nodes.',node_mapping={'M0':'M0_1','M1':'M1_1','M2':'M2_1','lower_mouth_endpoints':['R1','R2'],'upper_mouth_endpoints':['R3','R4']},source_sha256={f:sha(SRC/f) for f in ['selected_paths_prepared.csv',case+'_model.json',case+'__arc__fresh.json','width_sections.py']},geometry_max_closure_mm=max(c['closure_error_mm'] for c in checks),geometry_max_mouth_error_mm=max(c['mouth_observer_error_mm'] for c in checks),snapshots=snapshots,**qa)
    print(f'PASS {dest.name} | {len(records)} saved states | {len(schedule)} frames',flush=True)
    return result

def main():
    for p in [OUT,OUT/'QA',OUT/'Metadata',OUT/'Source_Data',OUT/'Code',OUT/'_tmp']:p.mkdir(parents=True,exist_ok=True)
    assert OUT.resolve().parent==ROOT.resolve()
    for file in ['selected_paths_prepared.csv','RR_T8_B8_model.json','RL_T8_B8_model.json','RR_T8_B8__arc__fresh.json','RL_T8_B8__arc__fresh.json','width_sections.py']:
        shutil.copy2(SRC/file,OUT/'Source_Data'/file)
    spec=importlib.util.spec_from_file_location('figure2_frozen_kinematics',SRC/'width_sections.py'); helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    records=[build_rom(c,helper) for c in ['RR_T8_B8','RL_T8_B8']]
    for arch in ['RR','RL']:
        source=PREVIOUS/'01_Clamped_Clamped'/f'CC_{arch}_FEM.mp4';dest=OUT/f'Figure2_{arch}_FEM_Annotated.mp4'
        shutil.copy2(source,dest);assert sha(source)==sha(dest)
        meta=read(PREVIOUS/'Metadata'/f'CC_{arch}_FEM.json')
        shutil.copy2(PREVIOUS/'Metadata'/f'CC_{arch}_FEM.json',OUT/'Metadata'/f'{arch}_FEM_source.json')
        shutil.copy2(PREVIOUS/'QA'/f'CC_{arch}_FEM_encoded_mid.jpg',OUT/'QA'/f'{arch}_FEM_encoded_mid.jpg')
        records.append(dict(case=arch+'_T8_B8',type='Same-family native FEM, shape comparison',video=dest.name,frames=meta['frames'],fps=meta['fps'],duration_s=meta['duration_s'],source_video=str(source),marker_definition=meta['marker_semantics'],**check_video(dest,meta['frames'])))
    doc='''Figure 2：two-slit clamped–clamped 独立视频

Figure2_RR_Selected_Path_Annotated.mp4 / Figure2_RL_Selected_Path_Annotated.mp4
这两段直接读取 Figure 2 使用的 selected_paths_prepared.csv 中保存的 q、U、x1、x2，并用同一 width_sections.py 重构截面。RR 204个保存状态，RL 216个。
两段保留 B、M0、M1、M2、T 节点标记、S1/S2 裂缝编号、两侧 mouth material points 和 mean-mouth marker。方块是材料 mouth endpoints；空心圆是两点均值，不是额外材料节点。
这是解析模型保存平衡态的播放。事件前后状态暂停1秒供观察，有限跳跃直接切换，不插造动态过渡。播放时间不等于实验或FEM物理时间。
RR/RL的节点、嘴部位移与Figure 2的曲线逐状态核对，几何闭合误差与嘴部观测误差保存在Metadata。

Figure2_RR_FEM_Annotated.mp4 / Figure2_RL_FEM_Annotated.mp4
这两段为上一包对应构型的原生FEM动画，逐字节复制到本目录并完整解码复核。它们标记的是裂缝头部材料节点，作为形状对照；其marker与Figure 2的mean-mouth观测定义不同。

模型中的CC/OC/CO/OO是接触约束分区代码，不是支承边界的缩写。本目录所有构型均为两端clamped。
原来的49段文件与ZIP保留。本补包包含4段MP4、逐帧对应、源数据和QA。
'''
    (OUT/'README_CN.txt').write_text(doc,encoding='utf8')
    dump(OUT/'video_manifest.json',records)
    cards=[]
    for r in records:
        arch=r['case'][:2];rom='Selected_Path' in r['video'];poster=f'{arch}_middle_encoded.jpg' if rom else f'{arch}_FEM_encoded_mid.jpg'
        cards.append(f'<article><h2>{arch} — {"Figure 2 解析路径" if rom else "原生 FEM 对照"}</h2><video controls preload="none" poster="QA/{poster}" src="{r["video"]}"></video><p><a href="{r["video"]}">单独打开 MP4</a> · {r["duration_s"]:.2f} s</p></article>')
    index='<!doctype html><html lang="zh"><meta charset="utf-8"><title>Figure 2 · Two slits · Clamped–clamped</title><style>body{font:17px Arial;max-width:1250px;margin:35px auto;background:#f4f6f8;color:#243746}section{display:grid;grid-template-columns:repeat(2,minmax(280px,1fr));gap:20px}article{background:white;padding:18px;border-radius:12px}video{width:100%;height:540px}h1{font-size:30px}h2{font-size:22px}</style><h1>Figure 2 · Two slits · Clamped–clamped</h1><p>上排：与图中保存状态直接对应的解析路径。下排：原生 FEM 形状对照。全部保留节点／裂缝编号和 marker。</p><p><a href="README_CN.txt">标记定义与播放说明</a></p><section>'+''.join(cards)+'</section></html>'
    (OUT/'index.html').write_text(index,encoding='utf8')
    old=PREVIOUS/'index.html'
    if old.exists():
        before=old.read_text(encoding='utf8');backup=OUT/'_tmp/index_before_Figure2.html'
        if not backup.exists():backup.write_text(before,encoding='utf8')
        if 'Figure2_TwoSlits_ClampedClamped_Videos/index.html' not in before:
            banner='<aside style="padding:20px;background:#e1edf1;border:2px solid #007d88;margin:20px 0"><b>Figure 2：两缝 clamped–clamped</b><p><a href="../Figure2_TwoSlits_ClampedClamped_Videos/index.html">单独打开 RR／RL 两缝视频（解析路径＋FEM，共4段）</a></p></aside>'
            before=before.replace('<h2>',banner+'<h2>',1)
            old.write_text(before,encoding='utf8')
    shutil.copy2(__file__,OUT/'Code'/Path(__file__).name)
    dump(OUT/'verification.json',dict(status='PASS',mp4_count=4,fully_decoded=4,figure2_exact_selected_path_movies=2,native_FEM_reference_movies=2,all_source_hashes_recorded=True))
    archive=ROOT/'Figure2_TwoSlits_ClampedClamped_Videos.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for p in OUT.rglob('*'):
            if p.is_file() and '_tmp' not in p.relative_to(OUT).parts:z.write(p,Path(OUT.name)/p.relative_to(OUT))
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    print('FIGURE 2 COMPLETE '+str(archive),flush=True)

if __name__=='__main__':main()
