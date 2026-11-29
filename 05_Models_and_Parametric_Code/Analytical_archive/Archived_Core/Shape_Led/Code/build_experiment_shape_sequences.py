"""Raw experimental frames and same-video observables; no solver or image synthesis."""
from pathlib import Path
import cv2, json, hashlib, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text

ROOT=Path('F:/codex/2026-09-14/create-an-image-of')
OUT=ROOT/'outputs/Shape_Led_Manuscript_2026-10-06'
FIG=OUT/'Figures';DATA=OUT/'Data/Experiment_Frames';VIDEOS=OUT/'Videos';QA=OUT/'QA'
for p in [FIG,DATA,VIDEOS,QA]:p.mkdir(parents=True,exist_ok=True)
LATEST=ROOT/'outputs/Full_Manuscript_Bilingual_Elaborated_2026-10-04/Section_7/Data'
N2BASE=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/asymmetric bc experiment')
N2TRACK=N2BASE/'optical_flow_vs_abaqus_20260804/experiment_tracking'
CANON=ROOT/'outputs/Section_Experiment_2026-09-15/Materials'
COL=['#006D77','#8F2D56','#64518A','#C48726'];INK='#20222B';GREY='#7A808A'
plt.rcParams.update({'font.family':'Times New Roman','font.size':9,'font.weight':'bold',
 'axes.labelweight':'bold','axes.titleweight':'bold','axes.titlesize':9.5,'axes.labelsize':9,
 'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':9,'axes.spines.top':False,
 'axes.spines.right':False,'axes.linewidth':.7,'pdf.fonttype':42,'ps.fonttype':42,
 'svg.fonttype':'none','mathtext.fontset':'stix','savefig.facecolor':'white'})
SOURCES={};FRAMES=[];ARRAYS=[];ASSETS=[];FRAME_CACHE={};VIDEO_META={}
def register(p,kind):
 p=Path(p);key=str(p.resolve())
 if key not in SOURCES:
  SOURCES[key]={'path':key,'kind':kind,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
 return p
def preload(video,indices):
 video=register(video,'raw experimental video');cap=cv2.VideoCapture(str(video));fps=cap.get(cv2.CAP_PROP_FPS);count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));key=str(video.resolve());wanted=set(indices)
 VIDEO_META[key]={'fps':fps,'count':count,'decoder':'sequential decoded frame index; no random seek'}
 for k in range(max(wanted)+1):
  ok,im=cap.read()
  if not ok:raise RuntimeError(f'Sequential decode failed {video} at {k}')
  if k in wanted:FRAME_CACHE[(key,k)]=im.copy()
 cap.release()
def frame(video,case,k,crop):
 video=register(video,'raw experimental video');key=str(video.resolve());im=FRAME_CACHE[(key,k)];fps=VIDEO_META[key]['fps'];count=VIDEO_META[key]['count']
 full=DATA/f'{case}_frame_{k:04d}.png';cv2.imwrite(str(full),im)
 x0,y0,x1,y1=crop;rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB);view=rgb[y0:y1,x0:x1]
 cropped=DATA/f'{case}_frame_{k:04d}_crop.png';cv2.imwrite(str(cropped),cv2.cvtColor(view,cv2.COLOR_RGB2BGR))
 row={'case':case,'movie':str(video),'movie_sha256':SOURCES[str(video.resolve())]['sha256'],'frame_index_zero_based':k,'fps':fps,'frame_count':count,'video_time_s':k/fps,'crop_xyxy':crop,'raw_frame':str(full),'raw_frame_sha256':hashlib.sha256(full.read_bytes()).hexdigest(),'crop':str(cropped),'crop_sha256':hashlib.sha256(cropped.read_bytes()).hexdigest(),'processing':'decode + spatial crop only; no image enhancement, masking or geometric warping'}
 FRAMES.append(row);return view,row
