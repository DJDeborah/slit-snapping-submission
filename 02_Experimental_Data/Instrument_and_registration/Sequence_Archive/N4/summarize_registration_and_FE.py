from pathlib import Path
import json,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(__file__).resolve().parent
FE=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/abaqus_four_slit_6orbit_3bc_partial_clamp_20260823')
reg={c['case_id']:c for c in json.loads((OUT/'INITIAL_GEOMETRY_REGISTRATION.json').read_text(encoding='utf8'))}
cases=json.loads((OUT/'CASE_RESULTS.json').read_text(encoding='utf8'));native={c['case_id']:c for c in json.loads((OUT.parent/'FEM_N4/N4_NATIVE_SEQUENCE_SUMMARY.json').read_text(encoding='utf8'))['cases']};rows=[]
for c in cases:
    r=reg[c['case_id']];top=r['candidate_fits'][0];margin=top['core_mask_iou']-r['declared_source_best_fit']['core_mask_iou']
    alternatives=[];seen=set()
    # Preserve all fits within .03 IoU of the best, plus bestfit per orbit within .06.
    for fit in r['candidate_fits']:
        if fit['core_mask_iou']<top['core_mask_iou']-.03:continue
        tag=(fit['orbit'],fit['transform'])
        if tag in seen:continue
        seen.add(tag);tr=fit['transform'];bc=c['archive_bc'];mapping={'S1':'S1','S2':'S2','S3':'S3','S4':'S4'}
        if tr=='whole 180 deg':
            bc={'TcBr':'TrBc','TrBc':'TcBr','CC':'CC'}[bc];mapping={'S1':'S4','S2':'S3','S3':'S2','S4':'S1'}
        job=f'F4_{fit["orbit"]}_{bc}'
        alternative=dict(orbit=fit['orbit'],transform=tr,initial_core_iou=fit['core_mask_iou'],marker_fit_rmse_px=fit['marker_fit_rmse_px'],candidate_job=job,candidate_odb=str(FE/'runs'/job/(job+'.odb')),native_slit_to_video_slit=mapping if tr in ['native','whole 180 deg'] else None,physical_bvp_status=('conditional whole-transform source hypothesis; end roles/shoulder side must still be registered' if tr in ['native','whole 180 deg'] else 'image-reflection candidate only; physical viewing/BVP registration unresolved'))
        alternatives.append(alternative)
    condition=('archive orbit inconsistent with best initial core fit' if margin>=.04 and top['orbit']!=c['archive_orbit'] else 'initial core alternatives unresolved' if top['orbit']!=c['archive_orbit'] or any(a['orbit']!=top['orbit'] for a in alternatives) else 'archive orbit consistent with initial core; mounting/view ambiguity remains')
    seq=native[c['case_id']]['sequence_by_threshold']['0.1']
    c['initial_geometry_registration']={'status':condition,'archive_declared_iou':r['declared_source_best_fit']['core_mask_iou'],'best_orbit':top['orbit'],'best_transform':top['transform'],'best_iou':top['core_mask_iou'],'candidate_set':alternatives,'evidence_file':r['evidence_file'],'registration_file':str(OUT/'INITIAL_GEOMETRY_REGISTRATION.json')}
    c['archive_source_only_fem_sequence']=seq;c['archive_source_only_fem_sequence_note']='Native co-rotated mean lip-normal-gap + positive signed lip-angle proxy at 0.1 native mm, 3 stored-frame persistence. This is a geometric aperture proxy, not the exact closest contact gap. Shear/local-fit effects may create negative projections; these do not prove penetration or contact. No absolute threshold/displacement fit to the experimental first-clear visual criterion.'
    c['fem_correspondence']=condition+'; archive and candidate source sequences remain conditional. Whole 180-degree hypothesis swaps physical BC and reverses slit order; image reflections alone cannot identify a physical BVP.'
    rows.append(dict(case_id=c['case_id'],archive_orbit=c['archive_orbit'],archive_bc=c['archive_bc'],observed_aperture_sequence=c['opening_sequence'],archive_source_only_native_sequence=seq,archive_initial_iou=round(r['declared_source_best_fit']['core_mask_iou'],3),best_initial_orbit=top['orbit'],best_initial_transform=top['transform'],best_initial_iou=round(top['core_mask_iou'],3),identity_status=condition,candidate_sources='; '.join(a['candidate_job']+' ['+a['transform']+']' for a in alternatives)))
