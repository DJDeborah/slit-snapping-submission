from pathlib import Path
p=Path(__file__).resolve().with_name('build_results_summary.py')
s=p.read_text(encoding='utf-8')
s=s.replace("def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()", """def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()""")
anchor="    n=len(completed);full=n==100 and coverage['status']=='complete_100_verified'\n"
insert="""    renderer_sha=hashlib.sha256((P/'render_selected_fields.py').read_bytes()+(P/'process_completed_fields.py').read_bytes()).hexdigest()
    def current_files(cid):
        out=P/'Cases'/cid;path=out/'SELECTED_FIGURE_MANIFEST.json'
        if not path.exists():return set()
        m=read(path)
        if m.get('renderer_sha256')!=renderer_sha or m.get('metrics_file_sha256')!=sha(out/'metrics.json'):return set()
        return {Path(f['path']).name for f in m['files'] if Path(f['path']).exists()}
    exported_class_count=sum('Actual_Continuum_Shape_Sequence.png' in current_files(r['representative_case_id']) for r in classes['classes'])
"""
if 'def current_files(cid):' not in s:s=s.replace(anchor,anchor+insert)
s=s.replace('peak/landing pair','peak/window-minimum pair')
s=s.replace('The reaction-force candidate operator uses a three-frame median only for detection and retains the raw reaction.', 'The reaction-force candidate operator uses a three-frame median to detect and quantify force-loss windows and retains the raw reaction. The reported loss is the median-force window difference divided by the raw path force peak.')
s=s.replace('One registered actual saved shape sequence is provided per signature;', 'One actual saved deformation path is registered per signature; its export selection preserves')
s=s.replace('Force loss 按每条路径自己的 peak 归一化。','Force loss 为三帧 median 力的窗口下降量，除以本路径 raw force peak。')
s=s.replace('负斜率面积','负斜率 driven-span 占比')
s=s.replace("    mapfiles=sorted((P/'Figures').glob('*_Continuum_Observed_Maps.png'))", """    mapfiles=sorted((P/'Figures').glob('*_Continuum_Observed_Maps.png'))
    binding=read(P/'Data/MAP_SNAPSHOT_MANIFEST.json')
    assert len(mapfiles)==len(binding['figures'])==10,'Exactly ten current map sheets are required'
    assert binding['aggregate_data_sha256']==sha(P/'Data/FEM_OBSERVABLES_ALL_100.json'),'Stale map data snapshot'
    for g in binding['figures']:
        for f in g['files']:assert Path(f['path']).exists() and sha(f['path'])==f['sha256'],'Stale map output'
""")
s=s.replace("    if missing:content+=", "    content+='<p>已完成当前 hash 绑定的代表 shape sequence 图：'+str(exported_class_count)+'/'+str(classes['observation_sequence_classes'])+'；每个完成格点的完整原始 response.csv 与 fields 数据均保留。</p>'\n    if missing:content+=")
s=s.replace("if (out/name).exists() and (out/'SELECTED_FIGURE_MANIFEST.json').exists():", "if name in current_files(cid):")
p.write_text(s,encoding='utf-8')
print('Summary wording, current-figure binding and ten-map checks updated.')