def boxed(ax,xy,s,color='white',offset=(8,-8),fontsize=9):
 ax.annotate(s,xy,xytext=offset,textcoords='offset points',ha='left',va='center',color=color,fontsize=fontsize,
  bbox={'boxstyle':'round,pad=.10','fc':'#FFFFFF','ec':'none','alpha':.90} if color!='white' else {'boxstyle':'round,pad=.10','fc':'#20222B','ec':'none','alpha':.65})
def raw_panel(fig,pos,video,case,k,crop,heads,state,subtitle,bar_px=None,bar_label=None,labels=True):
 ax=fig.add_axes(pos);im,row=frame(video,case,k,crop);ax.imshow(im,interpolation='nearest');ax.axis('off')
 ax.set_title(f'{state}: {subtitle}\n$t={row["video_time_s"]:.3f}$ s; $k={k}$',fontsize=9,pad=3)
 for j,(x,y) in enumerate(heads):
  site=len(heads)-j;xy=(x-crop[0],y-crop[1]);offset=(-19,-2) if case=='EXP_RR_TrBc' or (case=='EXP_RL_TcBr' and site==1) else (7,-7)
  boxed(ax,xy,f'$h_{{{site}}}$',COL[site-1],offset=offset,fontsize=9)
  ax.plot(*xy,'o',ms=3.2,mfc='none',mec=COL[site-1],mew=.8)
 if labels:
  boxed(ax,(im.shape[1]*.18,22),'T',offset=(0,0));boxed(ax,(im.shape[1]*.18,im.shape[0]-18),'B',offset=(0,0))
 if bar_px is not None:
  x=15;y=im.shape[0]-62;ax.plot([x,x+bar_px],[y,y],color='white',lw=1.6)
  ax.text(x,y-12,bar_label,color='white',ha='left',va='bottom',fontsize=8.5,
   bbox={'fc':'#20222B','ec':'none','alpha':.65,'pad':1})
 return ax,row
def read(p,kind='existing postprocessed observations'):return pd.read_csv(register(p,kind))
def save(fig,stem):
 fig.canvas.draw();W,H=fig.canvas.get_width_height();ren=fig.canvas.get_renderer();outside=[]
 for t in fig.findobj(Text):
  if t.get_visible() and t.get_text():
   b=t.get_window_extent(ren)
   # Only currently rendered labels: allocated off-axis tick labels are handled below.
   if (b.x0<-.5 or b.x1>W+.5 or b.y0<-.5 or b.y1>H+.5) and t in [fig._suptitle,*fig.texts]:outside.append(t.get_text())
 for ext in ['png','pdf','svg']:
  p=FIG/f'{stem}.{ext}';fig.savefig(p,dpi=600,facecolor='white');ASSETS.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size})
 fig.savefig(QA/f'{stem}_preview.png',dpi=250,facecolor='white');plt.close(fig)
 return outside

# Reference geometry is shown by the actual initial frame, not a generated silhouette.
N2=[{'case':'EXP_RR_TrBc','video':N2BASE/'a374b0fb9611fadfa7d13ec597425f24.mp4','ks':[0,300,304,307],
 'states':['A','B','C','D'],'subs':['Reference','Lower open','Rapid motion','Upper open; lower closed'],
 'heading':'(a) RR–TrBc: opening transfer and lower reclosure','row_bottom':.650,'heading_y':.982},
 {'case':'EXP_RL_TcBr','video':N2BASE/'0b472c69ecfa0ac340942f75306b3785.mp4','ks':[0,200,600,900],
 'states':['E','F','G','H'],'subs':['Reference','Lower open','Both opening','Both open'],
 'heading':'(b) RL–TcBr: lower opening followed by two open slits','row_bottom':.285,'heading_y':.620}]
