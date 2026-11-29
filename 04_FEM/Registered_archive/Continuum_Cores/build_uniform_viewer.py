from pathlib import Path
import json,html
import numpy as np
from shapely.geometry import Polygon
ROOT=Path(__file__).resolve().parent;data=json.loads((ROOT/'UNIFORM_RESULTS.json').read_text());cases=data['cases'];groups={}
for a in data['manifest']['axes']:groups.setdefault(a['case_id'],[]).append(a['axis']+' = '+str(a['value']))
packed=[]
for cid,d in cases.items():
    folder=ROOT/d['source_directory']
    if not (folder/'states.npz').exists():continue
    mesh=np.load(folder/'mesh.npz');X,C=mesh['X'],mesh['C'];states=np.load(folder/'states.npz')['U'];cnt={};adj={}
    for c in C:
        for i in range(3):
            key=tuple(sorted((int(c[i]),int(c[(i+1)%3]))));cnt[key]=cnt.get(key,0)+1
    for (a,b),v in cnt.items():
        if v==1:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
    start=min(adj);order=[start];prev=-1;cur=start
    for _ in range(len(adj)+1):
        nxt=next(a for a in adj[cur] if a!=prev)
        if nxt==start:break
        order.append(nxt);prev,cur=cur,nxt
    fullrows=d['curve'][:len(states)];p=d['parameters'];keep=set(range(0,len(states),2));keep.add(len(states)-1)
    for ev in d['summary']['jump_candidates']+d['summary'].get('state_transitions',[]):
        keep.update(k for k in range(ev['frame']-2,ev['frame']+3) if 0<=k<len(states))
    ids=sorted(keep);rows=[fullrows[k] for k in ids];xy=[]
    for k in ids:
        poly=Polygon(X[order]+states[k,order]).simplify(.003,preserve_topology=True)
        xy.append(np.asarray(poly.exterior.coords[:-1]).round(3).tolist())
    name=f"N{len(p['gaps'])} {p['sides']} | "+' / '.join(groups[cid])
    packed.append(dict(id=cid,name=name,parameters=p,summary=d['summary'],shape=xy,eps=[r['strain'] for r in rows],ap=[r['normal_gaps'] for r in rows],force=[r['force'] for r in rows],xslit=[r['x_slit'] for r in rows]))
payload=json.dumps(packed,separators=(',',':'),ensure_ascii=False)
stationary=[]
for s in json.loads((ROOT/'ALL_SELECTOR_CERTIFICATES.json').read_text()):
    folder=ROOT/s['channel_directory'];roots=json.loads((folder/'roots.json').read_text());chosen=[]
    for label,idx in [('A',0),('S',1),('B',0)]:
        candidates=[(i,r) for i,r in enumerate(roots) if r['index']==idx and (not chosen or r['q']>chosen[-1][1]['q']+1e-5)]
        chosen.append(min(candidates,key=lambda a:a[1]['q']))
    shapes=[];centers=[]
    for i,r in chosen:
        ar=np.load(folder/f'root_{i+1}.npz');xx=ar['X']+ar['U'];C=ar['C'];cnt={};adj={}
        for c in C:
            for j in range(3):
                e=tuple(sorted((int(c[j]),int(c[(j+1)%3]))));cnt[e]=cnt.get(e,0)+1
        for (a,b),v in cnt.items():
            if v==1:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
        start=min(adj);order=[start];prev=-1;cur=start
        for _ in range(len(adj)+1):
            nxt=next(a for a in adj[cur] if a!=prev)
            if nxt==start:break
            order.append(nxt);prev,cur=cur,nxt
        shapes.append(xx[order].round(5).tolist());cent=xx[ar['mouth'][s['site']-1]].mean(axis=0);cent[0]+=(1 if s['parameters']['sides'][s['site']-1]=='L' else -1)*s['parameters']['cut_ratio']*s['parameters']['W']/2;centers.append(cent.tolist())
    stationary.append(dict(site=s['site'],strain=s['compression']/s['parameters']['H'],shape=shapes,center=centers,apertures=[r['normal_gaps'][s['site']-1] for i,r in chosen]))
