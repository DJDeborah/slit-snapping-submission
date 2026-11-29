"""Standalone annotated source videos. Originals are read-only inputs.

Outputs are restricted to this revision's Annotated_Individual_Videos directory.
No new tracking, optical-flow interpolation, or solver runs are performed.
"""
from pathlib import Path
import argparse, csv, hashlib, html, json, shutil, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageOps

cv2.setNumThreads(1)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Annotated_Individual_Videos'
TMP = OUT / '_tmp'
QA = OUT / 'QA'
META = OUT / 'Metadata'
WORK = Path(r'H:\OnedriveBackup\OneDrive - sjtu.edu.cn\Documents\ChatGPT\8-27 open sequence')
WB = Path(r'F:\CodexOutputs\RL_White_Black_16_20261028')
SEQ = Path(r'F:\CodexOutputs\RL_Sequence_Aligned_Clean_20261104\Source_Data')
FIVE = Path(r'F:\CodexOutputs\MultiSlit_Landscape_Bold_20261030\Presentation\Data')
TWO = Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-9-1\low_damping_rr_rl_20260906\extracted')
CCEXP = Path(r'F:\CodexOutputs\日常小问题\CC_RR_RL_实验检索_20261104')
CCTRACK = Path(r'F:\CodexOutputs\日常小问题\CC_Bifurcation_Verification_20261104\data')
PIX = Path(r'H:\OneDriveTemp\D2\Research\slide6\2026-8-3\asymmetric bc experiment\optical_flow_vs_abaqus_20260804\experiment_tracking')
FF = r'F:\Program Files\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe'
FP = str(Path(FF).with_name('ffprobe.exe'))
W, H = 800, 1000
COL = ['#1479B8', '#DF7627', '#33825B', '#8555A3', '#B93B4B']
FONT = {}

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def dump(p, x):
    Path(p).write_text(json.dumps(x, ensure_ascii=False, indent=2), encoding='utf-8')

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()

def txt(d, xy, s, n=24, fill='#172C3B', bold=False, anchor=None):
    key = (n, bold)
    if key not in FONT:
        FONT[key] = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf', n)
    d.text(xy, s, font=FONT[key], fill=fill, anchor=anchor)

def canvas(title, subtitle, clock, footer):
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    txt(d, (28, 20), title, 30, bold=True)
    txt(d, (28, 64), subtitle, 23)
    txt(d, (28, 104), clock, 21)
    d.line((28, 140, 772, 140), fill='#DCE1E6', width=2)
    for i, line in enumerate(footer):
        txt(d, (28, 920 + i*29), line, 20)
    return im

def annotate(im, points, valid, labels=None, shapes=None):
    """Leaders connect exact points to labels in fixed side gutters."""
    labels = labels or [f'S{i+1}' for i in range(len(points))]
    shapes = shapes or ['circle']*len(points)
    d = ImageDraw.Draw(im)
    sides = [(-1 if i % 2 == 0 else 1) for i in range(len(points))]
    places = {}
    for side in [-1, 1]:
        ids = sorted([i for i in range(len(points)) if valid[i] and sides[i] == side], key=lambda i: points[i][1])
        ys = [float(np.clip(points[i][1], 183, 872)) for i in ids]
        for j in range(1, len(ys)):
            ys[j] = max(ys[j], ys[j-1]+46)
        if ys and ys[-1] > 872:
            ys = [y - (ys[-1]-872) for y in ys]
        for i, y in zip(ids, ys):
            places[i] = (60 if side == -1 else 740, y)
    for i, p in enumerate(points):
        if not valid[i]:
            continue
        x, y = map(float, p)
        assert 85 <= x <= 715 and 150 <= y <= 907, (i, p)
        lx, ly = places[i]
        c = COL[i]
        d.line((x, y, lx, ly), fill='white', width=6)
        d.line((x, y, lx, ly), fill=c, width=2)
        if shapes[i] == 'square':
            d.rectangle((x-8,y-8,x+8,y+8), fill=c, outline='white', width=2)
        else:
            d.ellipse((x-8,y-8,x+8,y+8), fill=c, outline='white', width=2)
        d.rounded_rectangle((lx-27,ly-20,lx+27,ly+20), radius=8, fill='white', outline=c, width=2)
        txt(d, (lx,ly), labels[i], 25, fill=c, bold=True, anchor='mm')

