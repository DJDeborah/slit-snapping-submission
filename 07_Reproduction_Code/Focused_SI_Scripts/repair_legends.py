from pathlib import Path
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/plot_support.py';s=p.read_text(encoding='utf-8')
needle=' for attempt in range(3):'
insert=''' # Reserve a separate legend band before checking the outer text bounds.
 for lg in list(f.legends)+[a.get_legend() for a in f.axes if a.get_visible() and a.get_legend()]:
  for t in lg.get_texts():t.set_fontsize(10);t.set_fontweight('normal')
 for attempt_legend in range(3):
  f.canvas.draw();rr=f.canvas.get_renderer();fw,fh=f.bbox.width,f.bbox.height
  for lg in list(f.legends):
   bb=lg.get_window_extent(rr)
   if bb.width>fw-8 and lg._ncols>1:
    lg.set_ncols(lg._ncols-1)
    # Matplotlib rebuilds the legend layout only on recreation.
    handles=lg.legend_handles;labels=[t.get_text() for t in lg.get_texts()];nc=lg._ncols;title=lg.get_title().get_text();lg.remove()
    lg=f.legend(handles,labels,loc='lower center',ncol=nc,fontsize=10,title=title,handlelength=1.7,columnspacing=.8,labelspacing=.25)
    for t in lg.get_texts():t.set_fontweight('normal')
    f.canvas.draw();rr=f.canvas.get_renderer();bb=lg.get_window_extent(rr)
   if bb.y0>fh*.3:continue
   for ax in f.axes:
    if not ax.get_visible() or not ax.axison:continue
    ab=ax.get_tightbbox(rr)
    if ab is None:continue
    delta=max(0,bb.y1+7-ab.y0)/fh
    q=ax.get_position()
    if delta>0 and q.height-delta>.22:ax.set_position([q.x0,q.y0+delta,q.width,q.height-delta])
 for attempt in range(3):'''
s=s.replace(needle,insert,1);p.write_text(s,encoding='utf-8')
p=O/'Code/build_focused_figures.py';s=p.read_text(encoding='utf-8')
s=s.replace("N('SI6b_aperture_onsets_and_finite_events',[0],'lower_onsets',h=78)","N('SI6b_aperture_onsets_and_finite_events',[0],'lower_onsets',h=78,labels=['Lower onset','Upper onset','Finite event'],fix=lbl('Neck ratio','Normalized input'))")
s=s.replace("# 5. One field plate", """def fieldfix(f,aa):
 aa[0].set_position([.025,.22,.95,.73]);aa[1].set_position([.21,.16,.58,.022]);aa[1].set_xlabel('')
 f.text(.5,.018,'Energy rate',ha='center',fontsize=11)
# 5. One field plate""")
s=s.replace("'relax_fields',geometry=True,legend=False)","'relax_fields',geometry=True,legend=False,fix=fieldfix)")
# Simplify the remaining energy-ratio axis; no numerical transformation.
s=s.replace("exec(code[code.index(\"fs={dt:\"):code.index(\"# Additional measured observables\")])", "exec(code[code.index(\"fs={dt:\"):code.index(\"# Additional measured observables\")].replace(\"'$100 K/E_{int}$ (%)'\",\"'Kinetic energy (%)'\"))")
s=s.replace("'(a,b) Narrow-neck RL force and kinetic-to-internal-energy ratio", "'(a,b) Narrow-neck RL force and kinetic-to-internal-energy ratio (100 K/Eint)")
p.write_text(s,encoding='utf-8')
for key in ['relax_fields','kinkmap','pretilt_compare','pretilt_shift','narrow_energy','rateRR','rateRL','lower_onsets','matching_inputs','gap_event','gap_force','gap_tangent']:
 for ext in ['png','pdf']:
  q=O/'_tmp/panels'/f'{key}.{ext}'
  if q.exists():q.unlink()
p=O/'Code/build_focused_documents.py';s=p.read_text(encoding='utf-8-sig').replace("style='Heading 1'","style=next(p.style for p in der.paragraphs if p.style.name.startswith('Heading') and p.text.startswith('1 Reference'))")
p.write_text(s,encoding='utf-8')