total=len(cases);done=sum(d['summary']['completed'] for d in cases.values())
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>等宽多 slit 梁的失稳选择与开启序列</title>
<style>body{font-family:Segoe UI,Microsoft YaHei,sans-serif;max-width:1160px;margin:42px auto;padding:0 24px;color:#23333d;line-height:1.8;background:#fafbfc}h1{font-size:30px;line-height:1.4;color:#14252e}h2{margin-top:42px;font-size:23px;color:#14252e}p{max-width:1000px}figure{margin:24px 0 36px}img{width:100%;background:white}figcaption{font-size:14px;color:#53616a;line-height:1.6;margin-top:10px}.eq{font-family:Cambria Math,Times New Roman,serif;font-size:22px;text-align:center;margin:20px 0}a{color:#145b8a}select{width:100%;font:inherit;padding:10px;background:white;border:1px solid #abb8c0}input[type=range]{width:80%}button{font:inherit;padding:7px 18px;border:1px solid #abb8c0;background:white;cursor:pointer}canvas{width:100%;height:auto;background:white}.plots{display:grid;grid-template-columns:1fr 2fr;gap:18px}#info{min-height:80px;font-size:14px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:8px;border-bottom:1px solid #d8e0e5;text-align:left}th{background:#eef2f4}@media(max-width:700px){.plots{grid-template-columns:1fr}body{padding:0 12px}}</style>
<h1>等宽多 slit 梁中的失稳选择与开启序列</h1>
<p>沿同一条初始中心线保持等宽，去掉端部加厚与边缘突出后，局部 slit 的开启仍可由连续体变形与接触约束产生。本文采用同一个二维平面应力能量模型，分别改变 slit gap、夹持范围、slit 位置及 L/R 开口组合，比较首先开启的位置、后续序列与过渡能垒。共完成 <strong>__COUNT__</strong> 个不同构形的加载路径，计算区间为 U/H = 0–12%。</p>
<p><a href="Manuscripts/Uniform_Multislit_Results_EN_20261012.docx">英文论文 Results 与方法正文</a> · <a href="UNIFORM_RESULTS.json">全部参数与曲线数据</a> · <a href="UNIFORM_STATIONARY_CERTIFICATE.json">源态／鞍点／终态证据</a></p>
<h2>等宽几何与可归一化参数</h2>
<p>“等宽”指初始梁两条外边界沿中心线法向的距离始终为 W，并不要求中心线为直线。这里固定 H = 80 mm、W = 6.4 mm、D/W = 0.85、头部圆孔半径 r/W = 0.10，切口轴线保持水平。中心线由原有几何的整体走向平滑拟合；每个参数系列使用完全相同的中心线。S1、S2、S3 从下往上编号，L/R 表示嘴部朝左／右。</p>
<div class="eq">r±(z) = r₀(z) ± (W/2)n₀(z)</div>
<figure><img src="Figures/Uniform_Geometry_Comparison.png"><figcaption>图 1　灰色为此前轮廓，橙色为等宽重建。末端不再突出。右侧为同一几何规则生成的 2、3、4 slit 梁。</figcaption></figure>
<h2>截面变形、slit aperture 与反力同步表征</h2>
<p>三 slit 基准 LLL 构形先发生中间 slit 的单独开启。减小加载步长后，这次突跳位于 U/H = 2.80–2.85%；接触刚度加倍后区间相同，较细网格给出 2.75–2.80%。中间 slit 开启后，两侧 slit 在所考察区间内仍保持闭合。x<sub>slit</sub>–RF2 曲线继续保留，用来展示各高度的侧移与整体反力之间的耦合；“哪个 slit 打开”则由法向开口量和真实变形共同判断。</p>
<figure><img src="Figures/Figure_U2_Uniform_Opening.png"><figcaption>图 2　开口量、x<sub>slit</sub>–RF2 和同尺度截面变形。法向开口量与两标记点的欧氏距离分开保存，避免把接触面的相对滑动当成打开。</figcaption></figure>
<h2>在同一个压缩量下理解 A、S、B</h2>
<p>A、S、B 是同一边界位移下的三种平衡解。A 是加载路径当前所在的稳定源态，B 是 slit 打开后的另一个稳定态；S 是连接两者的过渡构形，存在一个不稳定方向。它们可以在同一个 U 下共存，但一件试样在某一时刻只处于其中一个构形。图 3 中三者由同一个有限元能量泛函求得，没有给 slit 人工指定双稳态势能。</p>
<div class="eq">Φᵢ(qᵢ; U) = E(u*(qᵢ,U)),　Qᵢ = ∂Φᵢ/∂qᵢ</div>
<p>控制一个 slit 的嘴部相对位移 qᵢ 时，其余所有自由度都继续平衡，包括邻近 slit。无外加嘴部力的状态要求 Qᵢ = 0。随后检查完整自由切线矩阵的负方向数：A 为 0，S 为 1，B 为 0，而不只是看单条能量曲线的曲率。</p>
<figure><img src="Figures/Figure_U3_Uniform_Landscape.png"><figcaption>图 3　在 U/H = 2.8% 下，中间 slit 的 A、S、B 开口分别为 0.0920、0.1528、2.5856 mm。全自由切线的负方向数为 0、1、0。小图放大了越过 S 的能垒，能量密度图比较同一 U 下 B 与 A，红色为储能、蓝色为释放。</figcaption></figure>
<p>这一构形的势垒 E(S)−E(A) 为 6.53 nJ，A 与 B 的弹性能量差为 5.40 μJ。前者回答“离开源态要跨过多高的障碍”，后者回答“到达另一稳定态后有多少弹性能量可释放”。能量图保留了空间分布，不能把两者混同为力–位移曲线下面积，也不能直接称为耗散或动能。</p>
<p>三个首开构形都已找到 A／S／B，完整自由切线的负方向数均为 0／1／0。下面可以分别查看三种构形及局部放大；同一行的 A、S、B 具有完全相同的端部压缩量。</p><select id="channel"><option value="0">S1 首开构形　LRR</option><option value="1" selected>S2 首开构形　LLL</option><option value="2">S3 首开构形　RRL</option></select><canvas id="stationary" width="1140" height="730"></canvas>
<h2>参数图与开启序列</h2>
<p>下图的颜色表示哪些 slit 的法向开口量已超过各自初始 gap 加 0.05W。它包含连续张开、闭合与持续开启；出现颜色变化不自动等于 snapping。另行标记的跳变候选要求同一步内开口增量超过 0.10W，且反力下降超过 2%。参数图的每一行是实际计算值，没有插值成未验证的连续相界。</p>
<figure><img src="Figures/Figure_U4_Parameter_Maps.png"><figcaption>图 4　gap、边界、位置和开口方向的参数–压缩量图。边界系列固定夹持总长为 0.05H；位置系列只移动中间 slit。所有变量均有明确的归一化定义。</figcaption></figure>
<figure><img src="Figures/Figure_U5_Opening_Sequences.png"><figcaption>图 5　各 L/R 开口组合的加载路径。2 slit 和 3 slit 的全部组合均被计算，4 slit 展示四个指定组合。彩色填充高度表示正的开口增量除以 W，显示上限为 0.9。固定弯曲中心线下，L/R 交换不构成同一几何的镜像对称。</figcaption></figure>
__SELECTOR_SECTION__
<h2>逐个构形查看实际变形</h2>
<p>下拉菜单选择构形，滑动压缩量或播放。左侧显示真实比例的变形边界；右侧同步显示各 slit 法向开口量、上端反力与当前帧。每条曲线来自保存的连续体平衡解。预览保留全部事件附近帧、其余隔帧显示，边界简化误差不超过 0.003 mm；完整数值保留在原始数据中。</p>
<select id="choice"></select><p><button id="play">播放</button> <input id="step" type="range" min="0" max="60" value="0"> <strong id="frame"></strong></p><div class="plots"><canvas id="shape" width="440" height="740"></canvas><canvas id="curves" width="780" height="740"></canvas></div><p id="info"></p>
<h2>力学解释与证据范围</h2>
<p>单个 slit 的势垒取决于整个梁如何松弛，而不仅是局部 gap。源态失稳或势垒消失决定加载分支何时无法继续；一个给定压缩量下的最低势垒不能单独保证实际先开启的位置。每次开启后都需要从新的源态重新计算剩余通道，不能把初始构形的几个临界值排序就当成完整序列。</p>
<p>本节给出二维连续体离散模型的数值结果、材料与接触导数验证、以及选定网格／步长／接触刚度控制。完整自由切线与条件松弛均在同一个模型内计算。实际动态落入哪个分支、阻尼影响及独立实验对照不由这些准静态曲线确定。此前 27 组实验的全路径匹配也不等同于本节的新参数研究。</p>
<script>const all=__DATA__;const colors=['#246ba8','#df7832','#32926f','#9166ad'];const select=document.getElementById('choice'),slider=document.getElementById('step');let timer=null;all.forEach((d,i)=>{let o=document.createElement('option');o.value=i;o.textContent=d.name;select.appendChild(o)});function line(ctx,xs,ys,X,Y,col){ctx.beginPath();xs.forEach((x,i)=>i?ctx.lineTo(X(x),Y(ys[i])):ctx.moveTo(X(x),Y(ys[i])));ctx.strokeStyle=col;ctx.lineWidth=2.3;ctx.stroke()}
function draw(){let d=all[+select.value],k=Math.min(+slider.value,d.shape.length-1);slider.max=d.shape.length-1;let ctx=document.getElementById('shape').getContext('2d');ctx.clearRect(0,0,440,740);let xy=d.shape[k],xmin=Math.min(-25,...xy.map(p=>p[0])),xmax=Math.max(10,...xy.map(p=>p[0])),scale=Math.min(340/(xmax-xmin),650/80),X=x=>220+(x-(xmin+xmax)/2)*scale,Y=y=>700-y*scale;ctx.beginPath();xy.forEach((p,i)=>i?ctx.lineTo(X(p[0]),Y(p[1])):ctx.moveTo(X(p[0]),Y(p[1])));ctx.closePath();ctx.fillStyle='#cad7dd';ctx.fill();ctx.strokeStyle='#304854';ctx.lineWidth=1.3;ctx.stroke();ctx.font='18px Segoe UI';ctx.fillStyle='#23333d';ctx.fillText('真实变形　U/H = '+(d.eps[k]*100).toFixed(2)+'%',20,30);ctx.beginPath();ctx.moveTo(30,720);ctx.lineTo(30+10*scale,720);ctx.stroke();ctx.font='14px Segoe UI';ctx.fillText('10 mm',35,710);
let c=document.getElementById('curves').getContext('2d');c.clearRect(0,0,780,740);let eps=d.eps.map(e=>100*e);function chart(top,height,title,ylabel,series,cols){let left=86,right=748,bottom=top+height;let flat=series.flat(),lo=Math.min(0,...flat),hi=Math.max(...flat);if(hi-lo<.01)hi=lo+.01;let pad=(hi-lo)*.08;lo-=pad;hi+=pad;let XX=x=>left+x/12*(right-left),YY=y=>bottom-(y-lo)/(hi-lo)*height;c.strokeStyle='#aab7bf';c.lineWidth=1;c.beginPath();c.moveTo(left,top);c.lineTo(left,bottom);c.lineTo(right,bottom);c.stroke();c.fillStyle='#23333d';c.font='18px Segoe UI';c.fillText(title,left,top-18);c.font='13px Segoe UI';for(let i=0;i<=4;i++){let v=lo+(hi-lo)*i/4;c.fillText(v.toFixed(3),20,YY(v)+4)}for(let e=0;e<=12;e+=2)c.fillText(e,XX(e)-4,bottom+22);series.forEach((s,i)=>line(c,eps,s,XX,YY,cols[i]));c.strokeStyle='#273c4a';c.setLineDash([4,4]);c.beginPath();c.moveTo(XX(eps[k]),top);c.lineTo(XX(eps[k]),bottom);c.stroke();c.setLineDash([]);c.fillText(ylabel,left,top+18);return [XX,YY]}
let series=d.parameters.gaps.map((_,i)=>d.ap.map(a=>a[i]/d.parameters.W));chart(60,250,'各 slit 的法向开口量','aperture / W',series,colors);chart(425,240,'上端反力','RF2 magnitude (N)',[d.force],['#324e5e']);colors.slice(0,series.length).forEach((col,i)=>{c.fillStyle=col;c.font='16px Segoe UI';c.fillText('S'+(i+1),100+i*90,362)});c.fillStyle='#23333d';c.fillText('压缩量 U/H (%)',345,720);document.getElementById('frame').textContent=k+' / '+(d.shape.length-1);let jump=d.summary.jump_candidates.map(j=>j.sites.map(i=>'S'+i).join('+')+'：'+(j.strain_lo*100).toFixed(2)+'–'+(j.strain_hi*100).toFixed(2)+'%').join('；');document.getElementById('info').textContent='g/W = '+d.parameters.gaps.map(g=>(g/d.parameters.W).toFixed(4)).join(', ')+'；y/H = '+d.parameters.positions.join(', ')+'；cB/H = '+d.parameters.clamp_bottom+'，cT/H = '+d.parameters.clamp_top+'。反力下降伴随明显开口跳变：'+(jump||'本计算区间未检出')+'。';}
select.onchange=()=>{slider.value=0;draw()};slider.oninput=draw;document.getElementById('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;document.getElementById('play').textContent='播放'}else{document.getElementById('play').textContent='暂停';timer=setInterval(()=>{slider.value=(+slider.value+1)%(+slider.max+1);draw()},140)}};draw();</script></html>'''
selector=''
if (ROOT/'Figures/Figure_U6_Position_Selectors.png').exists():selector='<h2>分别让三个 slit 单独先开启</h2><p>保持等宽截面，S2 使用 LLL 基准；在 LRR 组合中只移动 S1，或在 RRL 组合中只移动 S3，可改变首先开启的位置。下图同时给出几何、完整开口量曲线及位置参数趋势；这些构形不依赖边缘加厚。</p><figure><img src="Figures/Figure_U6_Position_Selectors.png"><figcaption>图 6　独立位置控制产生的单 slit 首开构形。字母从下往上读取，位置均按 H 归一化。灰色背景为该位置系列的对照。</figcaption></figure>'
extra='''<script>const channels=__STATIONARY__;function drawStates(){let d=channels[+document.getElementById('channel').value],c=document.getElementById('stationary').getContext('2d');c.clearRect(0,0,1140,730);let names=['A　稳定源态','S　单负方向鞍点','B　稳定终态'];d.shape.forEach((pts,i)=>{let base=380*i;c.fillStyle='#23333d';c.font='22px Microsoft YaHei';c.fillText(names[i],base+75,32);c.font='15px Segoe UI';c.fillText('U/H = '+(100*d.strain).toFixed(2)+'%　aperture = '+d.apertures[i].toFixed(3)+' mm',base+35,60);function polygon(scale,cx,cy,xmid,ymid){c.beginPath();pts.forEach((p,j)=>j?c.lineTo(cx+(p[0]-xmid)*scale,cy-(p[1]-ymid)*scale):c.moveTo(cx+(p[0]-xmid)*scale,cy-(p[1]-ymid)*scale));c.closePath();c.fillStyle='#cad7dd';c.fill();c.strokeStyle='#304854';c.lineWidth=1;c.stroke()}polygon(5.15,base+190,490,-8,0);c.save();c.beginPath();c.rect(base+30,535,320,160);c.clip();polygon(31,base+190,615,d.center[i][0],d.center[i][1]);c.restore();c.strokeStyle='#d0d9de';c.strokeRect(base+30,535,320,160);c.fillStyle='#23333d';c.font='16px Microsoft YaHei';c.fillText('目标 slit 局部放大',base+110,720)})}document.getElementById('channel').onchange=drawStates;drawStates();</script>'''.replace('__STATIONARY__',json.dumps(stationary,separators=(',',':')))
page=page.replace('__COUNT__',f'{done}/{total}').replace('__SELECTOR_SECTION__',selector).replace('__DATA__',payload).replace('</html>',extra+'</html>')
(ROOT/'Uniform_Multislit_Results_CN.html').write_text(page,encoding='utf-8');print('Saved viewer',len(packed),'cases',len(page)/1e6,'MB')