def place_photo(im, rgb, xy, valid, action='e', permutation=None):
    photo = Image.fromarray(rgb)
    xy = np.asarray(xy, dtype=float).copy()
    if action in ['mv','rpi']:
        photo = ImageOps.mirror(photo)
        xy[:,0] = photo.width - 1 - xy[:,0]
    if action in ['mh','rpi']:
        photo = ImageOps.flip(photo)
        xy[:,1] = photo.height - 1 - xy[:,1]
    scale = min(610/photo.width, 744/photo.height)
    size = (round(photo.width*scale), round(photo.height*scale))
    ox, oy = (W-size[0])//2, 157+(744-size[1])//2
    im.paste(photo.resize(size, Image.Resampling.LANCZOS), (ox,oy))
    q = xy * [size[0]/photo.width, size[1]/photo.height] + [ox,oy]
    good = np.asarray(valid,dtype=bool) & np.all(np.isfinite(q),axis=1)
    good &= (q[:,0]>=ox)&(q[:,0]<ox+size[0])&(q[:,1]>=oy)&(q[:,1]<oy+size[1])
    if permutation:
        order = np.argsort(permutation)
        q, good = q[order], good[order]
    return q, good

def specifications():
    jobs=[]
    for arch,sample,test in [('RR','s2',1045),('RL','s4',1047)]:
        jobs.append(dict(id=f'CC_TwoSlits_{arch}_{sample}_TestNo{test}_EXP',group='01_Clamped_Clamped/TwoSlit_Experiments',kind='two_exp',arch=arch,sample=sample,test=test))
    for arch in ['RR','RL']:
        jobs.append(dict(id=f'CC_{arch}_FEM', group='01_Clamped_Clamped', kind='two_fem', arch=arch))
    mapping=read(SEQ/'experimental16_motion_mapping.json')['cells']
    for cell in mapping:
        idx=4*(cell['row_lower']-1)+cell['column_upper']
        jobs.append(dict(id=f"{idx:02d}_{cell['target_case_id']}_{cell['display']}", group='04_Symmetry_16/Experimental_Display', kind='four_exp', cell=cell))
        jobs.append(dict(id=f"{idx:02d}_{cell['target_case_id']}_FEM", group='04_Symmetry_16/Independent_FEM', kind='four_fem', cell=cell))
        if cell['display']=='EXP':
            jobs.append(dict(id=f"CC_{cell['source_case']}_EXP", group='01_Clamped_Clamped', kind='four_exp', cell=cell, native=True))
    for arch in ['RR','RL']:
        for bc in ['TrBc','TcBr']:
            jobs.append(dict(id=f'{arch}_{bc}_EXP', group='02_Asymmetric_Boundary', kind='asym', arch=arch, bc=bc))
    for sample in range(1,6):
        jobs.append(dict(id=f'Sample{sample}_FiveSlits_EXP', group='03_Five_Slits', kind='five', sample=sample))
    assert len(jobs)==51
    return jobs

