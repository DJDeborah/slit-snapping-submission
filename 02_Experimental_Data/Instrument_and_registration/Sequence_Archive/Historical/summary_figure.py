import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
BASE=Path(__file__).resolve().parent
cases=json.loads((BASE/'CASE_RESULTS.json').read_text(encoding='utf-8'))['cases']
W,H=1900,1800
im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
big=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',34)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
d.text((35,25),'24 historical recordings: aperture sequence and rapid-event evidence',font=big,fill='#183334')
d.text((35,76),'S1 = physical initial bottom. Pre-open onset is censored. Braces = internal order unresolved.',font=font,fill='#465d5b')
xs=[35,355,440,1110,1620];heads=['Case / cohort','N','Resolved opening sequence','Rapid aperture event','Scope']
for x,t in zip(xs,heads):d.text((x,128),t,font=font,fill='#153b3a')
for i,c in enumerate(cases):
 y=172+i*62
 if i%2==0:d.rectangle((25,y-2,W-25,y+59),fill='#f1f6f4')
 label=c['case_id'];cohort='asym. N2' if i<4 else ('June CC' if i<12 else 'earlier N'+str(c['n_slits']))
 d.text((xs[0],y),label,font=font,fill='#152e2d');d.text((xs[0],y+27),cohort,font=small,fill='#64807a')
 d.text((xs[1],y+8),str(c['n_slits']),font=font,fill='#233e3a')
 sequence=c['opening_sequence']
 # Explicit bounded concise labels to avoid line truncation in the overview.
 sequence=sequence.replace('No developed slit aperture resolved','No developed aperture resolved').replace('Small initial S2 mouth narrows; ','Initial S2 narrows; ').replace('Aperture order unresolved; continuous bending dominates','Order unresolved; continuous bending').replace('S2 initially small-open; S2 amplifies; S1 unresolved','Initial S2 open; S2 grows; S1 unresolved').replace('S2 initially open; S2 amplifies; S1 unresolved','Initial S2 open; S2 grows; S1 unresolved')
 d.text((xs[2],y+8),sequence,font=font,fill='#153b3a')
 rapid=any(e['event_type'].startswith('rapid') for e in c['events'])
 d.text((xs[3],y+8),'Resolved candidate' if rapid else 'Not established',font=font,fill='#a84225' if rapid else '#697a75')
 d.text((xs[4],y+8),'End-censored' if c['case_id']=='5b91fea212' else ('Uncertain aperture' if c['opening_confidence']=='low' else 'Qualitative'),font=font,fill='#a84225' if c['case_id']=='5b91fea212' else '#4a6860')
d.text((35,1690),'43,667 / 43,667 frames decoded. No historical synchronized force/slit clock; no critical load assigned.',font=font,fill='#183b35')
d.text((35,1728),'Three strong rapid redistribution candidates: RR-TrBc, 5e2cc92d07, c18f187160. These are not equilibrium stability certificates.',font=small,fill='#795a3d')
im.save(BASE/'HISTORICAL_SEQUENCE_SUMMARY.png')
(BASE/'HISTORICAL_NOTES_CN.txt').write_text('历史正式实验覆盖：24 / 24 份去重原始视频；43,667 / 43,667 帧完整顺序解码。\n\n三类信息必须分别保留：切缝初始已有开口、后续可见开口发展、短时快速重分配。上方蓝色或黑色测点整体运动不等于切缝开口。S1 为初始安装状态的最下方切缝。\n\n双缝 RR-TrBc 有明确的下缝先开、上缝快速打开与下缝闭回的切换；RL-TcBr 是下缝先开再两缝同时保持开口；另外两个不对称边界双缝视频主要下缝开。\n\nJune16 八组均为物理双缝，保留 s/t 原始身份，不强行改为 RR/RL。s1、t1、t2、t3 的上缝在影片起点已有不同程度的开口，真实首次开启时刻被截断；后续只比较放大和下缝发展。s3 表现为连续曲率变化，嘴部不能可靠分辨，不能据测点位移补成 snapping。\n\n早期三缝已有 RRR / RLR / RLL / RRL 架构登记，但可用 CC FEM 使用后来两端增连接段的参考几何，不能作为原始试样精确边值问题的定量验证。七份早期四缝未逐一登记几何和夹持范围；保留物理上、下位置，模糊口部使用问号，不能把第五个涂画测点当作第五条 slit。\n\n5e2cc92d07 与 c18f187160 存在短帧窗口内的多缝重分配，窗口内部因果先后未分辨。5b91fea212 只持续 8.70 秒，保留已观察到的中缝、下缝发展，并明确末端截断。\n\n全部事件时间仅为原片帧 / 30 fps。双缝只有独立的力截图，June8 的历史时长比例配对未验证，早期多缝无同步载荷。因此本次没有给历史实验捏造临界压缩量或临界力；快速视频事件也不是 Hessian 失稳证书。\n\n早期 MP4 的 OpenCV 随机定位可返回与请求帧号不符的图像，本次证据图均改用从零开始顺序解码索引；SEQUENTIAL_PROOF_QA.json 给出末帧覆盖。\n',encoding='utf-8')