for spec in N2:preload(spec['video'],spec['ks'])
fig=plt.figure(figsize=(180/25.4,178/25.4))
for spec in N2:
 case=spec['case'];track=read(N2TRACK/f'{case}_experiment_tracking.csv','raw-frame head-centre tracking');obs=read(LATEST/f'{case}_grip_relative_head.csv')
 d0px=np.linalg.norm(track.iloc[0][['upper_x_px_raw','upper_y_px_raw']].to_numpy(float)-track.iloc[0][['lower_x_px_raw','lower_y_px_raw']].to_numpy(float))
 for j,(k,state,sub) in enumerate(zip(spec['ks'],spec['states'],spec['subs'])):
  r=track.loc[track.frame==k].iloc[0];heads=[[r.upper_x_px_raw,r.upper_y_px_raw],[r.lower_x_px_raw,r.lower_y_px_raw]]
  ax,row=raw_panel(fig,[.047+j*.238,.0+spec['row_bottom'],.215,.285],spec['video'],case,k,[180,140,540,640],heads,state,sub,d0px*.5 if j==0 else None,r'$0.5D_0$' if j==0 else None)
  o=obs.loc[obs.frame==k].iloc[0];row.update({'state':state,'observed_visual_state':sub,'U_over_D0_registered_video':float(o.compression_over_initial_root_span),'head_h1_over_D0':float(o.lower_dx_over_initial_root_span),'head_h2_over_D0':float(o.upper_dx_over_initial_root_span)})
 fig.text(.047,spec['heading_y'],spec['heading'],fontsize=10,ha='left')

for i,spec in enumerate(N2):
 ax=fig.add_axes([.090+i*.485,.105,.380,.140]);obs=read(LATEST/f'{spec["case"]}_grip_relative_head.csv')
 window=(9.75,10.48) if i==0 else (0,32);m=(obs.time_s>=window[0])&(obs.time_s<=window[1]);d=obs.loc[m]
 for site,name in [(1,'lower'),(2,'upper')]:
  y=d[f'{name}_dx_over_initial_root_span'];ax.plot(d.time_s,y,color=COL[site-1],lw=.95,label=f'$h_{{{site}}}/D_0$')
  for t,z,k in zip(d.time_s,y,d.frame):ARRAYS.append({'panel':'c' if i==0 else 'd','case':spec['case'],'frame':int(k),'video_time_s':float(t),'observable':f'h{site}/D0','value':float(z)})
  for state,k in zip(spec['states'],spec['ks']):
   rr=obs.loc[obs.frame==k].iloc[0]
   if window[0]<=rr.time_s<=window[1]:ax.plot(rr.time_s,rr[f'{name}_dx_over_initial_root_span'],'o',color=COL[site-1],ms=3.4,mec='white',mew=.35)
 ax.set_xlim(*window);ax.set_xlabel('Video time $t$ [s]',labelpad=1);ax.set_ylabel('$h_i/D_0$',labelpad=1)
 ax.set_title(('(c) RR: measured opposing head motion'if i==0 else '(d) RL: same-video head transport'),loc='left',pad=5)
 ax.legend(frameon=False,ncol=2,handlelength=1.,loc='lower right'if i==0 else 'center right',columnspacing=.8)
 if i==0:ax.axvspan(10,307/30,color='#E5EFF0',zorder=-2);ax.set_ylim(0,.48)
 else:ax.set_ylim(-.025,.82)
 ymax=ax.get_ylim()[1]
 for state,k in zip(spec['states'],spec['ks']):
  rr=obs.loc[obs.frame==k].iloc[0]
  if window[0]<=rr.time_s<=window[1]:
   ax.axvline(rr.time_s,color=GREY,ls=':',lw=.55,zorder=-1);ax.text(rr.time_s,ymax*.95,state,ha='center',va='top',fontsize=9)
fig.text(.047,.027,'Four observed programs: RR–TcBr lower only; RR–TrBc lower→upper with reclosure;\nRL–TcBr lower→both; RL–TrBc lower only. Full four-case comparisons remain in SI.',fontsize=9,ha='left',va='center')
outside=save(fig,'Figure_10_Shape_Sequence')