def prepare(j):
    kind=j['kind']
    sources=[]
    info={}
    if kind in ['asym','four_exp','five','two_exp']:
        if kind=='two_exp':
            arch,sid,test=j['arch'],j['sample'],j['test']
            src=CCEXP/f'{arch}_{sid}_TestNo{test}_完整原始视频.mp4'
            track=CCTRACK/f'{sid}_dense_ink_centroids_pixel.csv'
            df=pd.read_csv(track).set_index('frame')
            crop=(510,125,900,660)
            title=f'{arch} | two slits | clamped-clamped | EXP'
            subtitle=f'{sid} | TestNo {test} | original experiment | PPT orientation'
            footer=['S1 = native P1; S2 = native P2. Fixed marker identities.', 'Display rotated 180 degrees, as in the registered PPT.']
            info.update(marker_semantics='Blue-ink centroids detected independently in every native frame; not interpolated four-keyframe trajectories',marker_order=['P1','P2'],action='rpi',native_P_to_display_S={'P1':'S1','P2':'S2'},source_crop_xyxy=crop,display='EXP',boundary='Clamped-clamped, two original T-shaped end tabs',sample=sid,test_number=test,architecture=arch,orientation_registration=str(CCEXP/'PPT_direction_registration.json'),scope='Recovered physical two-slit CC experiment; not the T8/B8 FEM and not the four-slit CC cohort')
            sources += [CCEXP/'PPT_direction_registration.json',CCEXP/'source_manifest.json']
        elif kind=='asym':
            name=f"{j['arch']}_{j['bc']}"
            src=ROOT/'Raw_Videos/Figure3_AsymmetricBoundary'/f'EXP_{name}_raw.mp4'
            track=PIX/f'EXP_{name}_experiment_tracking.csv'
            df=pd.read_csv(track).set_index('frame')
            crop=(160,80,560,660)
            title=f"{j['arch']} | asymmetric boundary | EXP"
            boundary='Top rotational / bottom clamped' if j['bc']=='TrBc' else 'Top clamped / bottom rotational'
            subtitle=f"{j['bc']}  |  {boundary}"
            footer=['S1 = lower head (square); S2 = upper head (circle).','Registered tracking positions; native camera timing.']
            info.update(marker_semantics='Existing upper/lower material-head tracking', marker_order=['lower','upper'], old_big_video='01A/01B_RR_RL_u2.mp4', source_crop_xyxy=crop)
        elif kind=='four_exp':
            cell=j['cell']; cid=cell['source_case']
            src=WB/'Sources/Videos'/f'Black_{cid}.mp4'
            track=SEQ/f'{cid}_tracking_x_vs_u2.csv'
            df=pd.read_csv(track).set_index('frame')
            crop=(160,80,570,630)
            native=j.get('native',False)
            action='e' if native else cell['native_to_target_action']
            permutation=[1,2,3,4] if native else cell['native_S_to_target_S']
            title=(f'Clamped-clamped | {cid} | EXP' if native else f"Symmetry {j['id'][:2]} | {cell['target_case_id']}")
            subtitle=(f"Native experiment | source {cid}" if action=='e' else f"Symmetry-transformed experiment | {cid} | {action}")
            footer=['S1 to S4: initially bottom to top; identities stay fixed.', 'Native camera timing.' if action=='e' else 'Declared image transform; this is not an independent experiment.']
            info.update(marker_semantics='Existing tracked head positions P4/P3/P2/P1 = native S1/S2/S3/S4',action=action,native_S_to_target_S=permutation,source_case=cid,display='EXP' if action=='e' else 'TX',source_crop_xyxy=crop)
        else:
            n=j['sample']
            src=ROOT/'Raw_Videos/Figure4_FiveSpecimens'/f'Sample{n}_raw.mp4'
            track=FIVE/f'V{n}_fresh_native_flow.npz'
            tr=dict(np.load(track)); reg=read(FIVE/f'V{n}_source_registration.json')
            maps=pd.read_csv(FIVE/'Movie_Frame_Provenance.csv')
            maps=maps[maps['sample']==n].sort_values('movie_frame').reset_index(drop=True)
            frames=maps.native_frame.to_numpy(dtype=int)
            title=f'Five slits | Sample {n} | EXP'
            subtitle='Same source frames and site tracks as the five-sample movie'
            footer=['S1 to S5: initially bottom to top; identities stay fixed.','Markers identify visual slit sites, not measured material nodes.']
            info.update(marker_semantics='Validated visual slit-site anchors; not quantitative material nodes',old_big_video='MultiSlit_Landscape_Bold_16x9.mp4',frame_map=str(FIVE/'Movie_Frame_Provenance.csv'),photometric='Fixed grayscale clip((Y-45)*255/180), same as big movie',rotation_degrees=reg['vertical_rotation_degrees'])
            sources += [FIVE/f'V{n}_source_registration.json', FIVE/'Movie_Frame_Provenance.csv']
        cap=cv2.VideoCapture(str(src)); assert cap.isOpened(), src
        nf=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); native_fps=cap.get(cv2.CAP_PROP_FPS)
        if kind!='five':
            frames=np.arange(max(0,int(df.index.min())), min(nf-1,int(df.index.max()))+1); fps=native_fps
        else:
            fps=30
        sources += [src,track]
        info.update(source_video=str(src),source_frames=nf,native_fps=native_fps,tracking=str(track),source_frame_range=[int(frames[0]),int(frames[-1])],playback='All consecutive native frames in the registered tracking time window, original fps' if kind!='five' else 'Existing big-movie jaw-travel schedule: 900 frames / 30 fps; no cover')
        state={'last':-1,'bgr':None}
        def draw(k):
            fr=int(frames[k])
            if fr<state['last'] or fr-state['last']>20:
                cap.set(cv2.CAP_PROP_POS_FRAMES,fr); state['last']=fr-1
            while state['last']<fr:
                ok,bgr=cap.read(); assert ok,(src,fr,state['last'])
                state.update(last=state['last']+1,bgr=bgr)
            bgr=state['bgr']
            row={'output_frame':k,'source_frame':fr,'source_time_s':fr/native_fps}
            if kind=='five':
                hh,ww=bgr.shape[:2]; a=cv2.getRotationMatrix2D((ww/2,hh/2),reg['vertical_rotation_degrees'],1)
                rimg=cv2.warpAffine(bgr,a,(ww,hh),borderValue=(255,255,255))
                rx,ry,rw,rh=[int(round(v*ww/1280)) for v in [335,125,485,562]]
                g=cv2.cvtColor(rimg[ry:ry+rh,rx:rx+rw],cv2.COLOR_BGR2GRAY)
                rgb=cv2.cvtColor(np.uint8(np.clip((g.astype(float)-45)*255/180,0,255)),cv2.COLOR_GRAY2RGB)
                xy=np.c_[tr['xy_native_px'][fr],np.ones(5)]@a.T-[rx,ry]
                valid=tr['valid'][fr].astype(bool)
                clock=f"U_jaw = {maps.iloc[k].U_target_mm:.3f} mm | source f{fr} | t={fr/native_fps:.3f} s"
                action='e'; permutation=None
                row['U_jaw_mm']=float(maps.iloc[k].U_target_mm)
            else:
                x0,y0,x1,y1=crop; rgb=cv2.cvtColor(bgr[y0:y1,x0:x1],cv2.COLOR_BGR2RGB)
                if fr in df.index:
                    r=df.loc[fr]
                    if kind=='two_exp':
                        xy=np.array([[r[f'P{p}_x_px'],r[f'P{p}_y_px']] for p in [1,2]])
                    elif kind=='asym':
                        xy=np.array([[r[f'{h}_x_px'],r[f'{h}_y_px']] for h in ['lower','upper']])
                    else:
                        xy=np.array([[r[f'P{p}_x_px'],r[f'P{p}_y_px']] for p in [4,3,2,1]])
                    valid=np.all(np.isfinite(xy),axis=1)
                    if kind=='two_exp':valid &= np.array([r[f'P{p}_detected']==1 for p in [1,2]])
                else:
                    xy=np.full((2 if kind in ['asym','two_exp'] else 4,2),np.nan); valid=np.zeros(len(xy),bool)
                xy-=[x0,y0]
                clock=f"Native t = {fr/native_fps:.3f} s | source frame {fr}"
                if kind=='two_exp': action='rpi'; permutation=None
                elif kind=='asym': action='e'; permutation=None
                else: action=info['action']; permutation=info['native_S_to_target_S']
            im=canvas(title,subtitle,clock,footer)
            p,good=place_photo(im,rgb,xy,valid,action,permutation)
            annotate(im,p,good,shapes=['square','circle'] if kind in ['asym','two_exp'] else None)
            row['markers_visible']=int(sum(good))
            row['marker_canvas_xy']=[q.tolist() if v else None for q,v in zip(p,good)]
            return im,row
        return dict(draw=draw,n=len(frames),fps=fps,close=cap.release,sources=sources,info=info)
    if kind=='two_fem':
        arch=j['arch']; stem=f'{arch}_T8_B8_F_A050_MN'
        source=TWO/f'{stem}_shapes.json'; gp=TWO/f'{stem}.json'
        fs=read(source); meta=read(gp); g=meta['geometry']; X=np.array(g['X']); labels=g['labels']; lookup={v:i for i,v in enumerate(labels)}
        edges=np.array([[lookup[a],lookup[b]] for a,b in g['boundary']])
        positions=np.array([f['pos'] for f in fs])
        ids=[lookup[meta['ref'][str(s)]['tip']] for s in [1,2]]
        times=[f['time'] for f in fs]; inputs=[f['U'] for f in fs]; fps=10
        title=f'{arch} | clamped-clamped | FEM'
        subtitle='Registered T8/B8 geometry | saved native fields'
        footer=['S1 = lower slit; S2 = upper slit. Deformation scale = 1.',f"Material-node labels: S1=N{labels[ids[0]]}; S2=N{labels[ids[1]]}."]
        sources=[source,gp]
        info.update(marker_semantics='Registered material nodes at slit heads',node_labels=[int(labels[i]) for i in ids],old_big_video='M1_Native_RR_RL_Recorded_Shapes.mp4',playback='Each saved shape once, 10 fps, matching original big movie')
    else:
        cell=j['cell']; directory=WB/'ArchiveFEM'/cell['target_case_id']
        source=directory/'fields_loading_complete_window.npz'; rp=directory/'registration_loading.json'
        data=dict(np.load(source)); reg=read(rp)
        X=data['x0']; positions=X[None]+data['U']; labels=data['node_labels']
        triangles=data['triangles']
        alle=np.sort(np.vstack([triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]]]),axis=1)
        unique,count=np.unique(alle,axis=0,return_counts=True); edges=unique[count==1]
        boundary_ids=np.unique(edges)
        ids=[]
        for s in reg['slit_registration']:
            center=np.array(s['head_center_mm']); yy=s['y_mm']; rr=s['head_radius_mm']
            sign=-1 if s['mouth_x_mm']>center[0] else 1
            tip=center+[sign*rr,0]
            ids.append(int(boundary_ids[np.argmin(np.linalg.norm(X[boundary_ids]-tip,axis=1))]))
        assert len(set(ids))==4
        times=data['time']; inputs=data['compression']; fps=20
        title=f"Symmetry {j['id'][:2]} | {cell['target_case_id']}"
        subtitle='Independent FEM | clamped-clamped | loading branch'
        footer=['S1 to S4: initial bottom to top. Deformation scale = 1.','Archive geometry H=220 mm; saved fields played at 20 fps.']
        sources=[source,rp]
        info.update(marker_semantics='Nearest boundary material node to registered circular-head root; fixed IDs followed through U',node_labels=[int(labels[i]) for i in ids],boundary=reg['boundary'] if 'boundary' in reg else 'Full top/bottom clamped, prescribed top compression',geometry_note='Independent archive H220/W10 FEM. Not a fitted simulation of the H100 black experimental cohort.',playback='301 saved loading fields, 20 fps; physical solver time shown')
    low=positions.min(axis=(0,1)); high=positions.max(axis=(0,1))
    scale=min(550/(high[0]-low[0]+12),730/(high[1]-low[1]+8))
    center=(low+high)/2
    def to_screen(q):
        q=(q-center)*[scale,-scale]+[400,527]
        return q
    reference=to_screen(X)
    def draw(k):
        clock=f'Solver t = {times[k]:.4f} s | U = {inputs[k]:.3f} mm | saved field {k}'
        im=canvas(title,subtitle,clock,footer)
        a=np.asarray(im).copy(); q=to_screen(positions[k]); ip=np.rint(q).astype(np.int32)
        cv2.polylines(a,np.rint(reference[edges]).astype(np.int32),False,(200,205,211),1,cv2.LINE_AA)
        cv2.polylines(a,ip[edges],False,(36,72,103),2,cv2.LINE_AA)
        im=Image.fromarray(a); p=q[ids]; good=np.ones(len(ids),bool); annotate(im,p,good)
        row={'output_frame':k,'source_frame':int(fs[k]['frame']) if kind=='two_fem' else k,'source_time_s':float(times[k]),'compression_mm':float(inputs[k]),'markers_visible':len(ids),'marker_canvas_xy':p.tolist()}
        return im,row
    return dict(draw=draw,n=len(positions),fps=fps,close=lambda:None,sources=sources,info=info)