(OUT/'CASE_RESULTS.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False),encoding='utf8')
pd.DataFrame(rows).to_csv(OUT/'N4_EXPERIMENT_ARCHIVE_FEM_COMPARISON.csv',index=False,encoding='utf-8-sig')
(OUT/'N4_INITIAL_CANDIDATE_SOURCE_PATHS.json').write_text(json.dumps([dict(case_id=c['case_id'],**c['initial_geometry_registration']) for c in cases],indent=2),encoding='utf8')
fig,ax=plt.subplots(figsize=(16,9));ax.axis('off');data=[[r['case_id'][6:],r['archive_orbit'],str(r['archive_initial_iou']),r['best_initial_orbit'],r['best_initial_transform'],str(r['best_initial_iou']),r['identity_status']] for r in rows]
t=ax.table(cellText=data,colLabels=['Video','Archive orbit','Archive IoU','Best core orbit','Initial transform candidate','Best IoU','Correspondence status'],colWidths=[.05,.08,.08,.08,.16,.07,.48],loc='center',cellLoc='left');t.auto_set_font_size(False);t.set_fontsize(8);t.scale(1,1.9)
for (r,col),cell in t.get_celld().items():
    cell.set_edgecolor('#d8e0e6')
    if r==0:cell.set_facecolor('#23384d');cell.set_text_props(color='white',weight='bold')
    elif r%2==0:cell.set_facecolor('#f2f6f8')
ax.set_title('Initial native video / FEM core silhouette audit (never fitted to deformation)\nMost initial groups favor old orbit order O4, O2, O1, O6, O5, O3; raw 4 and 12 remain special ambiguities\nCore fit cannot identify hidden shoulder clamps or view transforms; candidate sources are conditional.',fontsize=13,pad=16)
fig.tight_layout();fig.savefig(OUT/'N4_INITIAL_GEOMETRY_AUDIT.png',dpi=160,bbox_inches='tight');plt.close(fig)
html='<!doctype html><html><head><meta charset="utf-8"><title>N4 opening/snap sequence and registration</title><style>body{font:16px Arial;max-width:1500px;margin:30px auto;line-height:1.5}table{border-collapse:collapse;font-size:14px}td,th{border:1px solid #ccd;padding:8px}img{max-width:100%}.warn{background:#fff0d9;padding:12px}h2{margin-top:40px}</style></head><body><h1>18 个四缝实验：真实开口先后、快速事件和 FEM 初始构型登记</h1><p>S1 最下、S4 最上。开口为相对初始切缝的可见发展；大括号保留先后不确定性。仅视频 5、11 在已审查原始帧中有孤立、可分辨的有限跳变，分别为下两缝、上两缝。其余部分存在加速开启及力下降，不能强行排成 snapping sequence。</p><p class="warn">最新归档的 O1→O6 标签与真实初始轮廓多处不一致。多数影像更接近旧 O4,O2,O1,O6,O5,O3 顺序，但初始构型及夹持端登记仍不完整，不能直接重命名 FEM 或按最终变形选择模型。180° 整体变换须同时交换上下边界并反转 slit 编号；单独镜像仅是视图假设。</p><img src="N4_SEQUENCE_SUMMARY.png"><img src="N4_INITIAL_GEOMETRY_AUDIT.png"><table><tr><th>video</th><th>实验开口</th><th>归档 FEM 原生开口代理（0.1mm）</th><th>初始构型</th></tr>'
for c,r in zip(cases,rows):
    html+=f'<tr><td><a href="{c["source_video"]}">{c["case_id"]}</a></td><td>{c["opening_sequence"]}</td><td><a href="{c["declared_fem_odb"]}">{c["declared_fem_job"]}</a><br>{c["archive_source_only_fem_sequence"]}</td><td>{r["identity_status"]}<br>best {r["best_initial_orbit"]}: {r["best_initial_transform"]}</td></tr>'
html+='</table><p>原生 FEM 是完成的 Explicit 动力路径：共旋转平均唇面法向投影及有向相对唇面角度用于开口代理，并非精确最近接触间隙。负投影可来自剪切或局部拟合，不能据此认定穿透。实验可见发展阈值与此数值阈值不等同。这里没有平衡分支 Hessian 失稳证据。</p>'
for c in cases:
    html+=f'<h2>{c["case_id"]}: {c["opening_sequence"]}</h2><p>{c["snap_sequence"]}</p><a href="{c["source_video"]}">原视频</a> · <a href="{c["declared_fem_odb"]}">归档 FEM ODB</a><img src="{c["case_id"]}/uniform_atlas.jpg">'
    for e in c['events']:html+=f'<p>{e["event_id"]}: {e["event_type"]} {e["slits"]}，f{e["frame_lo"]}–{e["frame_hi"]}，U={e["U_lo_mm"]:.3f}–{e["U_hi_mm"]:.3f} mm; {e["notes"]}</p><a href="{e["evidence_file"]}">逐 slit 原始帧证据</a>'
    html+='<p>初始构型的条件 FEM 候选：</p><ul>'
    for a in c['initial_geometry_registration']['candidate_set']:html+=f'<li><a href="{a["candidate_odb"]}">{a["candidate_job"]}</a>，{a["transform"]}，IoU={a["initial_core_iou"]:.3f}；{a["physical_bvp_status"]}</li>'
    html+='</ul>'
html+='</body></html>'
(OUT/'N4_REPORT_CN.html').write_text(html,encoding='utf8')
print('comparison and initial-source candidate paths saved')