# Supplemental multislit actual-frame atlas; no curve or model silhouette substitute.
atlas_specs=[{'case':'3slit_4','sub':'02_N3_boundary_and_transfer','title':'(a) N3 case 4: RLR–TrBc','ks':[0,200,500,900]},
 {'case':'4slit_14','sub':'03_N4_boundary_and_modes','title':'(b) N4 case 14: O5–CC','ks':[0,300,600,900]}]
fig=plt.figure(figsize=(180/25.4,170/25.4))
for i,spec in enumerate(atlas_specs):
 folder=CANON/spec['sub']/spec['case'];video=folder/'video/raw.mp4';summ=json.loads(register(folder/'tracking/case_summary.json','registered case identity and image scale').read_text());track=read(folder/'tracking/tracking_x_vs_u2.csv','raw multislit marker/clock tracking');n=summ['marker_count']
 preload(video,spec['ks'])
 crop=[180,130,540,640];bottom=.545 if i==0 else .070
 for j,k in enumerate(spec['ks']):
  if k==0:heads=summ['initial_markers_px_top_to_bottom']
  else:
   r=track.loc[track.frame==k].iloc[0];heads=[[float(r[f'P{p}_x_px_raw']),float(r[f'P{p}_y_px_raw'])]for p in range(1,n+1)]
  ax,row=raw_panel(fig,[.047+j*.238,bottom,.215,.340],video,spec['case'],k,crop,heads,chr(65+i*4+j),'Reference'if k==0 else 'Loading',bar_px=5/summ['mm_per_pixel']if j==0 else None,bar_label='5 mm'if j==0 else None)
  row.update({'figure':'Supplement_Experimental_Multislit_Frame_Atlas','head_order':'bottom to top h1..hn; camera P1..Pn top to bottom','architecture':summ['architecture'],'boundary':summ['bc_code'],'image_mm_per_pixel_existing':summ['mm_per_pixel']})
 fig.text(.047,bottom+.410,spec['title'],fontsize=10,ha='left')
fig.text(.047,.023,'Actual acquired frames at source times; continuous loading, not held equilibrium endpoints.\nMarkers identify physical heads, not mouth gaps or calculated eigenvectors.',fontsize=9,va='center')
outside_atlas=save(fig,'Supplement_Experimental_Multislit_Frame_Atlas')

# Preserve usable original videos, without re-encoding or animation.
links=[]
for spec in N2+atlas_specs:
 if 'video'in spec:src=spec['video']
 else:src=CANON/spec['sub']/spec['case']/'video/raw.mp4'
 src=register(src,'raw experimental video');dst=VIDEOS/f'{spec["case"]}_real_experiment.mp4'
 source_hash=SOURCES[str(src.resolve())]['sha256']
 if not dst.exists() or hashlib.sha256(dst.read_bytes()).hexdigest()!=source_hash:shutil.copy2(src,dst)
 movie_id={'EXP_RR_TrBc':'M2','EXP_RL_TcBr':'M3','3slit_4':'M4','4slit_14':'M5'}[spec['case']]
 alias=VIDEOS/f'Movie_{movie_id}_{spec["case"]}_Real_Experiment.mp4'
 if not alias.exists() or hashlib.sha256(alias.read_bytes()).hexdigest()!=source_hash:shutil.copy2(src,alias)
 links.append({'movie_id':movie_id,'case':spec['case'],'original':str(src),'usable_copy':str(alias),'legacy_copy':str(dst),'meaning':'unaltered actual acquired experiment, native video clock','analytical_animation':False,'sha256':hashlib.sha256(alias.read_bytes()).hexdigest()})