def export(j, preview=False):
    dest=OUT/j['group']/f"{j['id']}.mp4"
    meta=META/f"{j['id']}.json"
    # Same base IDs occur only once across these directories.
    if not preview and meta.exists() and dest.exists():
        old=read(meta)
        if old.get('status')=='PASS' and old.get('video_sha256')==sha(dest):
            return old
    p=prepare(j)
    selected=sorted(set([0,p['n']//4,p['n']//2,3*p['n']//4,p['n']-1]))
    previews=[]; rows=[]
    if preview:
        indices=selected
        proc=None
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        proc=subprocess.Popen([FF,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(p['fps']),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
        indices=range(p['n'])
    try:
        for k in indices:
            im,row=p['draw'](k)
            if k in selected:
                pp=QA/f"{j['id']}_f{k:04d}.jpg";im.save(pp,quality=94);previews.append(pp.name)
            if proc:
                proc.stdin.write(im.tobytes())
            rows.append(row)
        if proc:
            proc.stdin.close(); assert proc.wait()==0,dest
    finally:
        p['close']()
    result=dict(id=j['id'],group=j['group'],kind=j['kind'],video=str(dest),frames=p['n'],fps=p['fps'],duration_s=p['n']/p['fps'],resolution=[W,H],previews=previews,**p['info'])
    if not preview:
        verify=subprocess.run([FF,'-hide_banner','-v','error','-threads','2','-i',str(dest),'-f','null','NUL'],capture_output=True,text=True)
        assert verify.returncode==0 and not verify.stderr.strip(),verify.stderr
        probe=json.loads(subprocess.check_output([FP,'-v','error','-select_streams','v:0','-show_entries','stream=width,height,nb_frames,avg_frame_rate','-of','json',str(dest)],text=True))['streams'][0]
        assert int(probe['nb_frames'])==p['n'] and (probe['width'],probe['height'])==(W,H)
        # Reopen compressed output for the middle-frame visual check.
        cap=cv2.VideoCapture(str(dest));cap.set(cv2.CAP_PROP_POS_FRAMES,p['n']//2);ok,b=cap.read();cap.release();assert ok
        Image.fromarray(cv2.cvtColor(b,cv2.COLOR_BGR2RGB)).save(QA/f"{j['id']}_encoded_mid.jpg",quality=94)
        result.update(status='PASS',video_sha256=sha(dest),full_decode='PASS',markers_visible_min=min(r['markers_visible'] for r in rows),markers_visible_max=max(r['markers_visible'] for r in rows),sources=[{'path':str(s),'sha256':sha(s)} for s in p['sources']])
        dump(META/f"{j['id']}_frame_mapping.json",rows)
        dump(meta,result)
        if j['kind']=='two_exp':
            shutil.copy2(result['tracking'],META/f"{j['id']}_source_tracking.csv")
            shutil.copy2(CCEXP/'PPT_direction_registration.json',META/'CC_TwoSlits_PPT_direction_registration.json')
    print(('PREVIEW ' if preview else 'PASS ')+j['id']+f" | {p['n']} frames",flush=True)
    return result

def package(records, preview=False):
    groups=sorted(set(r['group'] for r in records),key=lambda g:(0 if g.endswith('TwoSlit_Experiments') else 1,g))
    for group in groups:
        rs=[r for r in records if r['group']==group]
        sheet=Image.new('RGB',(min(4,len(rs))*250,((len(rs)+3)//4)*365),'white')
        d=ImageDraw.Draw(sheet)
        for i,r in enumerate(rs):
            path=QA/(f"{r['id']}_encoded_mid.jpg" if not preview else r['previews'][len(r['previews'])//2])
            im=Image.open(path); im.thumbnail((240,300))
            x=(i%4)*250; y=(i//4)*365
            sheet.paste(im,(x,y+50));txt(d,(x+5,y+4),r['id'][:28],12,bold=True)
            txt(d,(x+5,y+22),r['id'][28:],12)
        sheet.save(QA/(group.replace('/','_')+('_preview.jpg' if preview else '_contact.jpg')),quality=94)
        for endpoint in [0,-1]:
            tag='first' if endpoint==0 else 'last'
            ep=Image.new('RGB',sheet.size,'white'); ed=ImageDraw.Draw(ep)
            for i,r in enumerate(rs):
                photo=Image.open(QA/r['previews'][endpoint]);photo.thumbnail((240,300))
                x=(i%4)*250;y=(i//4)*365;ep.paste(photo,(x,y+50))
                txt(ed,(x+5,y+4),r['id'][:28],12,bold=True)
                txt(ed,(x+5,y+22),r['id'][28:],12)
            ep.save(QA/(group.replace('/','_')+'_'+tag+'.jpg'),quality=94)
    dump(OUT/('preview_inventory.json' if preview else 'video_manifest.json'),records)
    if preview:return
    # Keep the early preview inventory synchronized with the final tracked windows.
    dump(OUT/'preview_inventory.json',records)
    readme='''带节点编号和 marker 的独立视频 / 2026-11-22

共51段，均为可直接播放的 H.264 MP4 (800x1000)，每段只显示一个试样/构型。

01_Clamped_Clamped/TwoSlit_Experiments: 本次补齐的两缝T型夹持实验，RR=s2/TestNo1045，RL=s4/TestNo1047。原相机画面按历史PPT旋转180度，S1=P1，S2=P2，保留完整原帧、原速和逐帧蓝色墨点检测。
01_Clamped_Clamped根目录: 前一版的2段T8/B8 FEM和6段四缝CC实验，均保留。这8段不替代上述两缝CC实验。
02_Asymmetric_Boundary: RR/RL × TrBc/TcBr，共4段实验。
03_Five_Slits: Figure4全部5个样品。采用原五样品大视频同一逐帧映射、标注和灰度处理，900内容帧/30fps。
04_Symmetry_16/Experimental_Display: 16个构型逐个输出；6段原始实验视图EXP、10段已登记的对称变换TX。TX不是新的独立实验。
04_Symmetry_16/Independent_FEM: 全16个构型各自的原生仿真加载场，无对称复制，H220/W10档案模型。

S1从初始最下方开始编号，随后固定材料/站点身份，不按每帧的位置重新排序。
Asymmetric的S1为lower head方形，S2为upper head圆形。
五缝marker沿用已校验的visual slit-site anchors，不将其宣称为定量材料节点。
四缝实验使用原跟踪P4/P3/P2/P1=原S1/S2/S3/S4；TX同时变换图像、marker和编号。
没有有效跟踪行/有效站点时隐藏对应marker，不外推或填造位置。
FEM marker跟随固定材料节点，具体node label保存在每段Metadata。
实验保留有效跟踪时间窗口内的连续原帧和原帧率，去掉录像头尾未跟踪部分，屏幕保留原始帧号与时间；五缝沿用大视频的同步显示时间表。FEM为保存帧播放，屏幕显示真实solver time。
灰色FEM轮廓是初始形状；彩色marker是当前节点。无新求解、无运动插值。

原始相机文件、旧视频和旧Word均未修改。RAW_Videos属于上一版未标注副本，本目录才是本次要求的标注独立版。
index.html可本地打开浏览全部51段，两缝CC实验排在最前。Metadata保存每段来源哈希和逐帧对应。QA保存预览和压缩后抽帧。
'''
    coverage=[]
    for r in records:
        frame_rows=read(META/f"{r['id']}_frame_mapping.json")
        expected=5 if r['kind']=='five' else (2 if r['kind'] in ['asym','two_fem','two_exp'] else 4)
        missed=[x['output_frame'] for x in frame_rows if x['markers_visible']<expected]
        coverage.append(dict(id=r['id'],expected_markers=expected,total_frames=r['frames'],frames_with_all_markers=r['frames']-len(missed),frames_with_partial_markers=missed))
    dump(OUT/'annotation_coverage.json',coverage)
    readme+='\n五缝站点标注完整性（每段900帧）：\n'
    for c in coverage:
        if c['id'].startswith('Sample'):
            readme+=f"{c['id']}: {c['frames_with_all_markers']}/900 帧显示全部5个marker；{len(c['frames_with_partial_markers'])}帧按原轨迹有效性暂隐部分marker。\n"
    (OUT/'README_CN.txt').write_text(readme,encoding='utf-8')
    rows=[]
    for r in records:
        rows.append({k:r[k] for k in ['id','group','kind','video','frames','fps','duration_s','status','video_sha256']})
    with (OUT/'video_manifest.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    parts=['<!doctype html><html lang="zh"><meta charset="utf-8"><title>独立标注视频</title><style>body{font:17px Arial;background:#f4f6f8;color:#182b3a;max-width:1400px;margin:36px auto}h1{font-size:32px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(265px,1fr));gap:18px}article{background:white;padding:14px;border-radius:10px}video{width:100%;max-height:430px}p{line-height:1.6}small{display:block;line-height:1.5}</style><h1>独立标注视频 · 51段</h1><p>已补齐两缝 clamped–clamped 实验：RR / s2 / TestNo1045，RL / s4 / TestNo1047，排在最前。另含原有 asymmetric boundary、全部5个五缝样品和全部16个 symmetry 构型。EXP = 原始实验视图；TX = 已登记的对称变换；FEM = 仿真。<a href="README_CN.txt">编号与来源说明</a></p>']
    for group in groups:
        parts.append('<h2>'+html.escape(group)+'</h2><section>')
        for r in records:
            if r['group']!=group:continue
            rel=Path(r['video']).relative_to(OUT).as_posix()
            parts.append(f'<article><b>{html.escape(r["id"])}</b><video controls preload="none" poster="QA/{r["id"]}_encoded_mid.jpg" src="{rel}"></video><small>{r["duration_s"]:.2f} s | {r["frames"]} frames | {r["fps"]:g} fps</small><a href="{rel}">单独打开 MP4</a></article>')
        parts.append('</section>')
    parts.append('</html>');(OUT/'index.html').write_text(''.join(parts),encoding='utf-8')
    assert len(records)==51
    assert len([r for r in records if r['kind']=='two_exp'])==2
    assert all(Path(r['video']).is_file() and all((QA/x).is_file() for x in r['previews']) for r in records)
    assert len([r for r in records if r['group']=='03_Five_Slits'])==5
    assert len([r for r in records if r['group']=='04_Symmetry_16/Independent_FEM'])==16
    assert len([r for r in records if r['group']=='04_Symmetry_16/Experimental_Display' and r['display']=='EXP'])==6
    assert len([r for r in records if r['group']=='04_Symmetry_16/Experimental_Display' and r['display']=='TX'])==10
    shutil.copy2(__file__,OUT/'export_annotated_individual_videos.py')
    archive=ROOT/'Annotated_Individual_Videos_51_with_CC_TwoSlit_Experiments.zip'
    dump(OUT/'verification.json',{'status':'PASS','mp4_count':len(records),'fully_decoded':len(records),'all_frame_counts_match':True,'zip':str(archive),'two_slit_CC_experiments':[r['id'] for r in records if r['kind']=='two_exp']})
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file() and '_tmp' not in p.relative_to(OUT).parts and p.name!='archive_verification.json':
                z.write(p,Path('Annotated_Individual_Videos')/p.relative_to(OUT))
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    supplement=ROOT/'Clamped_Clamped_TwoSlit_Experiments_Annotated.zip'
    with zipfile.ZipFile(supplement,'w',compression=zipfile.ZIP_STORED) as z:
        for r in records:
            if r['kind']!='two_exp':continue
            for p in [Path(r['video']),META/f"{r['id']}.json",META/f"{r['id']}_frame_mapping.json",META/f"{r['id']}_source_tracking.csv",QA/f"{r['id']}_encoded_mid.jpg"]:
                z.write(p,p.relative_to(OUT))
        z.write(META/'CC_TwoSlits_PPT_direction_registration.json','Metadata/CC_TwoSlits_PPT_direction_registration.json')
        z.writestr('README_CN.txt','两缝 clamped-clamped 真实实验标注视频补包\n\nRR: s2 / TestNo1045，1926帧，30fps，64.20秒。\nRL: s4 / TestNo1047，1858帧，30fps，61.93秒。\n两段均为原始T型夹持实验，保留完整原帧和原速。显示按已登记的PPT旋转180度，S1=P1，S2=P2，材料点身份固定。标注使用逐帧蓝色墨点检测，不使用旧四个人工观察点之间的插值。\n\nMP4在01_Clamped_Clamped/TwoSlit_Experiments内；Metadata保留原轨迹、来源和逐帧对应。QA提供压缩后预览。\n原来的49段文件不变；修正后的总目录包含这两段，共51段。\n')
    with zipfile.ZipFile(supplement) as z:assert z.testzip() is None
    dump(OUT/'archive_verification.json',{'status':'PASS','full_archive':str(archive),'full_archive_crc':'PASS','two_slit_CC_supplement':str(supplement),'supplement_crc':'PASS'})
    print('PACKAGE COMPLETE '+str(archive),flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');ap.add_argument('--group');ap.add_argument('--workers',type=int,default=2);ap.add_argument('--finalize',action='store_true');ap.add_argument('--figure2',action='store_true');args=ap.parse_args()
    if args.figure2:
        import runpy
        runpy.run_path(str(ROOT/'Code/build_figure2_independent_videos.py'),run_name='__main__')
        return
    assert OUT.resolve().parent==ROOT.resolve()
    for p in [OUT,TMP,QA,META]:p.mkdir(parents=True,exist_ok=True)
    jobs=specifications()
    if args.group:jobs=[j for j in jobs if args.group in j['group'] or args.group==j['id']]
    if args.finalize:
        records=[read(META/f"{j['id']}.json") for j in jobs]
        assert all(r['status']=='PASS' and sha(r['video'])==r['video_sha256'] for r in records)
        package(records)
        return
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        records=list(pool.map(lambda j:export(j,args.preview),jobs))
    package(records,args.preview)

if __name__=='__main__':main()
