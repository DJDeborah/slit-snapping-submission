from pathlib import Path
import json,cv2,numpy as np,pandas as pd
from PIL import Image,ImageDraw,ImageFont
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=Path(__file__).resolve().parent
ROOT=Path('D:/slide summer/video_tracking_batch_20260823')
FE=Path('H:/OneDriveTemp/D2/Research/slide6/2026-8-3/abaqus_four_slit_6orbit_3bc_partial_clamp_20260823')
FONT=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
screen=json.loads((OUT/'screen_manifest.json').read_text())
# Manual raw-mouth review: events bracket first clearly developed growth, not first contact release.
# Fields: type, slit numbers, frame bracket, confidence, note. All bracket endpoints were reviewed in uniform/slit or candidate panels.
ann={
'1':('{S1,S4} (order unresolved; S1 becomes dominant)', 'none resolved', '1001', [
 ('opening',[1],75,142,'medium','Bottom mouth grows earlier and becomes large; top minor opening overlaps its first-clear bracket.'),('opening',[4],97,187,'medium','Small top mouth development; strict onset order against S1 is unresolved.')]),
'2':('{S1,S4} (order unresolved; both develop gradually)', 'none resolved','1001',[
 ('opening',[1],316,451,'medium','Bottom mouth develops gradually before large end rotations.'),('opening',[4],361,451,'medium','Top mouth develops in an overlapping onset interval; no finite jump in force-screen f237.')]),
'3':('S4 -> S1 (minor)', 'none resolved','1001',[
 ('opening',[4],84,152,'high','Top slit is the dominant first developed aperture.'),('opening',[1],286,466,'medium','Small bottom opening grows later; S2/S3 remain near the initial kerf.')]),
'4':('S2 -> S3', 'none resolved','0110',[
 ('opening',[2],69,136,'high','Lower middle mouth opens first.'),('opening',[3],271,451,'high','Upper middle mouth opens after lower-middle development; lowest slit remains near kerf.')]),
'5':('{S1,S2} -> S4 (minor)', '{S1,S2} (same resolved jump)','1101',[
 ('opening',[1,2],262,268,'high','Coupled lower pair opens during a resolved jump; cannot order S1 versus S2 within the blurred transition.'),('rapid_snap_candidate',[1,2],262,268,'high','Resolved finite jump and native force decrease; experimental dynamic event, not a Hessian certificate.'),('opening',[4],318,453,'medium','Small top opening develops gradually after the lower-pair jump.')]),
'6':('S3 -> S1 (minor) -> S4 (minor)', 'none resolved','1011',[
 ('opening',[3],102,147,'high','Upper middle mouth opens first.'),('opening',[1],191,236,'medium','Small bottom opening appears as lower terminal segment rotates; S2 remains near kerf.'),('opening',[4],641,910,'medium','Top mouth develops late, visible in late native slit crops; center-upper slit remains near kerf.')]),
'7':('{S2,S3} (order unresolved; S2 clearer earlier)', 'none resolved','0110',[
 ('opening',[2],46,91,'high','Lower-middle mouth is already clearly developed in the early window.'),('opening',[3],46,136,'medium','Upper-middle mouth development overlaps; tiny kerf onset cannot establish a strict order.')]),
'8':('{S2,S3} -> S4', 'none isolated; accelerated S4/S3 development','0111',[
 ('opening',[2],95,140,'high','Lower-middle aperture develops before the upper terminal slit.'),('opening',[3],95,185,'medium','Upper-middle gap grows early and overlaps the S2 bracket.'),('opening',[4],275,319,'high','Top terminal aperture develops after the central pair.'),('accelerated_opening',[3,4],277,301,'medium','Candidate f289 shows a resolved but continuous rotation over 0.8s; no isolated blurred jump like videos5/11.')]),
'9':('{S2,S3} (order unresolved; S3 dominant first) -> S4?', 'none resolved','011?',[
 ('opening',[3],53,97,'high','Upper-middle mouth develops earlier and grows strongly.'),('opening',[2],75,142,'medium','Lower-middle first-clear development overlaps S3; strict two-slit order unresolved.'),('minor_opening_unresolved',[4],906,1355,'low','Top late aperture is near native pixel/kerf scale and slit lips remain nearly aligned; no reliable onset.')]),
'10':('S1 -> S4 (minor)', 'none resolved','1001',[
 ('opening',[1],95,139,'high','Bottom terminal mouth develops first and dominates.'),('opening',[4],544,723,'medium','Small top terminal opening develops much later; central slits remain near kerf.')]),
'11':('{S3,S4} + S2 (minor, overlapping jump aftermath)', '{S3,S4} (same resolved jump)','0111',[
 ('opening',[3,4],283,289,'high','Upper pair opens in a resolved finite jump; the blurred frame cannot order S3/S4.'),('rapid_snap_candidate',[3,4],283,289,'high','Large visible jump and coincident native force loss; dynamic snap candidate only.'),('opening',[2],286,319,'medium','Small lower-middle aperture visible during/after the upper-pair transition; overlaps its aftermath.')]),
'12':('S3 -> S1 (minor) -> S4 (minor)', 'none resolved; early force drop accompanies continuous S3 opening','1011',[
 ('opening',[3],98,143,'high','Upper-middle aperture develops through continuous rotation; force-drop panels do not resolve a finite jump.'),('opening',[1],458,637,'medium','Small lowest mouth develops later.'),('opening',[4],727,996,'medium','Top lip separates visibly only after substantial loading.')]),
'13':('S1 -> S3 (minor) -> S4; S1 partially recloses late', 'none isolated; late continuous redistribution','1011',[
 ('opening',[1],109,154,'high','Bottom slit develops first.'),('opening',[3],647,917,'medium','Small upper-middle mouth develops gradually.'),('opening',[4],1186,1365,'high','Top slit develops late as the upper short segment folds.'),('partial_reclosure',[1],1186,1365,'medium','Bottom aperture decreases during late redistribution but remains clearly developed.'),('accelerated_opening',[3,4],1272,1296,'medium','Late force-decline window shows progressive upper rotation, without an isolated finite jump.')]),
'14':('unresolved: continuous bending; no large developed slit mouth', 'none resolved','????',[
 ('sequence_unresolved',[1,2,3,4],0,1419,'low','Whole patch bends smoothly. Small mouth growth is obscured by fibers/white paint and cannot be reliably ordered from native 720px frames.')]),
'15-2':('S4 -> S2 (minor) -> S1; S4 partially narrows late', 'none isolated; late accelerated S1/S2 redistribution','1101',[
 ('opening',[4],68,136,'high','Top terminal aperture develops first and dominates early loading.'),('opening',[2],719,809,'medium','Small lower-middle mouth develops before lower-pair reconfiguration.'),('opening',[1],1173,1197,'high','Lowest mouth opens late, after the upper slit and lower-middle slit.'),('partial_reclosure',[4],1173,1348,'medium','Top mouth narrows when lower pair opens, but does not return to initial kerf.'),('accelerated_opening',[1,2],1173,1197,'medium','Rapid but progressive late lower-pair rotation with native force decline; not an isolated jump resolved at 30fps.')]),
'16':('S2 -> S4 (minor)', 'none resolved','0101',[
 ('opening',[2],76,143,'high','Lower-middle aperture grows relative to an already nonzero initial kerf.'),('opening',[4],143,233,'medium','Small top mouth develops after lower-middle opening; middle-upper and bottom mouths remain near kerf.')]),
'17':('S4 (minor) -> {S1,S2} (S2 precursor; pair transition unresolved)', 'none isolated; accelerated S1/S2 opening','1101',[
 ('opening',[4],96,141,'medium','Small top aperture develops first.'),('opening',[2],141,204,'high','Lower-middle mouth precursor develops then grows with the lower terminal slit.'),('opening',[1],189,204,'high','Lowest mouth develops during the accelerated lower-pair transition.'),('accelerated_opening',[1,2],180,204,'medium','Native force decreases and lower pair rotates progressively over 0.8s; no single finite jump frame identified.')]),
'18':('S4 -> S2 (minor) -> S1; S4 partially narrows late', 'none isolated; late accelerated S1/S2 redistribution','1101',[
 ('opening',[4],93,138,'high','Top terminal aperture develops first.'),('opening',[2],273,453,'medium','Lower-middle aperture grows slowly after the upper slit.'),('opening',[1],928,952,'high','Lowest slit opens during late redistribution.'),('partial_reclosure',[4],928,991,'medium','Top aperture decreases during lower-pair development but remains developed.'),('accelerated_opening',[1,2],928,952,'medium','Resolved progressive lower-pair opening with force decline over 0.8s; no isolated jump like the CC cases.')])
}
cases=[];event_rows=[]
for c in screen:
    key=c['case_id'];vid=key.removeprefix('4slit_');opening,snap,final,notes=ann[vid];d=pd.read_csv(ROOT/'batch_results/cases'/key/'tracking_x_vs_u2.csv')
    events=[];state=['0']*4
    if vid=='14':state=['?']*4
    for n,(typ,slits,lo,hi,conf,note) in enumerate(notes,1):
        before=''.join(state)
        if typ=='opening':
            for s in slits:state[s-1]='1'
        if typ=='minor_opening_unresolved':
            for s in slits:state[s-1]='?'
        rl=d.iloc[np.argmin(abs(d.frame-lo))];rh=d.iloc[np.argmin(abs(d.frame-hi))]
        e=dict(event_id=f'{key}_E{n}',event_type=typ,slits=[f'S{s}' for s in slits],frame_lo=lo,frame_hi=hi,time_lo_s=lo/c['fps'],time_hi_s=hi/c['fps'],U_lo_mm=float(rl.u2_compression_mm),U_hi_mm=float(rh.u2_compression_mm),force_before_N=float(rl.load_N),force_after_N=float(rh.load_N),confidence=conf,classification=('dynamic snap candidate with visible finite jump' if typ=='rapid_snap_candidate' else 'continuous accelerated opening; finite jump not isolated' if typ=='accelerated_opening' else 'observed aperture state'),state_before=before,state_after=''.join(state),notes=note)
        # Evidence contains whole patch plus original-scale local mouths at both bracket ends.
        cap=cv2.VideoCapture(c['source_video']);panel=Image.new('RGB',(7*200,680),'white');dr=ImageDraw.Draw(panel)
        fs=sorted(set([lo,hi]+list(np.linspace(lo,hi,7,dtype=int))))
        for j,fr in enumerate(fs[:7]):
            cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,bgr=cap.read()
            if not ok:continue
            im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));r=d.iloc[np.argmin(abs(d.frame-fr))]
            panel.paste(im.crop((200,75,545,580)).resize((200,293)),(200*j,38));dr.text((200*j+2,1),f'f{fr} t={fr/c["fps"]:.3f}',font=FONT,fill='black');dr.text((200*j+2,20),f'U={r.u2_compression_mm:.3f}',font=FONT,fill='black')
            for p in range(1,5):
                x=float(r[f'P{p}_x_px_raw']);y=float(r[f'P{p}_y_px_raw']);roi=im.crop((int(x)-45,int(y)-27,int(x)+45,int(y)+27)).resize((145,87))
                panel.paste(roi,(200*j+40,330+(p-1)*87));dr.text((200*j+2,350+(p-1)*87),f'S{5-p}',font=FONT,fill='black')
        cap.release();path=OUT/key/f'event_E{n}_f{lo}_{hi}.jpg';panel.save(path,quality=96);e['evidence_file']=str(path)
        e['frame_sampling_note']='Opening bracket endpoints + up to five uniform interior samples; first-clear developed aperture only. Rapid jump brackets are separately resolved on dense candidate panels.'
        events.append(e);event_rows.append({'case_id':key,'orbit':c['orbit'],'bc':c['bc'],**e,'slits':'+'.join(e['slits'])})
    femjob=f'F4_{c["orbit"]}_{c["bc"]}'
    result=dict(case_id=key,cohort='latest_N4_18',source_video=c['source_video'],n_slits=4,status=('sequence_unresolved' if vid=='14' else 'reviewed_with_minor_or_order_uncertainty'),opening_sequence=opening,snap_sequence=snap,final_operational_state=final,events=events,evidence_files=[c['uniform_atlas']]+[str(OUT/key/f'slit_{ph}_atlas.jpg') for ph in ['early','middle','late']]+[e['evidence_file'] for e in events]+[w['evidence_file'] for w in c['screen_windows']],archive_orbit=c['orbit'],archive_architecture=c['architecture'],archive_bc=c['bc'],native_force_tracking_csv=str(ROOT/'batch_results/cases'/key/'tracking_x_vs_u2.csv'),sync_rmse_mm=c['sync_rmse_mm'],declared_fem_job=femjob,declared_fem_odb=str(FE/'runs'/femjob/(femjob+'.odb')),fem_correspondence='Conditional archive pairing; initial whole-core geometry fits are in INITIAL_GEOMETRY_REGISTRATION.json. Exact hidden grip/shoulder side, view transform and scale remain qualified.',limitations=['S1 is lowest and S4 highest in the initial physical mounting; P4=S1 through P1=S4.','First clearly developed aperture is a qualitative native-mouth criterion, not first contact release. Near-kerf growth is retained as minor/uncertain; no calibrated exact pixel threshold is asserted.','0 means aperture not visibly developed beyond initial kerf, not zero gap or active contact. Partial reclosure does not imply regained contact.','Opening order ties preserve overlapping video brackets; force synchronization uncertainty is separate from the visual frame brackets.','One recording per design/boundary; no independent-repeat confidence interval. 30fps may not resolve subframe order.','Existing FE material, thickness and partial clamp are modeling assumptions; old 0.8 geometric similarity overlay and E0.78 versus E7.8 lineage differences are not fitted away.','Force drops and accelerated head motion are screens, not equilibrium instability certificates.'])
    cases.append(result)