captions={
 'Figure_10_Shape_Sequence':'Actual two-slit experimental opening programs. (a) RR–TrBc raw frames A–D show the reference, lower opening, the acquired rapid transition, and upper opening with visible lower reclosure. Frame C retains the recorded motion blur. (b) RL–TcBr frames E–H show lower opening followed by both open slits under continued compression. The physical head marks are h1 (lower) and h2 (upper); T and B mark the upper and lower grips. All images retain their source aspect ratio and use the same crop within a movie. Scale bars span half of the initial image-plane head separation D0 and do not imply an independently established print scale. (c,d) Unsmoothed grip-relative head histories use the same video clock as their corresponding frames; the letters locate the actual sampled frames. The RR panel resolves B–D over 0.233 s; A is the initial reference outside that close-up window. Head increments during this interval are +0.240D0 for h2 and −0.099D0 for h1, while both total displacements remain positive. No synchronized machine-force history or held endpoint is inferred. Visible contact-state changes are read from the images; head transport is not slit aperture. The four-case note preserves the observed programmes, while the complete analytical/FEM/experimental comparisons and independent machine-force records remain in SI.',
 'Supplement_Experimental_Multislit_Frame_Atlas':'Original experimental frame sequences for (a) three-slit case4, registered RLR–TrBc, and (b) four-slit case14, registered O5–CC. Source frame indices k and native video times are printed above every frame. Physical head marks hi are numbered from bottom to top; they are distinct from mouth coordinates, aperture and calculated instability modes. The 5mm bars use the existing image scale registered through grip motion for each original trial, not a new calibration. Only decoding and cropping are applied; specimen contours, motion blur, background and lighting are preserved. Frames after the reference depict continued loading, not independently held equilibria. These shapes illustrate the registered experimental trajectories and do not establish a full multislit bifurcation match or a static snap-back branch.'}
(OUT/'captions_EN_shape_experiment.json').write_text(json.dumps(captions,indent=2,ensure_ascii=False),encoding='utf-8')
short_caption='Experimental opening programs from actual video frames. (a) RR–TrBc states A–D show the reference, lower opening, rapid motion, and upper opening with visible lower reclosure. Recorded motion blur is retained in C. (b) RL–TcBr states E–H show lower opening followed by both slits open. Physical heads h1 and h2 are numbered bottom to top; T/B mark the grips. Crops retain native aspect ratio. Scale bars span 0.5 of the initial image-plane head separation D0; an independently known print scale is not implied. (c,d) Unsmoothed, grip-relative head transport uses the same video clock as the labelled frames. The RR close-up covers B–D; A is the initial reference. In 0.233 s, h2 advances by 0.240D0 and h1 retracts by 0.099D0, with both total displacements still positive. Images establish visible opening/reclosure; head transport is not aperture. All displayed states occur during continued loading, without a held endpoint or synchronized machine-force inference. The four observed programs are summarized below; complete numerical comparisons and separate force records remain in SI. Movies M2/M3 are unaltered RR–TrBc/RL–TcBr experiments.'
(OUT/'captions_EN_shape_experiment_main_short.json').write_text(json.dumps({'Figure_10_Shape_Sequence':short_caption,'words':len(short_caption.split())},indent=2),encoding='utf-8')
pd.DataFrame(ARRAYS).to_csv(OUT/'Data/EXPERIMENT_SHAPE_TRACE_ARRAYS.csv',index=False)
(OUT/'Data/EXPERIMENT_SHAPE_FRAME_MANIFEST.json').write_text(json.dumps({'figures':{'Figure_10_Shape_Sequence':{'size_mm':[180,178],'raw_frames':8,'curve_panels':2,'outside_canvas_fig_text':outside},'Supplement_Experimental_Multislit_Frame_Atlas':{'size_mm':[180,170],'raw_frames':8,'outside_canvas_fig_text':outside_atlas}},'sources':list(SOURCES.values()),'frames':FRAMES,'videos':links,'assets':ASSETS,'decoder_metadata':VIDEO_META,'scope':'No solver, material fit, temporal alignment to machine force, smoothing, image synthesis or contour deformation.'},indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({'raw_frames':len(FRAMES),'curve_observations':len(ARRAYS),'videos_copied':len(links),'main_outside_text':outside,'atlas_outside_text':outside_atlas}))
