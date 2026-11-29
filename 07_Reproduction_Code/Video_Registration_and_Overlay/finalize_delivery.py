from overlay_core import *
from PIL import ImageOps
import subprocess,shutil,csv,hashlib,html
FF=r'F:\Program Files\ffmpeg-8.0.1-essentials_build\bin\ffmpeg.exe'
CS=read(R/'Data/configs.json')

def movies():
 out=R/'Videos';out.mkdir(exist_ok=True);ledger=[];results=[]
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',21)
 for c in CS:
  cap=cv2.VideoCapture(c['source']);path=out/(c['id']+'_AB.mp4')
  cmd=[FF,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-an','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-threads','2','-movflags','+faststart',str(path)]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=0x08000000)
  k=0
  def put(fr,j,hold=False):
   nonlocal k
   canvas=Image.new('RGB',(1280,720),'white');dr=ImageDraw.Draw(canvas)
   dr.text((26,13),c['title'],font=font,fill='black');dr.text((170,52),'A  Geometric outline',font=small,fill='black');dr.text((810,52),'B  Slit marks only',font=small,fill='black')
   if hold:
    ims=[Image.open(R/v/'Frames'/f'{c["id"]}_f{fr:06d}_overlay.png') for v in ['A_Outline','B_Slit_Only']]
   else:
    cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,im=cap.read();assert ok;(x0,y0,x1,y1)=c['crop'];im=im[y0:y1,x0:x1]
    if c['kind']=='two':im=cv2.rotate(im,cv2.ROTATE_180)
    pi=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));ims=[pi,pi.copy()]
   for col,im in enumerate(ims):
    im.thumbnail((610,566),Image.Resampling.LANCZOS);canvas.paste(im,(col*640+(640-im.width)//2,91+(566-im.height)//2))
   status=f'Observed state {j+1} (held)' if hold else 'Original video transition'
   dr.text((30,681),f'{status}   |   source frame {fr}   |   t = {fr/30:.3f} s',font=small,fill='black')
   repeats=25 if hold else 1
   raw=canvas.tobytes()
   for _ in range(repeats):proc.stdin.write(raw);ledger.append(dict(case=c['id'],output_frame=k,source_frame=fr,source_time_s=fr/30,held=hold,state=j+1 if hold else '',annotation='A/B overlay' if hold else 'unmodified transition'));k+=1
  previous=None
  for j,fr in enumerate(c['frames']):
   if previous is not None and 1<fr-previous<=90:
    for mid in range(previous+1,fr):put(mid,j,False)
   put(fr,j,True);previous=fr
  proc.stdin.close();err=proc.stderr.read().decode('utf8',errors='replace');code=proc.wait();assert code==0,err;cap.release()
  test=cv2.VideoCapture(str(path));nf=int(test.get(cv2.CAP_PROP_FRAME_COUNT));assert nf==k;(ok,im)=test.read();assert ok and im.std()>10;test.release()
  results.append(dict(case=c['id'],file=str(path),frames=k,duration_s=k/30,source_video=c['source'],scope='Numbered annotated holds and native transition intervals of <=90 frames; larger loading intervals are cut. No synthetic intermediate contours.'))
  print('VIDEO',c['id'],k,flush=True)
 pd.DataFrame(ledger).to_csv(R/'Data/video_frame_provenance.csv',index=False);(R/'Data/video_registry.json').write_text(json.dumps(results,indent=2))

def index_and_audit():
 reg=read(R/'A_Outline/Data/figure_registry.json');A=pd.read_csv(R/'A_Outline/Data/all_frame_force_correspondence.csv');Bv=pd.read_csv(R/'B_Slit_Only/Data/all_frame_force_correspondence.csv')
 pd.testing.assert_frame_equal(A,Bv,check_exact=True);assert len(reg)==13 and len(A)==66
 assert set(A.case)=={c['id'] for c in CS};assert A[A.case=='RR'].frame.max()==470;assert A[A.case=='RL'].frame.max()==410
 for v in ['A_Outline','B_Slit_Only']:
  for q in reg:
   for ext in ['png','svg']:assert (R/v/'Figures'/(q['figure']+'.'+ext)).stat().st_size>10000
 audit=dict(versions=['A_Outline','B_Slit_Only'],groups=13,selected_frames_per_version=66,coverage=dict(RR_RL=2,multistep_specimens=5,symmetry_representatives=6),frame_force_tables_identical=True,late_record_ends_excluded=True,source_pixels_preserved_outside_annotations=True,force_scope=dict(five='Machine F in N with existing video registration; sampled interval',two='Duration-only pairing, normalized archived load',symmetry='Archived native registration; force normalized per displayed window'),silhouette_scope='A: geometric guide to long edges; B: short site/face-direction guides. Neither is a quantitative aperture measurement.')
 (R/'Data/final_QA.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
 style='body{font:16px Arial,sans-serif;max-width:1500px;margin:auto;padding:28px;color:#20252b}h1{font-size:28px}h2{font-size:22px}button{font-size:16px;padding:10px 18px;margin-right:10px;cursor:pointer}nav{position:sticky;top:0;background:#fff;padding:12px 0;border-bottom:1px solid #ddd;z-index:2}img{width:100%;height:auto;border:1px solid #eee}section{margin:28px 0}summary{cursor:pointer;font-weight:600;padding:15px;background:#f4f5f6}a{color:#086b83}video{width:100%;max-height:650px}.hint{color:#555;line-height:1.65}.links{margin:10px 0}'
 h=f'<!doctype html><html lang="zh"><meta charset="utf-8"><title>实验视频叠线 A/B 对照</title><style>{style}</style><h1>实验视频叠线：A / B 两版</h1><p class="hint">A：规则条带轮廓。B：仅在 slit 处画短黑线。相同的 66 帧、S 标签与 F–U / F–x 对应数据，覆盖 RR/RL、五个多步试件和六个 symmetry 代表。以下默认显示 B。</p><nav><button onclick="setVersion(\'A_Outline\')">A 规则轮廓</button><button onclick="setVersion(\'B_Slit_Only\')">B 仅 slit</button><a href="Two_Versions_Experimental_Atlas.pdf">完整 A/B PDF</a> · <a href="README.md">范围与对应说明</a></nav>'
 groups=[('Main_RR_RL','RR / RL：早期形态与横向返回'),('Main_Multistep','Multistep check：逐次事件对应'),('Main_Symmetry_Six','Symmetry：六个实验代表')]
 def asset(name):
  return f'<div class="links"><a data-link="Figures/{name}.png" href="B_Slit_Only/Figures/{name}.png">高清 PNG</a> · <a data-link="Figures/{name}.svg" href="B_Slit_Only/Figures/{name}.svg">SVG</a></div><img loading="lazy" data-asset="Figures/{name}_preview.png" src="B_Slit_Only/Figures/{name}_preview.png">'
 for name,title in groups:h+=f'<section><h2>{title}</h2>'+asset(name)+'</section>'
 h+='<h2>逐组图版与视频对照</h2>'
 for q in reg:h+=f'<details><summary>{html.escape(q["title"])}</summary>'+asset(q['figure'])+f'<p>A/B 视频：描线关键帧定格，短过渡保留原始画面。</p><video controls preload="none" src="Videos/{q["id"]}_AB.mp4"></video></details>'
 h+='''<script>function setVersion(v){document.querySelectorAll('[data-asset]').forEach(x=>x.src=v+'/'+x.dataset.asset);document.querySelectorAll('[data-link]').forEach(x=>x.href=v+'/'+x.dataset.link);}</script></html>'''
 (R/'index.html').write_text(h,encoding='utf8')
 readme='''# 实验视频叠线：两版交付

A_Outline：按可见长边与拐角作规则几何描线；B_Slit_Only：只在 slit 位置标短黑线，保持原试件外轮廓不描。
两版使用完全相同的 66 个原视频帧、相同 S 标签和相同 F-U / F-x 数据。三组 Main_*.png / .svg 是可用于重新排主图的替换面板；逐组图册保留全部 13 组。未覆盖原已批准的 Main/SI 文档。

## 范围
- RR：只取到原帧 470，U_image 约 5.56 mm；RL：到帧 410，U_image 约 4.63 mm。均去掉上一版末期的大压缩构型。
- 多步：试件 1/4 保留单事件对照；试件 2 为 S4 -> S5 -> S1，试件 3 为 S4 -> S1，试件 5 为 S2 -> S1 -> S5。各组在最后一个相关事件之后立即收尾，不再用 U~14.8 mm 的末帧。
- Symmetry：A-F 六个独立实验各五帧，覆盖快速转变、逐渐开口与整体弯曲，均在 U<=5.01 mm 内。原论文六实验/十个对称输运的身份不变；本次新增形态均来自六个原实验。

## 对应含义
- 图 b 保留黑色 F-U 曲线；同一数字同时标记图像、F-U 和 F-x。
- 五缝 F 是机器反力（N）；U 是夹头行程。F-x 的 x 是所标同一墨点的横向位移，使用本次图像读数并作夹头背景漂移修正。灰色横线为 8 native px / 标定尺度的保守取点界，不是重复试验置信区间。事件虚线只连接实测端点，不补出模糊运动过程，也不是同 U 平衡跃迁。
- RR/RL 的视频/机器时钟只有既存的整段时长配对。因此点位是名义配对，不是新验证的精确同步；机器 U 与图像 U 分别标明。归一化分母是该机器完整记录峰值。
- Symmetry 使用存档原生配准；机器 load 列绝对单位未独立复核，因此只显示各截取窗口内的归一化 force，不与五缝 N 值混用。x_i/D0 沿用已登记的材料点观测。
- A 的轮廓和 B 的 slit 短线都是帮助定位真实图像几何的图示线，不用于定量孔口宽度、接触状态或应变测量；原画面为证据。

## 视频
13 个 A/B 并排 MP4。每个标号原帧停留约 0.83 s 供比较；间隔不超过 90 帧的阶段保留原始逐帧过渡，较长加载区间直接切到下一观察阶段。每帧显示原视频帧号/时间。过渡期间不插值生成轮廓。

## 数据与复现
Data/final_QA.json：组别、帧数和 A/B 力数据一致性检查。
Data/video_frame_provenance.csv：视频逐输出帧来源。
A_Outline/Data 与 B_Slit_Only/Data：相同帧力对应表。
Code：轮廓、slit 定位、绘图、视频与交付脚本。所有新输出保存在 F 盘，原视频与原 Main/SI 保留。
'''
 (R/'README.md').write_text(readme,encoding='utf8')
 print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=='__main__':movies();index_and_audit()