(OUT/'CASE_RESULTS.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False),encoding='utf8')
pd.DataFrame(event_rows).to_csv(OUT/'N4_EVENTS.csv',index=False,encoding='utf-8-sig')
pd.DataFrame([{k:c[k] for k in ['case_id','archive_orbit','archive_architecture','archive_bc','opening_sequence','snap_sequence','final_operational_state','status','declared_fem_job']} for c in cases]).to_csv(OUT/'N4_SEQUENCE_SUMMARY.csv',index=False,encoding='utf-8-sig')
fig,ax=plt.subplots(figsize=(17,9));ax.axis('off')
columns=['Video','Archive orbit / BC','Developed aperture sequence','Resolved jump / acceleration']
body=[[c['case_id'][6:],c['archive_orbit']+' / '+c['archive_bc'],c['opening_sequence'],c['snap_sequence']] for c in cases]
table=ax.table(cellText=body,colLabels=columns,colWidths=[.06,.10,.50,.34],loc='center',cellLoc='left');table.auto_set_font_size(False);table.set_fontsize(8);table.scale(1,1.9)
for (r,col),cell in table.get_celld().items():
    cell.set_edgecolor('#d8e0e6')
    if r==0:cell.set_facecolor('#23384d');cell.set_text_props(color='white',weight='bold')
    elif r%2==0:cell.set_facecolor('#f2f6f8')
ax.set_title('All 18 four-slit raw recordings: aperture order is distinct from snap order\nS1 bottom -> S4 top; braces preserve order uncertainty; ? = near-kerf / obscured\nOnly videos 5 and 11 show an isolated resolved finite jump in reviewed native frames.\nOrbit column preserves archive labels; physical source identity remains conditional.',fontsize=14,pad=14)
fig.tight_layout();fig.savefig(OUT/'N4_SEQUENCE_SUMMARY.png',dpi=180,bbox_inches='tight');plt.close(fig)
# End-state contact sheet, with whole specimen and visible mouth labels.
sheet=Image.new('RGB',(6*260,3*440),'white');dr=ImageDraw.Draw(sheet)
for j,c in enumerate(cases):
    cap=cv2.VideoCapture(c['source_video']);cap.set(cv2.CAP_PROP_POS_FRAMES,0);ok,bgr=cap.read();cap.release()
    im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop((220,75,500,580)).resize((230,415));x=(j%6)*260;y=(j//6)*440;sheet.paste(im,(x+15,y+25));dr.text((x+3,y+3),f'{c["case_id"]} {c["archive_orbit"]} {c["archive_bc"]}',font=FONT,fill='black')
sheet.save(OUT/'N4_INITIAL_CONTACT_SHEET.jpg',quality=95)
print('Saved',len(cases),'cases,',len(event_rows),'events')
