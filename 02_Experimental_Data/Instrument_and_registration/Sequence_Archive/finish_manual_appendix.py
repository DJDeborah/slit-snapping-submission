from pathlib import Path
import json

root=Path(__file__).resolve().parent
out=root/'Manual_Appendix'
records=json.loads((out/'MEDIA_REGISTRY.json').read_text())
specs=[
 ('S2 only; S1 has no resolved developed aperture',[],[('opening',[2],0,17)],'Upper mouth develops in the first sampled interval and remains the dominant aperture.'),
 ('S2 pre-open at clip start → S1 → unloading reclosure of both (order unresolved)',[2],[('opening',[1],0,17),('reclosure',[1,2],34,60)],'Upper slit is already open at frame 0; its loading onset is left-censored.'),
 ('S1 → partial reclosure on unloading; S2 has no developed aperture',[],[('opening',[1],0,23),('partial_reclosure',[1],57,80)],'Lower mouth is dominant; residual kerf is not interpreted as a developed initial state.'),
 ('S2 → S1 → unloading reclosure of both (order unresolved)',[],[('opening',[2],0,14),('opening',[1],14,42),('reclosure',[1,2],56,98)],'Two clearly separated developed stages are visible; exact onset thresholds were not measured.'),
 ('S1 only; S2 has no resolved developed aperture',[],[('opening',[1],0,14)],'Lower mouth opens and stays open through the end of the recording.'),
 ('S2 only; S1 has no resolved developed aperture',[],[('opening',[2],0,14)],'Upper mouth opens and stays open through the end of the recording.'),
 ('{S1,S2} → reclosure → {S1,S2} → reclosure; within-group order unresolved',[],[('opening',[1,2],0,26),('reclosure',[1,2],26,53),('reopening',[1,2],53,79),('reclosure',[1,2],105,158)],'Two hand-driven opening/unloading cycles; coarse full-record samples do not rank the two slit onsets.')
]
cases=[]
for r,s in zip(records,specs):
 seq,initial,es,note=s
 events=[]
 for k,(typ,slits,lo,hi) in enumerate(es,1):
  events.append(dict(event_id=r['case_id']+'_E'+str(k),event_type=typ,slits=slits,frame_lo=lo,frame_hi=hi,time_lo_s=lo/r['fps'],time_hi_s=hi/r['fps'],U_lo_mm=None,U_hi_mm=None,classification='qualitative hand-driven aperture transition',confidence='medium',state_before=None,state_after=None,evidence_file='Manual_Appendix/'+r['atlas'],notes='Coarse sampled-frame bracket; no interpolated exact onset or spontaneous snap claim.'))
 c=dict(r,n_slits=2,status='qualitatively reviewed; source configuration unregistered',opening_sequence=seq,snap_sequence='unresolved: hand input and intrinsic rapid motion are not separated',initial_open_slits=initial,events=events,evidence_files=['Manual_Appendix/'+r['atlas']],limitations=['Hand-held loading; no registered force, displacement or boundary conditions.','Broad sampled-frame brackets; not a quantitative snap timing analysis.','Excluded from formal 50 and from model validation statistics.'],notes=note)
 cases.append(c)
(out/'CASE_RESULTS.json').write_text(json.dumps({'cases':cases,'scope':'Seven qualitative Aug13 demonstrations, outside formal 50'},ensure_ascii=False,indent=2),encoding='utf-8')
print('Reviewed appendix:',len(cases))
